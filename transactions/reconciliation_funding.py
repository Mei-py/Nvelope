"""Project and replace the envelope side of one reconciliation adjustment."""

from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.http import Http404
from django.views.decorators.debug import sensitive_variables

from accounts.models import AccountMovement, MovementType
from budgets.models import Budget
from envelopes.funding import ZERO, Position, assigned, balances, position
from envelopes.models import EnvelopeEntry, EnvelopeType, FundingEvent
from shared.money import parse_money

from .services import positive_amount, validate_reference_ids


@sensitive_variables()
def normalize_releases(releases: dict | None) -> dict[int, Decimal]:
    if releases is None:
        return {}
    if not isinstance(releases, dict):
        raise ValidationError("Проверьте выбранные конверты.")
    validate_reference_ids(*releases)
    return {pk: positive_amount(amount, "releases") for pk, amount in releases.items()}


@sensitive_variables()
def _previous(budget: Budget, movement: AccountMovement) -> dict[int, Decimal]:
    if movement.account.budget_id != budget.pk or movement.movement_type != MovementType.ADJUSTMENT:
        raise Http404
    result = {}
    for event in movement.funding_events.all():
        if event.budget_id != budget.pk or event.kind != FundingEvent.Kind.ADJUSTMENT:
            raise Http404
        for pk, owner, amount in event.entries.values_list(
            "envelope_id", "envelope__budget_id", "amount"
        ):
            if owner != budget.pk or amount >= ZERO:
                raise Http404
            result[pk] = -amount
        if not result or sum(result.values(), ZERO) > -movement.amount:
            raise ValidationError("Проверьте историю сверки.")
    return result


@dataclass(frozen=True)
class ReconciliationPlan:
    budget_id: int
    previous_id: int | None
    rows: list[dict]
    review: dict | None
    releases: dict[int, Decimal]
    free_used: Decimal
    free_after: Decimal

    def clear(self) -> None:
        if self.previous_id:
            FundingEvent.objects.filter(
                budget_id=self.budget_id,
                movement_id=self.previous_id,
                kind=FundingEvent.Kind.ADJUSTMENT,
            ).delete()

    @sensitive_variables()
    def post(self, budget: Budget, movement: AccountMovement) -> None:
        if self.review and not self.review["ready"]:
            raise ValidationError("Выберите конверты для покрытия всей разницы.")
        if not self.releases:
            return
        if budget.pk != self.budget_id or movement.account.budget_id != budget.pk:
            raise Http404
        event = FundingEvent.objects.create(
            budget=budget,
            budget_revision=budget.revision + 1,
            movement=movement,
            kind=FundingEvent.Kind.ADJUSTMENT,
            effective_date=movement.effective_date,
            effective_time=movement.effective_time,
        )
        EnvelopeEntry.objects.bulk_create(
            [
                EnvelopeEntry(event=event, envelope_id=pk, amount=-value)
                for pk, value in self.releases.items()
            ]
        )


@sensitive_variables()
def project_reconciliation(
    budget: Budget,
    *,
    delta: Decimal,
    selected: dict[int, Decimal],
    old_movement: AccountMovement | None = None,
) -> ReconciliationPlan:
    """Reverse a previous adjustment before funding the replacement signed amount."""
    amounts = balances(budget)
    before = position(budget, amounts)
    old = _previous(budget, old_movement) if old_movement else {}
    original = old_movement.amount if old_movement else ZERO
    restored = amounts.copy()
    for pk, amount in old.items():
        restored[pk] = restored.get(pk, ZERO) + amount
    # A release must have a negative parent and cannot exceed its absolute amount.
    if original > ZERO and original - max(delta, ZERO) > before.free:
        raise ValidationError("Сначала освободите деньги из конвертов для изменения сверки.")
    base = Position(before.cash - original, assigned(restored))
    decrease = max(ZERO, -delta)
    used = min(base.free, decrease)
    limit = decrease - used
    total = sum(selected.values(), ZERO)
    if total > limit:
        raise ValidationError("Выбрано больше, чем требуется для сверки.")
    rows = []
    choices = []
    candidates = {pk for pk, value in restored.items() if limit and value > ZERO}
    envelopes = budget.envelopes.filter(pk__in=candidates | old.keys(), archived_at=None).order_by(
        "name", "pk"
    )
    seen = set()
    for envelope in envelopes:
        pk = envelope.pk
        seen.add(pk)
        current = amounts.get(pk, ZERO)
        available = restored[pk]
        value = selected.get(pk, ZERO)
        if value and (value <= ZERO or value > available):
            raise ValidationError("Сумма превышает доступный остаток конверта.")
        projected = parse_money(available - value)
        restored[pk] = projected
        if pk in candidates:
            choices.append(
                dict(
                    id=str(pk),
                    name=envelope.name,
                    maximum=format(min(limit, available), ".2f"),
                    amount=format(value, ".2f"),
                    required=envelope.envelope_type == EnvelopeType.REQUIRED,
                    reserve=envelope.envelope_type == EnvelopeType.RESERVE,
                    before=format(available, ".2f"),
                    after=format(projected, ".2f"),
                )
            )
        if current != projected:
            rows.append(
                dict(name=f"Конверт «{envelope.name}»", before=str(current), after=str(projected))
            )
    if not selected.keys() <= seen or not old.keys() <= seen:
        raise ValidationError("Выбранный конверт недоступен.")
    review = None
    if limit:
        review = dict(
            mode="release",
            limit=format(limit, ".2f"),
            items=choices,
            remaining=format(limit - total, ".2f"),
            ready=total == limit,
        )
    after = Position(base.cash + delta, assigned(restored))
    rows.extend(
        [
            dict(name="Средства в бюджете", before=str(before.cash), after=str(after.cash)),
            dict(name="Не распределено", before=str(before.free), after=str(after.free)),
        ]
    )
    if before.gap or after.gap:
        rows.append(dict(name="Не хватает в бюджете", before=str(before.gap), after=str(after.gap)))
    return ReconciliationPlan(
        budget.pk,
        old_movement.pk if old_movement else None,
        rows,
        review,
        selected,
        used,
        after.free,
    )
