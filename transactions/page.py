from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse, QueryDict
from django.shortcuts import render
from django.utils.formats import date_format
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from access.shell import shell_context
from accounts.forms import AccountCreateForm
from budgets.models import Budget
from budgets.selectors import get_budget
from categories.forms import IncomeSourceForm
from categories.models import ExpenseCategory
from envelopes.forms import EnvelopeForm
from envelopes.selectors import preview_card
from shared.months import parse_month, selected_month

from .history import transaction_history


def transaction_forms(budget: Budget) -> dict[str, object]:
    return {
        "create_form": AccountCreateForm(budget=budget, first=True),
        "expense_envelope_form": EnvelopeForm(auto_id="id_draft_%s"),
        "expense_child_icon": EnvelopeForm(prefix="expense-child")["icon_id"],
        "expense_envelope_preview": preview_card(),
        "source_form": IncomeSourceForm(auto_id="id_source_%s"),
    }


def _period(params: QueryDict, today: date) -> tuple[date, date, bool]:
    start, end = params.get("start"), params.get("end")
    try:
        if not start and not end:
            first = parse_month(params.get("month") or None, today)
            return first, first.replace(day=monthrange(first.year, first.month)[1]), False
        if start and end and not params.get("month"):
            first, last = date.fromisoformat(start), date.fromisoformat(end)
            if first.isoformat() == start and last.isoformat() == end and first <= last:
                return first, last, True
    except ValueError:
        pass
    raise ValidationError("Укажите корректный период.")


def _reference(value: str) -> int:
    if not value.isascii() or not value.isdecimal() or len(value) > 19:
        raise Http404
    return int(value)


def _categories(budget: Budget) -> list[ExpenseCategory]:
    groups = defaultdict(list)
    for category in budget.expense_categories.select_related("legacy_map").order_by(
        "created_at", "pk"
    ):
        groups[category.parent_id].append(category)
    return [item for root in groups[None] for item in (root, *groups[root.pk])]


def _history_context(request: HttpRequest, budget: Budget) -> dict[str, object]:
    today = budget.local_date()
    # Keep search text and financial filters out of navigable links and request URLs.
    params = request.POST
    if request.method == "POST":
        start, end, custom = _period(params, today)
        account = params.get("account")
    else:
        start = selected_month(request, today)
        end = start.replace(day=monthrange(start.year, start.month)[1])
        custom = False
        account = request.GET.get("account")
    account_id = _reference(account) if account else None
    label = params.get("label")
    purpose = category_id = source_id = None
    if label:
        group, _, value = label.partition(":")
        if group in ("envelope", "child"):
            purpose = label
        elif group == "category":
            category_id = _reference(value)
        elif group == "source":
            source_id = _reference(value)
        else:
            raise ValidationError("Выберите категорию или источник дохода.")

    history = transaction_history(
        request.user,
        start,
        end,
        account_id=account_id,
        kind=params.get("kind") or None,
        search=params.get("q", ""),
        category_id=category_id,
        purpose=purpose,
        source_id=source_id,
        min_amount=params.get("min_amount", "").strip() or None,
        max_amount=params.get("max_amount", "").strip() or None,
        cursor=params.get("cursor") or None,
    )
    first = start.replace(day=1)
    last = end.replace(day=monthrange(end.year, end.month)[1])
    day = timedelta(days=1)
    label = date_format(start, "F Y").capitalize()
    if custom:
        label = date_format(start, "d.m.Y")
        if start != end:
            start_format = "d.m" if start.year == end.year else "d.m.Y"
            label = f"{date_format(start, start_format)} – {date_format(end, 'd.m.Y')}"
    accounts = list(budget.accounts.order_by("created_at", "pk"))
    return {
        "history": history,
        "account_id": account_id,
        "accounts": accounts,
        "can_transfer": sum(account.archived_at is None for account in accounts) >= 2,
        "categories": [c for c in _categories(budget) if not hasattr(c, "legacy_map")],
        "history_envelopes": budget.envelopes.prefetch_related("subcategories").order_by("name"),
        "sources": budget.income_sources.order_by("created_at", "pk"),
        "current_month": today.isoformat()[:7],
        "month": start.isoformat()[:7],
        "month_label": label,
        "previous_month": (first - day).isoformat()[:7] if first > date.min else None,
        "next_month": (last + day).isoformat()[:7] if last < date.max else None,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "custom_range": custom,
    }


@never_cache
@login_required
@require_POST
def history_results(request: HttpRequest) -> HttpResponse:
    try:
        context = _history_context(request, get_budget(request.user))
    except ValidationError as error:
        code = getattr(error, "code", None) or "invalid"
        return JsonResponse(
            {"error": error.messages[0], "code": code},
            status=409 if code == "invalid_cursor" else 400,
        )
    return render(request, "transactions/history_fragment.html", context)


@never_cache
@login_required
@require_safe
def operations(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    context = _history_context(request, budget)
    return render(
        request,
        "transactions/operations.html",
        {
            **shell_context(request, "transactions"),
            **transaction_forms(budget),
            **context,
        },
    )
