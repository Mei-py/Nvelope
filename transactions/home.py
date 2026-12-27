from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Sum, Window
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.formats import date_format
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from access.shell import shell_context
from accounts.models import AccountMovement, MovementType
from accounts.selectors import account_totals
from budgets.models import Budget
from budgets.selectors import get_budget

from .models import ExpenseLine
from .page import selected_month, transaction_forms


def recent_rows(budget: Budget, movements: list[AccountMovement]) -> list[dict[str, object]]:
    expenses = [m.pk for m in movements if m.movement_type == MovementType.EXPENSE]
    lines = (
        ExpenseLine.objects.filter(movement_id__in=expenses, category__budget=budget)
        .filter(Q(category__parent=None) | Q(category__parent__budget=budget))
        .select_related("category__parent")
    )
    categories = {line.movement_id: line.category for line in lines}
    rows = []
    for movement in movements:
        category = categories.get(movement.pk)
        label = category or movement.income_source
        rows.append(
            {
                "id": movement.pk,
                "name": label.name if label else movement.get_movement_type_display(),
                "amount": movement.amount,
                "account_name": movement.account.name,
                "date": movement.effective_date,
                "time": movement.effective_time,
                "comment": movement.comment,
                "icon_id": label.icon_id if label else None,
                "color_id": category.effective_color_id
                if category
                else getattr(label, "color_id", None),
            }
        )
    return rows


def home_summary(budget: Budget, first: date, today: date) -> dict[str, object]:
    last = first.replace(day=monthrange(first.year, first.month)[1])
    accounts = list(budget.accounts.filter(archived_at__isnull=True))
    # Window totals cover the entire month before the five-row limit is applied.
    movements = list(
        AccountMovement.objects.filter(
            account__budget=budget,
            effective_date__range=(first, last),
            movement_type__in=(MovementType.INCOME, MovementType.EXPENSE),
        )
        .filter(Q(income_source=None) | Q(income_source__budget=budget))
        .annotate(
            income=Window(Sum("amount", filter=Q(movement_type=MovementType.INCOME))),
            expenses=Window(Sum("amount", filter=Q(movement_type=MovementType.EXPENSE))),
        )
        .select_related("account", "income_source")
        .order_by("-effective_date", "-effective_time", "-pk")[:5]
    )
    income = spending = Decimal("0.00")
    if movements:
        income = movements[0].income or income
        spending = -(movements[0].expenses or spending)

    day = timedelta(days=1)
    return {
        "total": account_totals(accounts).total,
        "has_accounts": bool(accounts),
        "income": income,
        "spending": spending,
        "difference": income - spending,
        "recent": recent_rows(budget, movements),
        "month": first.isoformat()[:7],
        "month_label": date_format(first, "F Y").capitalize(),
        "previous_month": (first - day).isoformat()[:7] if first > date.min else None,
        "next_month": (last + day).isoformat()[:7] if last < date.max else None,
        "today": today.isoformat(),
        "revision": str(budget.revision),
    }


@never_cache
@login_required
@require_safe
def home(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    today = budget.local_date()
    first = selected_month(request, today)
    summary = home_summary(budget, first, today)
    # A writer may have committed between reading balances and reading movements.
    # Only serialize with writers when the optimistic read actually raced.
    if not Budget.objects.filter(pk=budget.pk, revision=budget.revision).exists():
        with transaction.atomic():
            budget = get_budget(request.user)
            budget.refresh_from_db(from_queryset=Budget.objects.select_for_update())
            today = budget.local_date()
            summary = home_summary(budget, selected_month(request, today), today)
    return render(
        request,
        "transactions/home.html",
        {
            **shell_context(request, "home"),
            **transaction_forms(budget),
            "home": summary,
        },
    )
