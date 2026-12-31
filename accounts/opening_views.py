from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpRequest, JsonResponse
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods

from .edit_views import _edit_token, _target, _totals, funding_summary
from .forms import OpeningCorrectionForm
from .models import Account, MovementType
from .services import correct_opening, preview_opening_correction
from .templatetags.account_display import rub


@sensitive_variables()
def _opening_state(request: HttpRequest, account: Account) -> JsonResponse:
    rows = list(account.movements.order_by("pk")[:2])
    if len(rows) != 1 or rows[0].movement_type != MovementType.OPENING:
        return JsonResponse({"error": "Начальный остаток нельзя исправить."}, status=409)
    opening = rows[0]
    if opening.amount != account.current_balance:
        return JsonResponse({"error": "Остаток счёта не совпадает с историей."}, status=409)

    try:
        preview = preview_opening_correction(
            request.user,
            account.pk,
            revision=account.budget.revision,
            opening_amount=opening.amount,
            opening_date=opening.effective_date,
        )
    except ValidationError as error:
        return JsonResponse({"error": error.messages[0]}, status=409)

    return JsonResponse(
        {
            "name": account.name,
            "balance": rub(preview.old_amount),
            "opening_amount": format(preview.old_amount, ".2f"),
            "opening_date": preview.old_date.isoformat(),
            "today": account.budget.local_date().isoformat(),
            "edit_token": _edit_token(account),
            "revision": str(account.budget.revision),
            "before": _totals(preview.before),
            "funding": funding_summary(preview.funding),
        }
    )


@sensitive_variables()
def _submit(request: HttpRequest, account: Account) -> JsonResponse:
    if not constant_time_compare(request.POST.get("edit_token", ""), _edit_token(account)):
        return JsonResponse({"error": "Бюджет изменился. Обновите данные."}, status=409)

    form = OpeningCorrectionForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)

    revision = account.budget.revision
    confirmation = request.POST.get("confirmation")
    try:
        if not confirmation:
            preview = preview_opening_correction(
                request.user, account.pk, revision=revision, **form.cleaned_data
            )
            return JsonResponse(
                {
                    "confirmation": preview.token,
                    "old_amount": rub(preview.old_amount),
                    "new_amount": rub(preview.new_amount),
                    "old_date": preview.old_date.isoformat(),
                    "new_date": preview.new_date.isoformat(),
                    "before": _totals(preview.before),
                    "after": _totals(preview.after),
                    "funding": funding_summary(preview.funding),
                }
            )
        correct_opening(
            request.user,
            account.pk,
            revision=revision,
            confirmation=confirmation,
            **form.cleaned_data,
        )
    except ValidationError as error:
        if any(field not in form.fields for field in error.error_dict):
            return JsonResponse({"error": error.messages[0]}, status=409)
        form.add_error(None, error)
        return JsonResponse({"errors": form.errors.get_json_data()}, status=422)

    message = "Начальный остаток исправлен."
    messages.success(request, message)
    return JsonResponse({"message": message})


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def account_opening(request: HttpRequest, account_id: int) -> JsonResponse:
    account = _target(request, account_id)
    if request.method == "POST":
        return _submit(request, account)
    return _opening_state(request, account)
