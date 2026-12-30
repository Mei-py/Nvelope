"""Current assignments, independent of the cash and category journals."""

from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError
from django.db.models import F, Prefetch, Q, QuerySet, Sum
from django.shortcuts import get_object_or_404

from budgets.models import Budget

from .models import Envelope, EnvelopeEntry, EnvelopeSubcategory, FundingEvent

if TYPE_CHECKING:
    from transactions.models import ExpenseLine

    from .history import MonthHistory

ZERO = Decimal("0.00")


def _entries(budget: Budget) -> QuerySet:
    return EnvelopeEntry.objects.filter(
        Q(event__line=None, event__kind="allocation")
        | Q(
            event__line__movement__account__budget=budget, event__line__envelope_id=F("envelope_id")
        ),
        event__budget=budget,
        envelope__budget=budget,
    )


def _sum(rows: QuerySet) -> Decimal:
    return rows.aggregate(value=Sum("amount", default=ZERO))["value"]


def balances(budget: Budget) -> dict[int, Decimal]:
    return dict(
        _entries(budget)
        .values("envelope_id")
        .annotate(total=Sum("amount"))
        .values_list("envelope_id", "total")
    )


def balance(envelope: Envelope) -> Decimal:
    return _sum(_entries(envelope.budget).filter(envelope=envelope))


def spent(budget: Budget, first: date) -> dict[int, Decimal]:
    last = first.replace(day=monthrange(first.year, first.month)[1])
    rows = _entries(budget).filter(
        event__kind="expense", event__effective_date__range=(first.replace(day=1), last)
    )
    return dict(
        rows.values("envelope_id")
        .annotate(total=-Sum("amount"))
        .values_list("envelope_id", "total")
    )


def residual(budget: Budget) -> Decimal:
    # Outside holdings have no postings until attributed savings ship.
    cash = budget.accounts.filter(include_in_budget=True).aggregate(
        value=Sum("current_balance", default=ZERO)
    )["value"]
    return cash - _sum(_entries(budget))


def free_funds(budget: Budget) -> Decimal:
    return max(ZERO, residual(budget))


def read_month(envelope: Envelope, first: date) -> "MonthHistory":
    from .history import MonthHistory, Movement

    rows = _entries(envelope.budget).filter(envelope=envelope)
    opening = _sum(rows.filter(event__effective_date__lt=first))
    last = first.replace(day=monthrange(first.year, first.month)[1])
    month = (
        rows.filter(event__effective_date__range=(first, last))
        .select_related("event__line__subcategory")
        .order_by("-event__effective_date", "-event__effective_time", "-pk")
    )
    movements = []
    total = ZERO
    for row in month:
        event = row.event
        child = event.line.subcategory if event.line_id else None
        title = "Из свободных средств"
        if event.kind == "expense":
            title = child.name if child else envelope.name
            total -= row.amount
        movements.append(
            Movement(
                event.effective_date,
                event.kind,
                title,
                row.amount,
                subcategory_id=child.pk if child else None,
            )
        )
    return MonthHistory(opening, tuple(movements), total)


def choices(budget: Budget) -> list[dict]:
    amounts = balances(budget)
    active = EnvelopeSubcategory.objects.filter(archived_at=None).order_by("name", "pk")
    return [
        dict(
            id=str(e.pk),
            name=e.name,
            icon_id=e.icon_id,
            color_id=e.color_id,
            balance=str(amounts.get(e.pk, ZERO)),
            subcategories=[
                dict(id=str(c.pk), name=c.name, icon_id=c.icon_id) for c in e.subcategories.all()
            ],
        )
        for e in budget.envelopes.filter(archived_at=None)
        .prefetch_related(Prefetch("subcategories", queryset=active))
        .order_by("name", "pk")
    ]


def funding_preview(
    budget: Budget,
    amount: Decimal,
    envelope_id: int | None,
    child_id: int | None,
    *,
    new: bool,
    use_free: bool,
    outside: bool,
) -> dict:
    if new and (envelope_id or child_id) or not new and not envelope_id:
        raise ValidationError("Выберите один конверт.")
    available = ZERO
    if envelope_id:
        envelope = get_object_or_404(budget.envelopes, pk=envelope_id, archived_at=None)
        if child_id:
            get_object_or_404(envelope.subcategories, pk=child_id, archived_at=None)
        available = balance(envelope)
    free = free_funds(budget)
    needed = ZERO if outside else max(ZERO, amount - available)
    blocked = bool(needed and budget.accounts.filter(current_balance__lt=0).exists())
    missing = max(ZERO, needed - free)
    can_save = not blocked and not missing and bool(not needed or new or use_free)
    after = available if outside else available + needed - amount
    return dict(
        balance=available,
        free=free,
        needed=needed,
        missing=missing,
        after=after,
        free_after=max(ZERO, free - needed),
        blocked=blocked,
        can_save=can_save,
        outside=outside,
    )


def record_purchase(budget: Budget, line: "ExpenseLine", addition: Decimal) -> None:
    movement = line.movement
    for kind, amount in (("allocation", addition), ("expense", -line.amount)):
        if not amount:
            continue
        event = FundingEvent.objects.create(
            budget=budget,
            line=line,
            kind=kind,
            budget_revision=budget.revision + 1,
            effective_date=movement.effective_date,
            effective_time=movement.effective_time,
        )
        EnvelopeEntry.objects.create(event=event, envelope_id=line.envelope_id, amount=amount)
