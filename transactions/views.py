from dataclasses import asdict
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, DateTimeField, ExpressionWrapper, F, Max, Min, Q
from django.http import HttpRequest, JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_POST

from accounts.models import MovementType
from budgets.selectors import get_budget
from envelopes.allocation_views import queue_prompt
from envelopes.funding import choices

from .bill_payments import payment_options
from .forms import (
    ExpenseForm,
    ExpensePreviewForm,
    IncomeForm,
    MovementForm,
    PostingForm,
    ReconciliationForm,
    ReconciliationPreviewForm,
    TransferForm,
)
from .reconciliation import post_reconciliation, preview_reconciliation
from .services import new_submission_key, post_expense, post_income, preview_expense, preview_income
from .transfer_funding import fee_choices
from .transfers import post_transfer, preview_transfer


@sensitive_variables()
def _draft(
    request: HttpRequest, *, transfer: bool = False, prepare_bills: bool = False
) -> dict[str, object]:
    budget = get_budget(request.user)
    now = timezone.localtime(timezone=ZoneInfo(budget.timezone))
    accounts = (
        budget.accounts.filter(archived_at__isnull=True)
        .annotate(
            opening_date=Min(
                "movements__effective_date", filter=Q(movements__movement_type=MovementType.OPENING)
            )
        )
        .order_by("-is_default", "created_at", "pk")
    )
    draft: dict[str, object] = {
        "revision": str(budget.revision),
        "submission_key": new_submission_key(),
        "effective_date": now.date(),
        "effective_time": now.strftime("%H:%M"),
        "accounts": [
            {
                "id": str(account.pk),
                "name": account.name,
                "balance": account.current_balance,
                "opening_date": account.opening_date,
                "is_default": account.is_default,
                "icon_id": account.icon_id,
                "color_id": account.color_id,
            }
            for account in accounts
        ],
    }
    if transfer:
        draft["fee_envelopes"] = [{**item, "id": str(item["id"])} for item in fee_choices(budget)]
        return draft
    if not draft["accounts"]:
        draft["can_restore"] = budget.accounts.filter(archived_at__isnull=False).exists()

    window = (now.date() - timedelta(days=89), now.date())
    receipts = Q(
        movements__account__budget=budget,
        movements__movement_type=MovementType.INCOME,
        movements__effective_date__range=window,
    )
    receipt_time = ExpressionWrapper(
        F("movements__effective_date") + F("movements__effective_time"),
        output_field=DateTimeField(),
    )
    sources = (
        budget.income_sources.filter(archived_at__isnull=True)
        .alias(
            frequency=Count("movements", filter=receipts),
            last_use=Max(receipt_time, filter=receipts),
        )
        .order_by("-frequency", "-last_use", "-created_at", "-pk")
    )
    envelopes = choices(budget)
    return {
        **draft,
        "income_key": new_submission_key(),
        "envelopes": envelopes,
        "bills": payment_options(budget, now.date(), envelopes, materialize=prepare_bills),
        "sources": [
            {
                "id": str(source.pk),
                "name": source.name,
                "color_id": source.color_id,
                "icon_id": source.icon_id,
            }
            for source in sources
        ],
    }


@sensitive_variables()
def _reconciliation_draft(request: HttpRequest) -> dict[str, object]:
    budget = get_budget(request.user)
    accounts = (
        budget.accounts.filter(archived_at__isnull=True)
        .annotate(
            last_check=Max(
                "reconciliations__confirmed_at", filter=Q(reconciliations__voided_at=None)
            )
        )
        .order_by("-is_default", "created_at", "pk")
    )
    return {
        "revision": str(budget.revision),
        "submission_key": new_submission_key(),
        "accounts": [
            {
                "id": str(account.pk),
                "name": account.name,
                "balance": account.current_balance,
                "is_default": account.is_default,
                "icon_id": account.icon_id,
                "color_id": account.color_id,
                "last_reconciled_date": budget.local_date(account.last_check)
                if account.last_check
                else None,
            }
            for account in accounts
        ],
    }


def _errors(
    request: HttpRequest, form: PostingForm | ReconciliationPreviewForm, error: ValidationError
) -> JsonResponse:
    if hasattr(error, "error_dict"):
        for field, errors in error.error_dict.items():
            form.add_error(field if field in form.fields else None, errors)
    else:
        form.add_error(None, error)
    data = {"errors": form.errors.get_json_data()}
    if "revision" in form.errors:
        if isinstance(form, ReconciliationPreviewForm):
            draft = _reconciliation_draft(request)
        else:
            draft = _draft(request, transfer=isinstance(form, TransferForm))
        return JsonResponse({**data, "draft": draft}, status=409)
    return JsonResponse(data, status=422)


@sensitive_variables()
def _preview(request: HttpRequest, form: MovementForm, *, confirm: bool) -> JsonResponse:
    try:
        preview = preview_expense(request.user, **form.cleaned_data)
    except ValidationError as error:
        return _errors(request, form, error)
    data = {
        "current_balance": preview.current_balance,
        "projected_balance": preview.projected_balance,
    }
    if preview.funding is not None:
        data["funding"] = preview.funding
    if preview.payment:
        data["payment"] = preview.payment
    if confirm:
        return JsonResponse({**data, "confirmation": preview.confirmation}, status=409)
    return JsonResponse(data)


@sensitive_variables()
def _submit(request: HttpRequest, form: ExpenseForm | IncomeForm) -> JsonResponse:
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
    confirmation = form.cleaned_data.pop("confirmation", None)
    try:
        if isinstance(form, ExpenseForm):
            # Try posting first so retries recover committed expenses before revision checks.
            movement = post_expense(
                request.user,
                confirmation=confirmation,
                retry_only=form.cleaned_data["category_id"] is not None,
                **form.cleaned_data,
            )
        else:
            movement = post_income(request.user, **form.cleaned_data)
            if getattr(movement, "newly_posted", False):
                queue_prompt(request, movement.amount)
    except ValidationError as error:
        if "confirmation" in getattr(error, "error_dict", {}) and not confirmation:
            return _preview(request, form, confirm=True)
        return _errors(request, form, error)
    data = {"id": str(movement.pk), "draft": _draft(request)}
    if confirmation and movement.account.current_balance < 0:
        data["reconcile_accounts"] = [
            {"id": str(movement.account_id), "name": movement.account.name}
        ]
    return JsonResponse(data, status=201)


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def expense(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        return JsonResponse(_draft(request))
    return _submit(request, ExpenseForm(request.POST))


@never_cache
@login_required
@require_POST
@csrf_protect
def expense_open(request: HttpRequest) -> JsonResponse:
    return JsonResponse(_draft(request, prepare_bills=True))


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
def expense_preview(request: HttpRequest) -> JsonResponse:
    form = ExpensePreviewForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
    return _preview(request, form, confirm=False)


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
def expense_income(request: HttpRequest) -> JsonResponse:
    return _submit(request, IncomeForm(request.POST))


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def income(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        return JsonResponse(_draft(request))
    return _submit(request, IncomeForm(request.POST))


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def income_preview(request: HttpRequest) -> JsonResponse:
    form = IncomeForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
    try:
        preview = preview_income(request.user, **form.cleaned_data)
    except ValidationError as error:
        return _errors(request, form, error)
    return JsonResponse(asdict(preview))


@sensitive_variables()
def _transfer_response(request: HttpRequest, *, save: bool) -> JsonResponse:
    form = TransferForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
    values = form.cleaned_data.copy()
    values.pop("has_fee")
    confirmation = values.pop("confirmation")
    if save:
        # An exact retry must recover the transfer before checking the revision.
        try:
            result = post_transfer(request.user, confirmation=confirmation, **values)
        except ValidationError as error:
            if confirmation or "confirmation" not in getattr(error, "error_dict", {}):
                return _errors(request, form, error)
        else:
            saved = {"id": str(result.pk)}
            if confirmation and result.outgoing.account.current_balance < 0:
                source = result.outgoing.account
                saved["reconcile_accounts"] = [{"id": str(source.pk), "name": source.name}]
            return JsonResponse(saved, status=201)

    try:
        preview = preview_transfer(request.user, **values)
    except ValidationError as error:
        return _errors(request, form, error)
    data = {
        "source": asdict(preview.source),
        "destination": asdict(preview.destination),
        "total_debit": preview.total_debit,
        "funding": preview.funding,
        "required_fee": preview.required_fee,
        "overdraft": preview.source.projected_balance < 0,
    }
    if save:
        return JsonResponse({**data, "confirmation": preview.confirmation}, status=409)
    return JsonResponse(data)


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def transfer(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        return JsonResponse(_draft(request, transfer=True))
    return _transfer_response(request, save=True)


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
def transfer_preview(request: HttpRequest) -> JsonResponse:
    return _transfer_response(request, save=False)


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
@sensitive_variables()
def reconciliation(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        return JsonResponse(_reconciliation_draft(request))
    form = ReconciliationForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
    try:
        check = post_reconciliation(request.user, **form.cleaned_data)
    except ValidationError as error:
        return _errors(request, form, error)
    return JsonResponse({"id": str(check.pk)}, status=201)


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def reconciliation_preview(request: HttpRequest) -> JsonResponse:
    form = ReconciliationPreviewForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
    try:
        preview = preview_reconciliation(request.user, **form.cleaned_data)
    except ValidationError as error:
        return _errors(request, form, error)
    return JsonResponse(asdict(preview))
