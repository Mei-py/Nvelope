from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import F, Q, QuerySet
from django.db.models.functions import Abs
from django.http import Http404

from accounts.models import AccountMovement, MovementType
from accounts.validators import parse_money
from budgets.models import Budget

from .services import validate_reference_ids


def _bound(value: Decimal | str | int | None) -> Decimal | None:
    if value is None:
        return None
    amount = parse_money(value)
    if amount < 0:
        raise ValidationError("Граница суммы не может быть отрицательной.")
    return amount


def filter_events(
    events: QuerySet[AccountMovement],
    budget: Budget,
    *,
    kind: str | None,
    search: str,
    category_id: int | None,
    purpose: str | None = None,
    source_id: int | None,
    min_amount: Decimal | str | int | None,
    max_amount: Decimal | str | int | None,
) -> QuerySet[AccountMovement]:
    """Narrow the owner's validated events before calculating totals or paging."""
    if not isinstance(search, str) or "\x00" in search:
        raise ValidationError("Укажите строку поиска.")
    search = search.strip()
    lower, upper = _bound(min_amount), _bound(max_amount)
    if lower is not None and upper is not None and lower > upper:
        raise ValidationError("Минимальная сумма не может превышать максимальную.")
    if lower is not None or upper is not None:
        events = events.alias(magnitude=Abs("amount"))
        if lower is not None:
            events = events.filter(magnitude__gte=lower)
        if upper is not None:
            events = events.filter(magnitude__lte=upper)

    # Ignore a stale selection when the type changes and hides that choice.
    if kind not in (None, "expense"):
        category_id = None
        purpose = None
    if kind not in (None, "income"):
        source_id = None
    if purpose:
        group, _, raw = purpose.partition(":")
        if (
            group not in ("envelope", "child")
            or not raw.isascii()
            or not raw.isdecimal()
            or len(raw) > 19
        ):
            raise Http404
        pk = int(raw)
        validate_reference_ids(pk)
        field = "envelope" if group == "envelope" else "subcategory"
        if not budget.envelopes.filter(
            **({"pk": pk} if group == "envelope" else {"subcategories__pk": pk})
        ).exists():
            raise Http404
        events = events.alias(
            current_purpose=F(f"expense_lines__{field}_id"),
            old_purpose=F(f"expense_lines__category__legacy_map__{field}_id"),
        ).filter(Q(current_purpose=pk) | Q(old_purpose=pk), movement_type=MovementType.EXPENSE)
    if category_id is not None and source_id is not None:
        raise ValidationError("Выберите категорию расхода или источник дохода.")

    # Reuse the expense line already checked by the event query. A new filter
    # traversing the reverse relation directly would introduce a second join.
    if category_id is not None:
        validate_reference_ids(category_id)
        categories = budget.expense_categories.filter(Q(parent=None) | Q(parent__budget=budget))
        if not categories.filter(pk=category_id).exists():
            raise Http404
        events = events.alias(
            line_category=F("expense_lines__category_id"),
            line_parent=F("expense_lines__category__parent_id"),
        ).filter(
            Q(line_category=category_id) | Q(line_parent=category_id),
            movement_type=MovementType.EXPENSE,
        )
    elif source_id is not None:
        validate_reference_ids(source_id)
        if not budget.income_sources.filter(pk=source_id).exists():
            raise Http404
        events = events.filter(movement_type=MovementType.INCOME, income_source_id=source_id)

    if search:
        events = events.alias(
            mapped_budget=F("expense_lines__category__legacy_map__envelope__budget_id"),
            mapped_env=F("expense_lines__category__legacy_map__envelope__name"),
            mapped_sub=F("expense_lines__category__legacy_map__subcategory__name"),
            env_name=F("expense_lines__envelope__name"),
            sub_name=F("expense_lines__subcategory__name"),
            line_name=F("expense_lines__category__name"),
            parent_name=F("expense_lines__category__parent__name"),
        ).filter(
            Q(comment__icontains=search)
            | Q(movement_type=MovementType.INCOME, income_source__name__icontains=search)
            | (
                Q(movement_type=MovementType.EXPENSE)
                & (
                    Q(line_name__icontains=search)
                    | Q(parent_name__icontains=search)
                    | Q(env_name__icontains=search)
                    | Q(sub_name__icontains=search)
                    | (
                        Q(mapped_budget=budget.pk)
                        & (Q(mapped_env__icontains=search) | Q(mapped_sub__icontains=search))
                    )
                )
            )
        )
    return events
