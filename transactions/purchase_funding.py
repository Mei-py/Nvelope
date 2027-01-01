"""Reconstruct ordered linked contributions and preview D418 returns."""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.views.decorators.debug import sensitive_variables

from budgets.models import Budget
from envelopes.coverage import FREE
from envelopes.funding import ZERO
from envelopes.models import EnvelopeType

from .models import ExpenseLine


@sensitive_variables()
def linked_sources(budget: Budget, line: ExpenseLine) -> dict[int, Decimal]:
    invalid = ValidationError("Проверьте журнал конверта.")
    contributions = {}
    found = False
    for event in line.funding_events.all():
        if line.outside_budget or event.budget_id != budget.pk:
            raise invalid
        entries = list(
            event.entries.order_by("pk").values_list("envelope_id", "amount", "envelope__budget_id")
        )
        if event.kind == "expense":
            if entries != [(line.envelope_id, -line.amount, budget.pk)]:
                raise invalid
            found = True
            continue
        if event.kind != "allocation":
            raise invalid
        legs = {pk: amount for pk, amount, owner in entries if owner == budget.pk}
        if len(legs) != len(entries):
            raise invalid
        credit = legs.pop(line.envelope_id, ZERO)
        free = credit + sum(legs.values(), ZERO)
        if not ZERO < credit <= line.amount or free < ZERO or any(v >= ZERO for v in legs.values()):
            raise invalid
        for pk, amount, _ in entries:
            if pk != line.envelope_id:
                contributions[pk] = -amount
            elif free:
                contributions[FREE] = free
    if not found and not line.outside_budget:
        raise invalid
    return contributions


@sensitive_variables()
def return_sources(
    budget: Budget,
    original: dict[int, Decimal],
    limit: Decimal,
    selected: dict[int, Decimal] | None,
    amounts: dict[int, Decimal],
    free: Decimal,
) -> tuple[dict[int, Decimal], dict]:
    donors = budget.envelopes.in_bulk([pk for pk in original if pk])
    archived = {pk for pk, env in donors.items() if env.archived_at}
    proposed = {}
    remainder = limit
    for pk in reversed(original):
        if pk in archived:
            continue
        proposed[pk] = min(original[pk], remainder)
        remainder -= proposed[pk]
    if remainder or archived.intersection(selected or {}):
        raise ValidationError("Сначала восстановите конверт из архива.")
    returns = proposed if selected is None else selected
    total = sum(returns.values(), ZERO)
    if total > limit or any(v < ZERO or v > original.get(pk, ZERO) for pk, v in returns.items()):
        raise ValidationError("Проверьте суммы возврата по источникам.")
    remaining = {}
    items = []
    for pk, contribution in original.items():
        value = returns.get(pk, ZERO)
        if contribution > value:
            remaining[pk] = contribution - value
        if pk in archived:
            continue
        env = donors[pk] if pk else None
        before = amounts.get(pk, ZERO) if pk else free
        kind = env.envelope_type if env else None
        items.append(
            dict(
                id=str(pk),
                name=env.name if env else "Свободные средства",
                icon_id=env.icon_id if env else None,
                color_id=env.color_id if env else None,
                before=str(before),
                after=str(before + value),
                amount=str(value),
                maximum=str(min(limit, contribution)),
                suggested=str(proposed[pk]),
                required=kind == EnvelopeType.REQUIRED,
                reserve=kind == EnvelopeType.RESERVE,
                savings=kind == EnvelopeType.SAVINGS,
            )
        )
    return remaining, dict(
        mode="return",
        items=items,
        limit=str(limit),
        total=str(total),
        remaining=str(limit - total),
        ready=total == limit,
    )
