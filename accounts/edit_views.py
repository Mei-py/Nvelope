from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_POST

from budgets.selectors import get_budget
from envelopes.funding import Position

from .confirmations import FundingPreview
from .forms import AccountEditForm, AccountFields
from .models import Account
from .selectors import AccountTotals, has_only_opening, lifecycle_action
from .services import edit_account, preview_account_edit
from .templatetags.account_display import rub


def _target(request: HttpRequest, account_id: int) -> Account:
    budget = get_budget(request.user)
    return get_object_or_404(budget.accounts, pk=account_id, archived_at__isnull=True)


def _edit_token(account: Account) -> str:
    budget = account.budget
    return Signer(salt="accounts.edit").signature(
        f"{budget.owner_id}:{budget.pk}:{account.pk}:{budget.revision}"
    )


def _totals(values: AccountTotals) -> dict[str, str]:
    return {"total": rub(values.total), "budget": rub(values.budget)}


def funding_summary(preview: FundingPreview) -> dict:
    def figures(state: Position) -> dict[str, str]:
        return {
            "cash": rub(state.cash),
            "assigned": rub(state.assigned),
            "free": rub(state.free),
            "gap": rub(state.gap),
        }

    return {
        "before": figures(preview.before),
        "after": figures(preview.after),
        "has_gap": preview.after.gap > 0,
    }


@sensitive_variables()
def _submit(request: HttpRequest, account: Account, *, validate_only: bool) -> JsonResponse:
    if not constant_time_compare(request.POST.get("edit_token", ""), _edit_token(account)):
        return JsonResponse({"error": "Бюджет изменился. Обновите данные."}, status=409)

    form = AccountEditForm(request.POST, account=account)
    form.is_valid()
    data = form.cleaned_data
    active = account.budget.accounts.filter(archived_at__isnull=True)
    replacement = None
    if data.get("replacement_id") is not None:
        replacement = get_object_or_404(active, pk=data["replacement_id"])
    if account.is_default and not data["is_default"]:
        if not active.exclude(pk=account.pk).exists():
            data["is_default"] = True
        elif not replacement or replacement.pk == account.pk:
            form.add_error("replacement_id", "Выберите другой основной счёт.")
    elif replacement:
        form.add_error("replacement_id", "Не требуется замена основного счёта.")

    if validate_only or form.errors:
        return JsonResponse(
            {"errors": form.errors.get_json_data()}, status=200 if validate_only else 422
        )

    revision = account.budget.revision
    confirmation = request.POST.get("confirmation")
    needs_confirmation = any(
        data[key] != getattr(account, key) for key in ("include_in_total", "is_default")
    )
    try:
        if needs_confirmation and not confirmation:
            preview = preview_account_edit(request.user, account.pk, revision=revision, **data)
            previous = active.get(is_default=True)
            new_default = data["name"] if data["is_default"] else (replacement or previous).name
            return JsonResponse(
                {
                    "confirmation": preview.token,
                    "before": _totals(preview.before),
                    "after": _totals(preview.after),
                    "funding": funding_summary(preview.funding),
                    "default_before": previous.name,
                    "default_after": new_default,
                },
                status=409,
            )
        edit_account(request.user, account.pk, revision=revision, confirmation=confirmation, **data)
    except ValidationError as error:
        if any(field not in form.fields for field in error.error_dict):
            return JsonResponse({"error": error.messages[0]}, status=409)
        form.add_error(None, error)
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
    message = "Изменения сохранены."
    messages.success(request, message)
    return JsonResponse({"message": message})


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def account_edit(request: HttpRequest, account_id: int) -> JsonResponse:
    account = _target(request, account_id)
    if request.method == "POST":
        return _submit(request, account, validate_only=False)
    opening_only = has_only_opening(account)
    return JsonResponse(
        {
            "fields": {name: getattr(account, name) for name in AccountFields.base_fields},
            "balance": rub(account.current_balance),
            "can_correct": opening_only,
            "lifecycle_action": lifecycle_action(account, opening_only=opening_only),
            "edit_token": _edit_token(account),
            "revision": str(account.budget.revision),
        }
    )


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
def validate_account_edit(request: HttpRequest, account_id: int) -> JsonResponse:
    return _submit(request, _target(request, account_id), validate_only=True)
