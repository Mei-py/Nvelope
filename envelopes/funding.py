"""Current assignments, independent of the cash and category journals."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.db.models import F, Prefetch, Q, QuerySet, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import Account, AccountMovement
from budgets.models import Budget
from shared.money import parse_money

from .models import Envelope, EnvelopeEntry, EnvelopeSubcategory, EnvelopeVersion, FundingEvent

if TYPE_CHECKING:
    from transactions.models import ExpenseLine

    from .history import MonthHistory

ZERO = Decimal("0.00")


def _entries(budget: Budget) -> QuerySet:
    return EnvelopeEntry.objects.filter(
        (
            Q(event__line=None)
            & (Q(event__movement=None) | Q(event__movement__account__budget=budget))
            & (Q(event__release_event=None) | Q(event__release_event__budget=budget))
        )
        | (
            Q(
                event__line__movement__account__budget=budget,
                event__line__envelope_id=F("envelope_id"),
            )
            & (
                Q(event__line__subcategory=None)
                | Q(event__line__subcategory__envelope_id=F("envelope_id"))
            )
            & (
                Q(event__line__envelope_version=None)
                | Q(event__line__envelope_version__envelope_id=F("envelope_id"))
            )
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
        event__kind__in=("expense", "transfer_fee"),
        event__effective_date__range=(first.replace(day=1), last),
    )
    return dict(
        rows.values("envelope_id")
        .annotate(total=-Sum("amount"))
        .values_list("envelope_id", "total")
    )


@dataclass(frozen=True)
class Position:
    cash: Decimal
    assigned: Decimal
    overdraft: Account | None = None

    @property
    def remainder(self) -> Decimal:
        return self.cash - self.assigned

    @property
    def free(self) -> Decimal:
        return max(ZERO, self.remainder)

    @property
    def gap(self) -> Decimal:
        return max(ZERO, -self.remainder)

    @property
    def blocked(self) -> bool:
        return self.overdraft is not None or self.gap > 0


def assigned(amounts: dict[int, Decimal]) -> Decimal:
    # Negative envelopes have already reduced cash and cannot create free money.
    return sum((value for value in amounts.values() if value > 0), ZERO)


def position(budget: Budget, amounts: dict[int, Decimal] | None = None) -> Position:
    accounts = list(budget.accounts.only("name", "current_balance").order_by("pk"))
    return Position(
        sum((a.current_balance for a in accounts), ZERO),
        assigned(balances(budget) if amounts is None else amounts),
        next((a for a in accounts if a.current_balance < 0), None),
    )


def residual(budget: Budget) -> Decimal:
    return position(budget).remainder


def free_funds(budget: Budget) -> Decimal:
    return position(budget).free


def free_funds_at(budget: Budget, at: datetime) -> Decimal | None:
    """Read the journals as corrected, at an inclusive financial cutoff (D403)."""
    if timezone.is_naive(at):
        raise ValueError("An aware timestamp is required.")
    if budget.free_funds_started_at is None or at < budget.free_funds_started_at:
        return None
    local = at.astimezone(ZoneInfo(budget.timezone))
    day, clock = local.date(), local.time()
    movements = AccountMovement.objects.filter(account__budget=budget).filter(
        Q(effective_date__lt=day)
        | Q(effective_date=day, effective_time__isnull=True)
        | Q(effective_date=day, effective_time__lte=clock)
    )
    entries = _entries(budget).filter(
        Q(event__effective_date__lt=day)
        | Q(event__effective_date=day, event__effective_time__lte=clock)
    )
    amounts = dict(
        entries.values("envelope_id")
        .annotate(total=Sum("amount"))
        .values_list("envelope_id", "total")
    )
    return Position(_sum(movements), assigned(amounts)).free


def read_month(envelope: Envelope, first: date) -> "MonthHistory":
    from .history import MonthHistory, Movement

    rows = _entries(envelope.budget).filter(envelope=envelope)
    opening = _sum(rows.filter(event__effective_date__lt=first))
    last = first.replace(day=monthrange(first.year, first.month)[1])
    month = (
        rows.filter(event__effective_date__range=(first, last))
        .select_related("event__line__subcategory")
        .order_by(
            "-event__effective_date",
            "-event__effective_time",
            "-event__budget_revision",
            "-event_id",
            "-pk",
        )
    )
    movements = []
    total = ZERO
    for row in month:
        event = row.event
        child = event.line.subcategory if event.line_id else None
        kind = "reallocation"
        title = event.get_kind_display()
        if event.kind in ("expense", "transfer_fee"):
            kind = "expense"
            if event.kind == "expense":
                title = child.name if child else envelope.name
            total -= row.amount
        elif event.kind in ("allocation", "opening_savings", "receipt_refill"):
            kind = "allocation"
            if event.kind == "allocation":
                title = "Из свободных средств"
        movements.append(
            Movement(
                event.effective_date,
                kind,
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
    defer_coverage: bool = False,
) -> dict:
    if new and (envelope_id or child_id) or not new and not envelope_id:
        raise ValidationError("Выберите один конверт.")
    amounts = balances(budget)
    if envelope_id:
        envelope = get_object_or_404(budget.envelopes, pk=envelope_id, archived_at=None)
        if child_id:
            get_object_or_404(envelope.subcategories, pk=child_id, archived_at=None)
    available = amounts.get(envelope_id, ZERO)
    current = position(budget, amounts)
    # A previous deficit is independent of this purchase.
    needed = max(ZERO, amount - max(ZERO, available))
    possible = ZERO if current.blocked else min(needed, current.free)
    automatic = new and possible == needed and not defer_coverage
    addition = possible if use_free or automatic else ZERO
    after = parse_money(available + addition - amount)
    projected = Position(
        current.cash - amount, current.assigned - max(ZERO, available) + max(ZERO, after)
    )
    can_save = not needed or defer_coverage or addition > 0
    return dict(
        balance=available,
        free=current.free,
        needed=needed,
        missing=needed - possible,
        addition=addition,
        after=after,
        free_after=projected.free,
        gap_after=projected.gap,
        blocked=bool(needed and current.blocked),
        can_save=can_save,
        outside=False,
    )


def current_version(budget: Budget, envelope_id: int) -> EnvelopeVersion:
    # An inline envelope can already have its first version in the pending revision.
    version = (
        EnvelopeVersion.objects.filter(
            envelope__budget=budget,
            envelope_id=envelope_id,
            budget_revision__lte=budget.revision + 1,
        )
        .order_by("-budget_revision")
        .first()
    )
    if version is None:
        raise ValidationError("Проверьте историю настроек конверта.")
    return version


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
