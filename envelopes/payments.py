"""Bill schedules use the original due date for identity and the current date for coverage."""

from calendar import monthrange
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from itertools import groupby

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Prefetch

from access.models import FundingPeriod
from budgets.models import Budget
from budgets.transactions import advance_revision, check_revision
from shared.money import parse_money
from shared.names import normalize_name

from .models import PaymentFrequency, PaymentOccurrence, PaymentSchedule, PaymentScheduleVersion
from .payment_models import ZERO

INVALID = "Проверьте выбранный платёж."


def _month(day: date, offset: int, wanted: int) -> date:
    years, index = divmod(day.month - 1 + offset, 12)
    year, month = day.year + years, index + 1
    return date(year, month, min(wanted, monthrange(year, month)[1]))


def period_end(today: date, period: str, custom: date | None = None) -> date:
    if period == FundingPeriod.DAYS30:
        return today + timedelta(days=29)
    if period in (FundingPeriod.MONTH, FundingPeriod.NEXT_MONTH):
        return _month(today, int(period == FundingPeriod.NEXT_MONTH), 31)
    if (
        period == FundingPeriod.CUSTOM
        and type(custom) is date
        and today <= custom <= _month(today, 120, 31)
    ):
        return custom
    raise ValidationError("Выберите дату в пределах ближайших десяти лет.")


def _lock(budget: Budget, *, writing: bool = True) -> None:
    active = Budget.objects.select_for_update(of=("self",)).filter(
        pk=budget.pk, owner_id=budget.owner_id, owner__is_active=True
    )
    if writing:
        active = active.filter(free_funds_started_at__isnull=False)
    current = active.first()
    if not current:
        raise ValidationError(INVALID)
    if writing:
        check_revision(current, budget.revision)


def _check_date(budget: Budget, day: date) -> None:
    today = budget.local_date()
    if type(day) is not date or day.year < 1900 or day > _month(today, 120, 31):
        raise ValidationError("Проверьте дату платежа.")


@transaction.atomic
def create_payment(
    budget: Budget,
    envelope_id: int | None,
    name: str,
    amount: Decimal,
    due_date: date,
    frequency: str = PaymentFrequency.ONCE,
    *,
    advance: bool = True,
) -> PaymentOccurrence:
    _lock(budget)
    _check_date(budget, due_date)
    schedule = PaymentSchedule.objects.create(
        budget=budget,
        envelope_id=envelope_id,
        name=name,
        frequency=frequency,
        start_date=due_date,
        monthly_day=due_date.day,
    )
    version = schedule.versions.create(
        effective_date=due_date,
        amount=amount,
        name=schedule.name,
        frequency=frequency,
        monthly_day=due_date.day,
    )
    item = schedule.occurrences.create(version=version, original_due_date=due_date)
    if advance:
        advance_revision(budget)
    return item


@transaction.atomic
def link_payment(
    budget: Budget, schedule_id: int, envelope_id: int | None, *, advance: bool = True
) -> None:
    _lock(budget)
    schedule = budget.payment_schedules.filter(pk=schedule_id).first()
    if not schedule:
        raise ValidationError(INVALID)
    schedule.envelope_id = envelope_id
    schedule.save(update_fields=["envelope", "updated_at"])
    if advance:
        advance_revision(budget)


def _materialize(budget: Budget, through: date) -> None:
    # Fill missing identity keys only. A revised date can move an item into an earlier window.
    existing = set(
        PaymentOccurrence.objects.filter(schedule__budget=budget).values_list(
            "schedule_id", "original_due_date"
        )
    )
    missing = []
    schedules = budget.payment_schedules.filter(
        start_date__lte=_month(through, 0, 31)
    ).prefetch_related("versions")
    for schedule in schedules:
        start = schedule.start_date
        versions = sorted(schedule.versions.all(), key=lambda v: v.effective_date)
        position = 0
        count = (through.year - start.year) * 12 + through.month - start.month + 1
        for offset in range(count):
            day = _month(start, offset, schedule.monthly_day)
            if schedule.end_date and day >= schedule.end_date:
                break
            while position + 1 < len(versions) and versions[position + 1].effective_date <= day:
                position += 1
            version = versions[position]
            if version.frequency == PaymentFrequency.ONCE and day > version.effective_date:
                break
            if (schedule.pk, day) not in existing:
                row = PaymentOccurrence(schedule=schedule, version=version, original_due_date=day)
                if row.due_date <= through:
                    missing.append(row)
    if missing:
        PaymentOccurrence.objects.bulk_create(missing, batch_size=500)


def _loaded(budget: Budget):
    from transactions.models import ExpenseLine

    owned = ExpenseLine.objects.filter(
        movement__account__budget_id=budget.pk, envelope__budget_id=budget.pk
    )
    return (
        PaymentOccurrence.objects.filter(schedule__budget=budget, cancelled=False)
        .select_related("version", "schedule")
        .prefetch_related(Prefetch("expense_lines", queryset=owned, to_attr="_owned_lines"))
    )


@transaction.atomic
def occurrences(
    budget: Budget, through: date, *, include_materialized: bool = False, materialize: bool = True
) -> list[PaymentOccurrence]:
    if type(through) is not date or through > _month(budget.local_date(), 122, 31):
        raise ValidationError("Проверьте период платежей.")
    if materialize:
        _lock(budget, writing=False)
        _materialize(budget, through)
    return sorted(
        (item for item in _loaded(budget) if include_materialized or item.due_date <= through),
        key=lambda item: (item.due_date, item.pk),
    )


def active_links(
    budget: Budget, today: date, items: list[PaymentOccurrence]
) -> dict[int, PaymentSchedule]:
    """Keep unpaid bills and ongoing series, even between two monthly occurrences."""
    unpaid = {row.schedule_id for row in items if row.outstanding}
    return {
        schedule.pk: schedule
        for schedule in budget.payment_schedules.filter(
            envelope__budget=budget, envelope__archived_at=None
        ).order_by("pk")
        if schedule.pk in unpaid
        or (
            schedule.frequency == PaymentFrequency.MONTHLY
            and (schedule.end_date is None or schedule.end_date > today)
        )
    }


def _open(budget: Budget, occurrence_id: int) -> PaymentOccurrence:
    _lock(budget)
    item = _loaded(budget).filter(pk=occurrence_id).first()
    if not item or not item.outstanding:
        raise ValidationError(INVALID)
    return item


def _cancel(item: PaymentOccurrence, *, frequency_change: bool = False) -> None:
    if item.outstanding:
        if item.paid:
            item.closed_for_less = True
        else:
            item.cancelled = True
            item.cancelled_by_frequency = frequency_change
        item.save(
            update_fields=["closed_for_less", "cancelled", "cancelled_by_frequency", "updated_at"]
        )


@transaction.atomic
def cancel_payment(budget: Budget, occurrence_id: int, *, series: bool = False) -> None:
    item = _open(budget, occurrence_id)
    if series:
        schedule = item.schedule
        schedule.end_date = item.original_due_date
        schedule.save(update_fields=["end_date", "updated_at"])
        for row in _loaded(budget).filter(
            schedule=schedule, original_due_date__gte=item.original_due_date
        ):
            _cancel(row)
    else:
        _cancel(item)
    advance_revision(budget)


@transaction.atomic
def delete_unused_series(budget: Budget, occurrence_id: int) -> None:
    """D429. An erroneous series must have no payment or historical dependencies."""
    schedule = _open(budget, occurrence_id).schedule
    items = schedule.occurrences.all()
    protected = "У платежа есть история. Вместо удаления можно отменить будущие платежи."
    if schedule.end_date or items.filter(expense_lines__isnull=False).exists():
        raise ValidationError(protected)
    if items.filter(cancelled=True).exists() or items.filter(closed_for_less=True).exists():
        raise ValidationError(protected)
    # A corrected or deleted expense can still reference the series in its audit snapshot.
    ids = set(items.values_list("pk", flat=True))
    snapshots = budget.transaction_revisions.values_list("before", "after").iterator()
    for pair in snapshots:
        for snapshot in pair:
            if snapshot and any(
                line.get("occurrence_id") in ids for line in snapshot.get("lines", [])
            ):
                raise ValidationError(protected)
    items.delete()
    schedule.versions.all().delete()
    schedule.delete()
    advance_revision(budget)


def _revise(item: PaymentOccurrence, changes: dict) -> PaymentScheduleVersion:
    schedule = item.schedule
    start = item.original_due_date
    original = item.version
    defaults = {k: getattr(original, k) for k in ("name", "amount", "frequency", "monthly_day")}
    version, _ = schedule.versions.update_or_create(
        effective_date=start, defaults={**defaults, **changes}
    )
    # A new series value supersedes future defaults for this field alone.
    for later in schedule.versions.filter(effective_date__gt=start):
        for key, value in changes.items():
            setattr(later, key, value)
        later.save()
    if "name" in changes:
        schedule.name = changes["name"]
    if "frequency" in changes:
        schedule.frequency = changes["frequency"]
    schedule.save()
    return version


@transaction.atomic
def edit_payment(
    budget: Budget,
    occurrence_id: int,
    *,
    series: bool = False,
    name: str | None = None,
    amount: Decimal | None = None,
    due_date: date | None = None,
    frequency: str | None = None,
) -> PaymentOccurrence:
    item = _open(budget, occurrence_id)
    changes = {}
    if name is not None:
        changes["name"] = normalize_name(name)
    if amount is not None:
        changes["amount"] = parse_money(amount)
    if due_date is not None:
        _check_date(budget, due_date)
        if (series or frequency is not None) and due_date.replace(
            day=1
        ) != item.original_due_date.replace(day=1):
            raise ValidationError(
                "Для всей серии выберите день в исходном месяце платежа. "
                "Для переноса в другой месяц выберите только этот платёж."
            )
        changes["monthly_day"] = due_date.day
    if frequency is not None:
        changes["frequency"] = frequency
        series = True
    if not changes:
        raise ValidationError(INVALID)
    if series:
        if frequency == PaymentFrequency.MONTHLY:
            # Only reverse automatic cancellations. The explicit cancellation cutoff
            # remains in force, even when old arrears are edited.
            suppressed = item.schedule.occurrences.filter(
                cancelled_by_frequency=True, original_due_date__gt=item.original_due_date
            )
            if item.schedule.end_date:
                suppressed = suppressed.filter(original_due_date__lt=item.schedule.end_date)
            suppressed.update(cancelled=False, cancelled_by_frequency=False)
        # Capture generated occurrences before changing their defaults. Paid rows retain
        # their actual names, amounts, dates and links even when sharing a version.
        future = list(
            _loaded(budget).filter(
                schedule=item.schedule, original_due_date__gt=item.original_due_date
            )
        )
        version = _revise(item, changes)
        for row in future:
            if row.paid or row.closed_for_less:
                if row.version.effective_date >= item.original_due_date:
                    row.individual_name = row.name
                    row.individual_amount = row.amount
                    row.revised_date = row.due_date
                    row.save()
                if frequency == PaymentFrequency.ONCE:
                    _cancel(row, frequency_change=True)
                continue
            if frequency == PaymentFrequency.ONCE:
                _cancel(row, frequency_change=True)
                continue
            if row.version.effective_date < item.original_due_date:
                row.version = version
                row.save(update_fields=["version", "updated_at"])
        item.version = version
    if name is not None:
        item.individual_name = "" if series else changes["name"]
    if amount is not None:
        item.individual_amount = None if series else changes["amount"]
    if due_date is not None:
        item.revised_date = (
            None
            if series and _month(item.original_due_date, 0, due_date.day) == due_date
            else due_date
        )
    item.save()
    advance_revision(budget)
    return item


@dataclass(frozen=True)
class BillCoverage:
    occurrence: PaymentOccurrence
    covered: Decimal
    shortfall: Decimal


def _shares(available: Decimal, needs: list[tuple[int, Decimal]]) -> dict[int, Decimal]:
    """Integer kopecks, largest fractional remainder, stable occurrence ID on ties."""
    amounts = {pk: int(amount * 100) for pk, amount in needs}
    total = sum(amounts.values())
    pool = min(max(0, int(available * 100)), total)
    if pool == total:
        return dict(needs)
    shares = {pk: divmod(pool * value, total) for pk, value in amounts.items()}
    extra = pool - sum(q for q, _ in shares.values())
    order = sorted(shares, key=lambda pk: (-shares[pk][1], pk))
    return {pk: Decimal(shares[pk][0] + int(index < extra)) / 100 for index, pk in enumerate(order)}


def coverage(
    budget: Budget, through: date, balances: dict[int, Decimal], *, materialize: bool = True
) -> list[BillCoverage]:
    return projected_coverage(occurrences(budget, through, materialize=materialize), balances, {})


def projected_coverage(
    items: list[PaymentOccurrence],
    balances: dict[int, Decimal],
    links: dict[int, int | None],
) -> list[BillCoverage]:
    """Compare the same date-ordered obligations before and after a proposed relink."""
    pools = dict(balances)
    rows = (row for row in items if row.outstanding)
    results = []
    for _, day in groupby(rows, lambda row: row.due_date):
        groups = defaultdict(list)
        for row in day:
            groups[links.get(row.schedule_id, row.envelope_id)].append(row)
        for pk, group in groups.items():
            shares = _shares(pools.get(pk, ZERO), [(row.pk, row.outstanding) for row in group])
            for row in group:
                value = shares[row.pk]
                pools[pk] = pools.get(pk, ZERO) - value
                results.append(BillCoverage(row, value, row.outstanding - value))
    return results


def autofill(
    items: list[BillCoverage], available: Decimal, manual: dict[int, Decimal] | None = None
) -> dict[int, Decimal]:
    fixed = dict(manual or {})
    free = available - sum(fixed.values(), ZERO)
    eligible = sorted(
        (
            item
            for item in items
            if item.occurrence.envelope_id is not None
            and item.occurrence.envelope_id not in fixed
            and item.shortfall > 0
        ),
        key=lambda item: item.occurrence.due_date,
    )
    result = defaultdict(lambda: ZERO, fixed)
    for _, day in groupby(eligible, lambda item: item.occurrence.due_date):
        rows = list(day)
        shares = _shares(free, [(item.occurrence.pk, item.shortfall) for item in rows])
        for item in rows:
            value = shares[item.occurrence.pk]
            result[item.occurrence.envelope_id] += value
            free -= value
    return dict(result)
