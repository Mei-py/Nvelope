"""D101–D102. Editable purchase funding proposals, independent of cash movements."""

from decimal import Decimal
from itertools import groupby

from django.core.exceptions import ValidationError
from django.http import Http404
from django.views.decorators.debug import sensitive_variables

from budgets.models import Budget
from shared.money import parse_money

from .models import EnvelopeType

ZERO = Decimal("0.00")
FREE = 0  # Form key only. Free money has no envelope or journal entry.
PRIORITY = (
    EnvelopeType.DISCRETIONARY,
    EnvelopeType.EVERYDAY,
    EnvelopeType.SAVINGS,
    EnvelopeType.RESERVE,
    EnvelopeType.REQUIRED,
)


def _proportional(amount: Decimal, available: dict[int, Decimal]) -> dict[int, Decimal]:
    """Split integer kopecks, awarding equal remainders in stable envelope ID order."""
    weights = {pk: int(value * 100) for pk, value in available.items()}
    total = sum(weights.values())
    target = int(amount * 100)
    parts = {pk: divmod(target * weight, total) for pk, weight in weights.items()}
    extra = target - sum(whole for whole, _ in parts.values())
    winners = set(sorted(parts, key=lambda pk: (-parts[pk][1], pk))[:extra])
    return {pk: Decimal(whole + (pk in winners)).scaleb(-2) for pk, (whole, _) in parts.items()}


@sensitive_variables()
def project_sources(
    budget: Budget,
    *,
    amounts: dict[int, Decimal],
    target_id: int | None,
    needed: Decimal,
    free: Decimal,
    contributions: dict[int, Decimal] | None,
    confirm_required: bool,
) -> dict:
    """Use only the supplied choices for the projection. Suggestions are never posted."""
    selected = {} if contributions is None else contributions
    if not isinstance(selected, dict) or type(confirm_required) is not bool:
        raise ValidationError("Проверьте выбранные источники.")
    if any(type(pk) is not int or not 0 <= pk < 2**63 for pk in selected):
        raise Http404
    selected = {pk: parse_money(value) for pk, value in selected.items()}
    if any(value <= ZERO for value in selected.values()):
        raise ValidationError("Укажите положительную сумму покрытия.")
    total = sum(selected.values(), ZERO)
    if total > needed:
        raise ValidationError("Сумма покрытия больше нехватки.")

    candidates = {pk for pk, value in amounts.items() if pk != target_id and value > ZERO}
    sources = budget.envelopes.filter(pk__in=candidates, archived_at=None).only(
        "id", "name", "envelope_type", "icon_id", "color_id"
    )
    envelopes = sorted(sources, key=lambda env: (PRIORITY.index(env.envelope_type), env.pk))
    if not selected.keys() <= {FREE, *(env.pk for env in envelopes)}:
        raise Http404
    suggestions = {FREE: min(free, needed)}
    remaining = needed - suggestions[FREE]
    for _, group in groupby(envelopes, key=lambda env: env.envelope_type):
        if not remaining:
            break
        available = {env.pk: amounts[env.pk] for env in group}
        portion = min(remaining, sum(available.values(), ZERO))
        suggestions.update(_proportional(portion, available))
        remaining -= portion

    items = []
    ready = True
    for env in [None, *envelopes]:
        pk = env.pk if env else FREE
        before = amounts[pk] if env else free
        value = selected.get(pk, ZERO)
        if value > before:
            raise ValidationError("Сумма превышает доступный остаток источника.")
        if not before:
            continue
        kind = env.envelope_type if env else None
        if value and kind == EnvelopeType.REQUIRED and not confirm_required:
            ready = False
        items.append(
            dict(
                id=str(pk),
                name=env.name if env else "Свободные средства",
                icon_id=env.icon_id if env else None,
                color_id=env.color_id if env else None,
                maximum=format(min(needed, before), ".2f"),
                amount=format(value, ".2f"),
                suggested=format(suggestions.get(pk, ZERO), ".2f"),
                required=kind == EnvelopeType.REQUIRED,
                reserve=kind == EnvelopeType.RESERVE,
                savings=kind == EnvelopeType.SAVINGS,
                before=format(before, ".2f"),
                after=format(before - value, ".2f"),
            )
        )
    return dict(
        mode="cover",
        limit=format(needed, ".2f"),
        total=format(total, ".2f"),
        remaining=format(needed - total, ".2f"),
        items=items,
        ready=ready,
    )
