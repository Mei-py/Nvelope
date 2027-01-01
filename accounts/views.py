import json
from uuid import UUID

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.signing import BadSignature, Signer
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_GET, require_POST, require_safe

from access.shell import shell_context
from budgets.models import Budget
from budgets.selectors import get_budget
from categories.forms import IncomeSourceForm
from envelopes.forms import EnvelopeForm
from envelopes.selectors import preview_card

from .confirmations import preview_funding
from .edit_views import funding_summary
from .forms import AccountCreateForm
from .models import AccountType
from .selectors import account_overview, archived_account_count, bank_suggestions
from .services import create_account, new_creation_key

GROUP_LABELS = {
    AccountType.DEBIT: "Дебетовые",
    AccountType.SAVINGS: "Накопительные",
    AccountType.CASH: "Наличные",
    AccountType.OTHER: "Другие",
}


def _creation_signer(budget: Budget) -> Signer:
    return Signer(salt=f"accounts.create:{budget.owner_id}:{budget.pk}")


def _creation_token(budget: Budget, first: bool) -> str:
    return _creation_signer(budget).sign_object([str(new_creation_key()), budget.revision, first])


@never_cache
@login_required
@require_safe
def overview(request: HttpRequest) -> HttpResponse:
    data = account_overview(request.user)
    groups = []
    for kind, label in GROUP_LABELS.items():
        if group := data.groups.get(kind):
            groups.append({"label": label, "accounts": group.accounts, "total": group.total})
        elif data.groups and kind != AccountType.OTHER:
            groups.append({"label": label, "accounts": ()})
    active_count = sum(len(group.accounts) for group in data.groups.values())
    return render(
        request,
        "accounts/overview.html",
        {
            **shell_context(request, "accounts"),
            "overview": data,
            "expense_envelope_form": EnvelopeForm(auto_id="id_draft_%s"),
            "expense_child_icon": EnvelopeForm(prefix="expense-child")["icon_id"],
            "expense_envelope_preview": preview_card(),
            "source_form": IncomeSourceForm(auto_id="id_source_%s"),
            "active_count": active_count,
            "can_transfer": active_count >= 2,
            "groups": groups,
            "archive_count": archived_account_count(request.user),
            "bank_suggestions": bank_suggestions(request.user),
            "create_form": AccountCreateForm(budget=data.budget, first=not groups),
            "creation_token": _creation_token(data.budget, first=not groups),
        },
    )


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
def validate_account_create(request: HttpRequest) -> JsonResponse:
    budget = get_budget(request.user)
    token = request.POST.get("creation_token")
    if token:
        try:
            _, revision, _ = _creation_signer(budget).unsign_object(token)
        except BadSignature:
            return JsonResponse({"error": "Обновите страницу и откройте форму заново."}, status=409)
        if revision != budget.revision:
            return JsonResponse({"error": "Бюджет изменился. Обновите данные."}, status=409)
    form = AccountCreateForm(
        request.POST,
        budget=budget,
        first=not budget.accounts.filter(archived_at__isnull=True).exists(),
    )
    result = {"errors": form.errors.get_json_data()}
    if "opening_amount" in form.cleaned_data:
        try:
            result["funding"] = funding_summary(
                preview_funding(budget, form.cleaned_data["opening_amount"])
            )
        except ValidationError as error:
            return JsonResponse({"error": error.messages[0]}, status=409)
    return JsonResponse(result)


@never_cache
@login_required
@require_GET
def account_creation_token(request: HttpRequest) -> JsonResponse:
    budget = get_budget(request.user)
    first = not budget.accounts.filter(archived_at__isnull=True).exists()
    return JsonResponse(
        {
            "creation_token": _creation_token(budget, first),
            "revision": str(budget.revision),
            "first": first,
        }
    )


@never_cache
@login_required
@sensitive_post_parameters()
@sensitive_variables()
@require_POST
def account_create(request: HttpRequest) -> JsonResponse:
    budget = get_budget(request.user)
    token = request.POST.get("creation_token", "")
    try:
        key, revision, first = _creation_signer(budget).unsign_object(token)
    except BadSignature:
        return JsonResponse({"error": "Обновите страницу и откройте форму заново."}, status=409)

    # A committed retry owns its name already. The service checks the key first under lock.
    form = AccountCreateForm(request.POST, budget=budget, first=first, check_name=False)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
    data = form.cleaned_data
    # A pre-activation signed request can only recover its existing account.
    # Preserve the old form shape for the default confirmation and creation digest.
    if revision < budget.free_funds_start_revision:
        if not budget.accounts.filter(creation_key=key).exists():
            return JsonResponse({"error": "Бюджет изменился. Обновите данные."}, status=409)
        data["include_in_budget"] = request.POST.get("include_in_budget", "") not in (
            "",
            "false",
            "0",
        )
    if first:
        # The disabled switch displays a derived default, never a request to replace one.
        data["is_default"] = False
    if data["is_default"]:
        amount = format(data["opening_amount"] or 0, ".2f")
        proposal = json.dumps(
            [token, data | {"opening_amount": amount}], default=str, sort_keys=True
        )
        expected = Signer(salt="accounts.create.default").signature(proposal)
        if not constant_time_compare(request.POST.get("confirmation", ""), expected):
            if budget.revision != revision:
                return JsonResponse({"error": "Бюджет изменился. Обновите данные."}, status=409)
            return JsonResponse({"confirmation": expected}, status=409)

    try:
        account = create_account(request.user, creation_key=UUID(key), revision=revision, **data)
    except ValidationError as error:
        if any(field not in form.fields for field in error.error_dict):
            return JsonResponse({"error": error.messages[0]}, status=409)
        form.add_error(None, error)
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)

    if getattr(account, "newly_created", False) and data["opening_amount"]:
        from envelopes.allocation_views import queue_prompt

        queue_prompt(request, data["opening_amount"], opening=True, revision=revision + 1)
    message = "Счёт создан."
    if request.headers.get("X-Inline-Create") != "1":
        messages.success(request, message)
    return JsonResponse({"message": message, "account_id": account.pk})
