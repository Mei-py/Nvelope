"""D405. Independent envelope entries associated with one corrected receipt."""

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from accounts.models import Account, AccountMovement
from budgets.models import Budget
from envelopes.funding import ZERO, Position, assigned, balances, position
from envelopes.models import EnvelopeEntry, EnvelopeType, FundingEvent
from shared.money import MAX_MONEY, parse_money

_RELEASE_ORDER = (
    EnvelopeType.DISCRETIONARY,
    EnvelopeType.EVERYDAY,
    EnvelopeType.SAVINGS,
    EnvelopeType.RESERVE,
    EnvelopeType.REQUIRED,
)


@sensitive_variables()
def parse_choices(raw: str, *, allow_free: bool = False) -> dict[int, Decimal]:
    if not raw:
        return {}
    invalid = "Проверьте выбранные конверты и суммы."
    try:
        # Reject duplicate keys instead of silently retaining just the last amount.
        pairs = json.loads(raw, object_pairs_hook=tuple)
    except (ValueError, RecursionError):
        raise ValidationError(invalid) from None
    if not isinstance(pairs, tuple):
        raise ValidationError(invalid)
    result = {}
    for key, value in pairs:
        if not (
            allow_free and key == "0" or re.fullmatch(r"[1-9][0-9]{0,18}", key)
        ) or not isinstance(value, str):
            raise ValidationError(invalid)
        amount = parse_money(value)
        if int(key) in result or amount <= ZERO:
            raise ValidationError(invalid)
        # A browser can reformat "4000" as "4000,00" between preview and confirmation.
        result[int(key)] = amount.quantize(Decimal("0.01"))
    return result


@sensitive_variables()
def _outstanding(budget: Budget, movement: AccountMovement) -> dict[tuple[int, int], Decimal]:
    """Track remaining amounts per release and envelope, oldest release first."""
    events = budget.funding_events.filter(
        kind=FundingEvent.Kind.RECEIPT_RELEASE, receipt_uuid=movement.transaction_uuid
    )
    released = EnvelopeEntry.objects.filter(event__in=events).order_by(
        "event__budget_revision", "event_id", "envelope_id"
    )
    remaining = {}
    error = "Проверьте историю распределения дохода."
    for event_id, pk, amount, owner in released.values_list(
        "event_id", "envelope_id", "amount", "envelope__budget_id"
    ):
        if owner != budget.pk or amount >= ZERO:
            raise ValidationError(error)
        remaining[event_id, pk] = -amount
    refills = EnvelopeEntry.objects.filter(event__release_event__in=events)
    for event_id, pk, amount, owner in refills.values_list(
        "event__release_event_id", "envelope_id", "amount", "event__budget_id"
    ):
        if owner != budget.pk or amount <= ZERO or remaining.get((event_id, pk), ZERO) < amount:
            raise ValidationError(error)
        remaining[event_id, pk] -= amount
    return remaining


@dataclass(frozen=True)
class ReceiptPlan:
    review: dict | None
    # A release has no parent. Each refill has exactly one original release.
    entries: dict[int | None, dict[int, Decimal]]

    @sensitive_variables()
    def post(self, budget: Budget, movement: AccountMovement) -> list[FundingEvent]:
        if self.review and not self.review["ready"]:
            raise ValidationError("Выберите, откуда освободить недостающую сумму.")
        now = timezone.now().astimezone(ZoneInfo(budget.timezone))
        events = []
        for parent, changes in self.entries.items():
            event = FundingEvent.objects.create(
                budget=budget,
                budget_revision=budget.revision + 1,
                effective_date=now.date(),
                effective_time=now.time(),
                kind=FundingEvent.Kind.RECEIPT_REFILL
                if parent
                else FundingEvent.Kind.RECEIPT_RELEASE,
                receipt_uuid=None if parent else movement.transaction_uuid,
                release_event_id=parent,
            )
            EnvelopeEntry.objects.bulk_create(
                [
                    EnvelopeEntry(event=event, envelope_id=pk, amount=amount)
                    for pk, amount in changes.items()
                ]
            )
            events.append(event)
        return events


@sensitive_variables()
def project_receipt(
    budget: Budget,
    movement: AccountMovement,
    delta: Decimal,
    accounts: dict[int, Account],
    selected: dict[int, Decimal],
    rows: list[dict],
    *,
    deleting: bool,
) -> ReceiptPlan:
    amounts = balances(budget)
    before = position(budget, amounts)
    cash = before.cash + delta
    available = Position(cash, before.assigned).free
    mode = "release" if delta < ZERO else "refill"
    limit = ZERO
    remaining = {}
    candidates = defaultdict(lambda: ZERO)
    if delta < ZERO and not deleting:
        limit = min(before.assigned, max(ZERO, -delta - before.free))
        if limit:
            candidates.update({pk: amount for pk, amount in amounts.items() if amount > ZERO})
    elif delta > ZERO and available:
        negative = any(a.current_balance < ZERO for a in accounts.values())
        if (
            not negative
            and not budget.accounts.exclude(pk__in=accounts).filter(current_balance__lt=0).exists()
        ):
            limit = min(available, delta)
            remaining = _outstanding(budget, movement)
            for (_, pk), amount in remaining.items():
                candidates[pk] += amount

    choices = []
    changes = {}
    envelopes = budget.envelopes.filter(pk__in=candidates, archived_at=None).order_by("name", "pk")
    if mode == "release":
        envelopes = sorted(envelopes, key=lambda e: _RELEASE_ORDER.index(e.envelope_type))
    for envelope in envelopes:
        pk = envelope.pk
        current = amounts.get(pk, ZERO)
        maximum = min(limit, candidates[pk])
        if mode == "refill":
            maximum = min(maximum, MAX_MONEY - current)
        if maximum <= ZERO:
            continue
        amount = selected.get(pk, ZERO)
        if amount > maximum:
            raise ValidationError("Сумма превышает доступный остаток конверта.")
        change = -amount if mode == "release" else amount
        projected = parse_money(current + change)
        choices.append(
            dict(
                id=str(pk),
                name=envelope.name,
                maximum=format(maximum, ".2f"),
                amount=format(amount, ".2f"),
                required=envelope.envelope_type == EnvelopeType.REQUIRED,
                reserve=envelope.envelope_type == EnvelopeType.RESERVE,
                after=format(projected, ".2f"),
            )
        )
        if amount:
            changes[pk] = change
            amounts[pk] = projected
            rows.append(
                dict(name=f"Конверт «{envelope.name}»", before=str(current), after=str(amounts[pk]))
            )

    if changes.keys() != selected.keys():
        raise ValidationError("Выбранный конверт недоступен.")
    if mode == "refill":
        limit = min(limit, sum((Decimal(item["maximum"]) for item in choices), ZERO))
    total = sum(selected.values(), ZERO)
    if total > limit:
        raise ValidationError("Выбрано больше, чем требуется для исправления дохода.")
    review = None
    if limit:
        review = dict(
            mode=mode,
            limit=format(limit, ".2f"),
            items=choices,
            ready=mode == "refill" or total == limit,
        )

    entries = {}
    if changes and mode == "release":
        entries[None] = changes
    elif changes:
        for (parent, pk), outstanding in remaining.items():
            applied = min(outstanding, changes.get(pk, ZERO))
            if applied:
                entries.setdefault(parent, {})[pk] = applied
                changes[pk] -= applied

    after = Position(cash, assigned(amounts))
    rows.extend(
        [
            dict(name="Средства в бюджете", before=str(before.cash), after=str(after.cash)),
            dict(name="Не распределено", before=str(before.free), after=str(after.free)),
        ]
    )
    if before.gap or after.gap:
        rows.append(dict(name="Не хватает в бюджете", before=str(before.gap), after=str(after.gap)))
    return ReceiptPlan(review, entries)
