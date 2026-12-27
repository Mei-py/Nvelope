from calendar import monthrange
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Q, Sum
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
        transfer = (
            movement.outgoing_transfer
            if movement.movement_type == MovementType.TRANSFER_OUT
            else None
        )
        destination = transfer.incoming.account.name if transfer else None
        category = categories.get(movement.pk)
        label = category or movement.income_source
        name = label.name if label else movement.get_movement_type_display()
        rows.append(
            {
                "id": movement.pk,
                "name": f"{movement.account.name} → {destination}" if transfer else name,
                "destination": destination,
                "fee": -transfer.fee.amount if transfer and transfer.fee else None,
                "amount": -movement.amount if transfer else movement.amount,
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
    journal = AccountMovement.objects.filter(
        account__budget=budget, effective_date__range=(first, last)
    ).filter(Q(income_source=None) | Q(income_source__budget=budget))
    # Sum all fees even when their transfers have left the five most recent events.
    totals = journal.aggregate(
        income=Sum("amount", filter=Q(movement_type=MovementType.INCOME), default=0),
        spending=Sum(
            "amount",
            filter=Q(movement_type__in=(MovementType.EXPENSE, MovementType.TRANSFER_FEE)),
            default=0,
        ),
    )
    income, spending = totals["income"], -totals["spending"]

    # Only the outgoing movement represents a transfer in the mixed activity list.
    outgoing = Q(
        movement_type=MovementType.TRANSFER_OUT,
        outgoing_transfer__incoming__account__budget=budget,
        outgoing_transfer__incoming__movement_type=MovementType.TRANSFER_IN,
    ) & (
        Q(outgoing_transfer__fee=None)
        | Q(
            outgoing_transfer__fee__account_id=F("account_id"),
            outgoing_transfer__fee__movement_type=MovementType.TRANSFER_FEE,
        )
    )
    movements = list(
        journal.filter(Q(movement_type__in=(MovementType.INCOME, MovementType.EXPENSE)) | outgoing)
        .select_related(
            "account",
            "income_source",
            "outgoing_transfer__incoming__account",
            "outgoing_transfer__fee",
        )
        .order_by("-effective_date", "-effective_time", "-pk")[:5]
    )

    day = timedelta(days=1)
    return {
        "total": account_totals(accounts).total,
        "has_accounts": bool(accounts),
        "can_transfer": len(accounts) >= 2,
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
            "can_transfer": summary["can_transfer"],
        },
    )
