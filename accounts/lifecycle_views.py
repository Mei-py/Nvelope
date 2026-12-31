import re
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_safe

from access.shell import shell_context
from budgets.selectors import get_budget
from transactions.history import last_history_date

from .confirmations import preview_funding
from .edit_views import funding_summary
from .lifecycle import (
    archive_account,
    delete_account,
    preview_account_archive,
    preview_account_deletion,
    preview_account_restore,
    restore_account,
)
from .models import Account
from .selectors import has_only_opening, lifecycle_action
from .services import _check_revision, _name_taken
from .templatetags.account_display import account_color, account_icon, rub

_ACTIONS = {
    "archive": (preview_account_archive, archive_account, "Счёт в архиве."),
    "delete": (preview_account_deletion, delete_account, "Счёт удалён."),
    "restore": (preview_account_restore, restore_account, "Счёт восстановлен."),
}
_MAX_BIGINT = 2**63 - 1


@never_cache
@login_required
@require_safe
def account_archive(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    archived = (
        budget.accounts.filter(archived_at__isnull=False)
        .annotate(last_event=last_history_date(budget))
        .order_by("-archived_at", "-pk")
    )
    for account in archived:
        day = account.last_event or budget.local_date(account.archived_at)
        account.history_month = day.isoformat()[:7]
    return render(
        request,
        "accounts/archive.html",
        {
            **shell_context(request, "accounts"),
            "title": "Архив счетов",
            "budget": budget,
            "archived_accounts": archived,
        },
    )


def _state(account: Account, action: str) -> JsonResponse:
    budget = account.budget
    blocked = ""
    if action == "archive" and account.current_balance:
        blocked = (
            "Перед архивацией переведи остаток на другой счёт."
            if account.current_balance > 0
            else "Перед архивацией погаси задолженность по счёту."
        )
    choices = []
    if account.is_default and not blocked:
        others = budget.accounts.filter(archived_at__isnull=True).exclude(pk=account.pk)
        choices = [
            {"id": str(pk), "name": name}
            for pk, name in others.order_by("name", "pk").values_list("pk", "name")
        ]
    delta = -account.current_balance if action == "delete" else Decimal(0)
    return JsonResponse(
        {
            "action": action,
            "funding": funding_summary(preview_funding(budget, delta)),
            "name": account.name,
            "revision": str(budget.revision),
            "amount": str(account.current_balance),
            "amount_label": rub(account.current_balance),
            "replacement_choices": choices,
            "name_conflict": action == "restore" and _name_taken(budget, account.name),
            "blocked": blocked,
            "icon_path": account_icon(account.icon_id),
            "color_light": account_color(account.color_id, "light"),
            "color_dark": account_color(account.color_id, "dark"),
        }
    )


@sensitive_variables()
def _submit(request: HttpRequest, account: Account, action: str) -> JsonResponse:
    data = request.POST
    if data.get("action") not in _ACTIONS:
        raise ValidationError("Неизвестное действие.")
    if data["action"] != action:
        return JsonResponse({"error": "Состояние счёта изменилось. Обновите данные."}, status=409)
    allowed = {"csrfmiddlewaretoken", "action", "revision", "confirmation"}
    allowed.add("name" if action == "restore" else "replacement_id")
    if any(key not in allowed or len(values) != 1 for key, values in data.lists()):
        raise ValidationError("Недопустимые или повторяющиеся поля запроса.")
    revision = data.get("revision", "")
    if not re.fullmatch(r"0|[1-9][0-9]{0,18}", revision) or int(revision) > _MAX_BIGINT:
        raise ValidationError("Некорректная ревизия.")
    _check_revision(account.budget, int(revision))
    options: dict[str, object] = {"revision": account.budget.revision}
    if action == "restore":
        options["name"] = data.get("name")
    elif replacement := data.get("replacement_id"):
        if not re.fullmatch(r"[1-9][0-9]{0,18}", replacement) or int(replacement) > _MAX_BIGINT:
            raise Http404
        options["replacement_id"] = int(replacement)

    preview, write, message = _ACTIONS[action]
    if "confirmation" not in data:
        proposal = preview(request.user, account.pk, **options)
        return JsonResponse(
            {"confirmation": proposal.token, "funding": funding_summary(proposal.funding)}
        )
    write(request.user, account.pk, confirmation=data["confirmation"], **options)
    messages.success(request, message)
    return JsonResponse({"ok": True})


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
@csrf_protect
def account_lifecycle(request: HttpRequest, account_id: int) -> JsonResponse:
    budget = get_budget(request.user)
    account = get_object_or_404(budget.accounts, pk=account_id)
    action = lifecycle_action(account, opening_only=has_only_opening(account))
    try:
        if request.method == "GET":
            return _state(account, action)
        return _submit(request, account, action)
    except ValidationError as error:
        conflict = {"revision", "confirmation"}.intersection(getattr(error, "error_dict", {}))
        return JsonResponse({"error": error.messages[0]}, status=409 if conflict else 422)
