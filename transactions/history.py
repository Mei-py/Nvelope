from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal
from itertools import groupby
from operator import attrgetter

from django.contrib.auth.models import AnonymousUser, User
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Case, F, OuterRef, Q, QuerySet, Subquery, Sum, When
from django.db.models.functions import Coalesce
from django.http import Http404

from accounts.models import AccountMovement, MovementType
from budgets.models import Budget
from budgets.selectors import get_budget

from .history_filters import filter_events
from .services import validate_reference_ids

PAGE_SIZE = 50
Money = Decimal | str | int
ZERO = Decimal("0.00")
KINDS = {
    "income": MovementType.INCOME,
    "expense": MovementType.EXPENSE,
    "transfer": MovementType.TRANSFER_OUT,
    "adjustment": MovementType.ADJUSTMENT,
}


@dataclass(frozen=True)
class HistoryTotals:
    income: Decimal
    spending: Decimal
    credits: Decimal | None = None
    debits: Decimal | None = None

    @property
    def difference(self) -> Decimal:
        return self.income - self.spending


@dataclass(frozen=True)
class HistoryRow:
    id: int
    kind: str
    date: date
    time: time
    amount: Decimal
    fee: Decimal | None
    name: str
    comment: str
    account_name: str
    destination: str | None
    icon_id: str | None
    color_id: str | None
    archived: bool


@dataclass(frozen=True)
class HistoryDay:
    date: date
    rows: tuple[HistoryRow, ...]
    totals: HistoryTotals

    @property
    def net(self) -> Decimal:
        """Use account cash flow only when a single account is selected."""
        if self.totals.credits is not None and self.totals.debits is not None:
            return self.totals.credits - self.totals.debits
        return self.totals.difference


@dataclass(frozen=True)
class History:
    days: tuple[HistoryDay, ...]
    totals: HistoryTotals
    revision: int
    next_cursor: str | None
    continues_day: bool


@dataclass(frozen=True)
class _Selection:
    start: date
    end: date
    account_id: int | None
    kind: str | None
    search: str
    category_id: int | None
    purpose: str | None
    source_id: int | None
    min_amount: Money | None
    max_amount: Money | None


def _events(
    budget: Budget, start: date, end: date, account_id: int | OuterRef | None = None
) -> QuerySet[AccountMovement]:
    # One outgoing leg represents both accounts and the optional fee.
    outgoing = (
        Q(
            movement_type=MovementType.TRANSFER_OUT,
            outgoing_transfer__incoming__account__budget=budget,
            outgoing_transfer__incoming__movement_type=MovementType.TRANSFER_IN,
            outgoing_transfer__incoming__amount=-F("amount"),
            outgoing_transfer__incoming__effective_date=F("effective_date"),
            outgoing_transfer__incoming__effective_time=F("effective_time"),
        )
        & ~Q(outgoing_transfer__incoming__account_id=F("account_id"))
        & (
            Q(outgoing_transfer__fee=None)
            | Q(
                outgoing_transfer__fee__account_id=F("account_id"),
                outgoing_transfer__fee__movement_type=MovementType.TRANSFER_FEE,
                outgoing_transfer__fee__effective_date=F("effective_date"),
                outgoing_transfer__fee__effective_time=F("effective_time"),
            )
        )
    )
    # The unique movement constraint on ExpenseLine keeps this join one-to-one.
    expense = Q(
        movement_type=MovementType.EXPENSE,
        expense_lines__category__budget=budget,
        expense_lines__amount=-F("amount"),
    ) & (
        Q(expense_lines__category__parent=None) | Q(expense_lines__category__parent__budget=budget)
    )
    expense |= (
        Q(
            movement_type=MovementType.EXPENSE,
            expense_lines__envelope__budget=budget,
            expense_lines__amount=-F("amount"),
        )
        & (
            Q(expense_lines__subcategory=None)
            | Q(expense_lines__subcategory__envelope_id=F("expense_lines__envelope_id"))
        )
        & (
            Q(expense_lines__envelope_version=None)
            | Q(expense_lines__envelope_version__envelope_id=F("expense_lines__envelope_id"))
        )
    )
    income = Q(movement_type=MovementType.INCOME) & (
        Q(income_source=None) | Q(income_source__budget=budget)
    )
    events = AccountMovement.objects.filter(
        income | expense | outgoing | Q(movement_type=MovementType.ADJUSTMENT),
        account__budget=budget,
        effective_date__range=(start, end),
    )
    payer = Q(movement_type=MovementType.TRANSFER_OUT)
    if account_id is not None:
        events = events.filter(
            Q(account_id=account_id)
            | Q(
                movement_type=MovementType.TRANSFER_OUT,
                outgoing_transfer__incoming__account_id=account_id,
            )
        )
        payer &= Q(account_id=account_id)
    # Home sums these expressions in SQL. History groups the same values by day.
    return events.annotate(
        receipt=Case(When(movement_type=MovementType.INCOME, then="amount"), default=ZERO),
        cost=Case(
            When(movement_type=MovementType.EXPENSE, then=-F("amount")),
            When(
                payer & Q(outgoing_transfer__fee__isnull=False),
                then=-F("outgoing_transfer__fee__amount"),
            ),
            default=ZERO,
        ),
    )


def last_history_date(budget: Budget) -> Subquery:
    """Annotate each account with its latest visible event, including incoming transfers."""
    events = _events(budget, date.min, date.max, OuterRef("pk"))
    return Subquery(events.order_by("-effective_date").values("effective_date")[:1])


def _ordered(events: QuerySet[AccountMovement]) -> QuerySet[AccountMovement]:
    return (
        events.select_related(
            "account",
            "income_source",
            "outgoing_transfer__incoming__account",
            "outgoing_transfer__fee",
        )
        .annotate(
            category_name=Coalesce(
                "expense_lines__subcategory__name",
                "expense_lines__envelope__name",
                "expense_lines__category__name",
            ),
            category_icon=Coalesce(
                "expense_lines__subcategory__icon_id",
                "expense_lines__envelope__icon_id",
                "expense_lines__category__icon_id",
            ),
            category_color=Case(
                When(
                    expense_lines__envelope__isnull=False, then="expense_lines__envelope__color_id"
                ),
                When(
                    expense_lines__category__parent=None, then="expense_lines__category__color_id"
                ),
                default="expense_lines__category__parent__color_id",
            ),
        )
        .order_by("-effective_date", "-effective_time", "-pk")
    )


def _row(event: AccountMovement, account_id: int | None = None) -> HistoryRow:
    kind = event.movement_type
    name = event.get_movement_type_display()
    amount = event.amount
    archived = event.account.archived_at is not None
    destination = fee = icon = color = None
    if kind == MovementType.TRANSFER_OUT:
        transfer = event.outgoing_transfer
        receiver = transfer.incoming.account
        destination = receiver.name
        archived = archived or receiver.archived_at is not None
        kind, name = "transfer", "Перевод"
        amount = event.amount if account_id == event.account_id else transfer.incoming.amount
        fee = -transfer.fee.amount if transfer.fee else None
    elif kind == MovementType.EXPENSE:
        name, icon, color = event.category_name, event.category_icon, event.category_color
    elif event.income_source:
        source = event.income_source
        name, icon, color = source.name, source.icon_id, source.color_id
    return HistoryRow(
        id=event.pk,
        kind=kind,
        date=event.effective_date,
        time=event.effective_time,
        amount=amount,
        fee=fee,
        name=name,
        comment=event.comment,
        account_name=event.account.name,
        destination=destination,
        icon_id=icon,
        color_id=color,
        archived=archived,
    )


def home_activity(
    budget: Budget, start: date, end: date
) -> tuple[HistoryTotals, tuple[HistoryRow, ...]]:
    events = _events(budget, start, end).exclude(movement_type=MovementType.ADJUSTMENT)
    totals = events.aggregate(income=Sum("receipt", default=0), spending=Sum("cost", default=0))
    return HistoryTotals(**totals), tuple(_row(event) for event in _ordered(events)[:5])


def _daily_totals(
    events: QuerySet[AccountMovement], account_id: int | None
) -> dict[date, HistoryTotals]:
    # Aggregate before applying the cursor so a split day has one stable total.
    totals = {"income": Sum("receipt"), "spending": Sum("cost")}
    if account_id is not None:
        transfer = Q(movement_type=MovementType.TRANSFER_OUT)
        own = Q(account_id=account_id)
        totals["credits"] = Sum(
            Case(
                When(transfer & ~own, then=-F("amount")),
                When(amount__gt=0, then="amount"),
                default=ZERO,
            )
        )
        totals["debits"] = Sum(
            Case(
                When(transfer & own, then=-F("amount") + F("cost")),
                When(own & Q(amount__lt=0), then=-F("amount")),
                default=ZERO,
            )
        )
    result = {}
    for item in events.values("effective_date").annotate(**totals):
        day = item.pop("effective_date")
        result[day] = HistoryTotals(**item)
    return result


def _history(budget: Budget, selection: _Selection, cursor: str | None) -> History:
    account_id = selection.account_id
    if account_id is not None and not budget.accounts.filter(pk=account_id).exists():
        raise Http404
    events = _events(budget, selection.start, selection.end, account_id)
    if selection.kind is not None:
        events = events.filter(movement_type=KINDS[selection.kind])
    events = filter_events(
        events,
        budget,
        kind=selection.kind,
        search=selection.search,
        category_id=selection.category_id,
        purpose=selection.purpose,
        source_id=selection.source_id,
        min_amount=selection.min_amount,
        max_amount=selection.max_amount,
    )
    # Bind the position to the exact selection without exposing search text in the token.
    signer = signing.Signer(
        salt=f"transactions.history.v1:{budget.pk}:{budget.revision}:{selection!r}"
    )
    page = _ordered(events)
    previous_day = None
    if cursor is not None:
        message = "История изменилась. Обновите список операций."
        if not isinstance(cursor, str) or not cursor.isascii() or len(cursor) > 256:
            raise ValidationError(message, code="invalid_cursor")
        try:
            day, at, pk = signer.unsign_object(cursor)
        except signing.BadSignature as exc:
            raise ValidationError(message, code="invalid_cursor") from exc
        previous_day = date.fromisoformat(day)
        page = page.filter(
            Q(effective_date__lt=day)
            | Q(effective_date=day, effective_time__lt=at)
            | Q(effective_date=day, effective_time=at, pk__lt=pk)
        )

    batch = list(page[: PAGE_SIZE + 1])
    next_cursor = None
    if len(batch) > PAGE_SIZE:
        batch.pop()
        last = batch[-1]
        next_cursor = signer.sign_object(
            [last.effective_date.isoformat(), last.effective_time.isoformat(), last.pk]
        )
    daily = _daily_totals(events, account_id)
    days = []
    for day, group in groupby(batch, key=attrgetter("effective_date")):
        # A concurrent write may have removed this day between the two queries.
        # The outer revision check discards the entire read in that case.
        if day in daily:
            days.append(
                HistoryDay(day, tuple(_row(event, account_id) for event in group), daily[day])
            )
    period = HistoryTotals(
        income=sum((d.income for d in daily.values()), ZERO),
        spending=sum((d.spending for d in daily.values()), ZERO),
        credits=sum((d.credits for d in daily.values()), ZERO) if account_id else None,
        debits=sum((d.debits for d in daily.values()), ZERO) if account_id else None,
    )
    continues = bool(days and days[0].date == previous_day)
    return History(tuple(days), period, budget.revision, next_cursor, continues)


def transaction_history(
    user: User | AnonymousUser,
    start: date,
    end: date,
    *,
    account_id: int | None = None,
    kind: str | None = None,
    search: str = "",
    category_id: int | None = None,
    purpose: str | None = None,
    source_id: int | None = None,
    min_amount: Money | None = None,
    max_amount: Money | None = None,
    cursor: str | None = None,
) -> History:
    """Read one inclusive period, retrying under the budget lock after a concurrent write."""
    budget = get_budget(user)
    if type(start) is not date or type(end) is not date or start > end:
        raise ValidationError("Укажите корректный период.")
    if kind is not None and (not isinstance(kind, str) or kind not in KINDS):
        raise ValidationError("Укажите корректный тип операции.")
    if account_id is not None:
        validate_reference_ids(account_id)
    selection = _Selection(
        start,
        end,
        account_id,
        kind,
        search,
        category_id,
        purpose,
        source_id,
        min_amount,
        max_amount,
    )
    result = _history(budget, selection, cursor)
    if Budget.objects.filter(pk=budget.pk, revision=budget.revision).exists():
        return result
    with transaction.atomic():
        budget = get_budget(user)
        budget.refresh_from_db(from_queryset=Budget.objects.select_for_update())
        return _history(budget, selection, cursor)
