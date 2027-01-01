from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from django.db.models import Count, Q
from django.urls import reverse

from accounts.models import Account
from budgets.models import Budget
from shared.palette import COLORS_BY_ID
from shared.templatetags.catalogue_style import icon_path

from . import lifecycle
from .models import Envelope, EnvelopeType
from .services import TypeChangePreview
from .subcategories import editor_children

_GROUPS = (
    (EnvelopeType.REQUIRED, "Обязательные", "home-bill"),
    (EnvelopeType.EVERYDAY, "Повседневные", "food-basket"),
    (EnvelopeType.DISCRETIONARY, "Свободные", "hobbies-cinema"),
    (EnvelopeType.SAVINGS, "Накопительные", "finance-savings"),
    (EnvelopeType.RESERVE, "Резервные", "finance-insurance"),
)
_SET_ASIDE = (EnvelopeType.SAVINGS, EnvelopeType.RESERVE)
_ZERO = Decimal("0.00")


def _progress(balance: Decimal, target: Decimal | None) -> int | None:
    if target is None:
        return None
    return round(balance * 100 / target)


@dataclass(frozen=True)
class EnvelopeCard:
    id: int
    name: str
    icon: str
    color: dict
    is_favorite: bool
    balance: Decimal
    spent: Decimal | None
    target: Decimal | None
    type_label: str = ""
    type_code: str = ""
    archived_at: datetime | None = None
    subcategory_count: int = 0
    favorite_slot: int | None = None

    @property
    def kopecks(self) -> int:
        return int(self.balance * 100)

    @property
    def progress(self) -> int | None:
        return _progress(self.balance, self.target)


@dataclass
class EnvelopeGroup:
    code: EnvelopeType
    name: str
    icon: str
    cards: list[EnvelopeCard] = field(default_factory=list)

    @property
    def total(self) -> Decimal:
        return sum((card.balance for card in self.cards), _ZERO)


@dataclass(frozen=True)
class EnvelopeOverview:
    groups: tuple[EnvelopeGroup, ...]
    count: int
    archive_count: int
    total: Decimal
    aside: Decimal
    free: Decimal | None
    cash: Decimal = _ZERO
    gap: Decimal = _ZERO
    overdraft: Account | None = None


def _card(
    envelope: Envelope, *, balance: Decimal, spent: Decimal = _ZERO, count: int = 0
) -> EnvelopeCard:
    return EnvelopeCard(
        id=envelope.pk,
        name=envelope.name,
        icon=icon_path(envelope.icon_id),
        color=COLORS_BY_ID.get(envelope.color_id, COLORS_BY_ID["01"]),
        is_favorite=envelope.is_favorite,
        favorite_slot=envelope.favorite_slot,
        balance=balance,
        subcategory_count=count,
        spent=spent if envelope.target_amount is None else None,
        target=envelope.target_amount,
        type_label=envelope.get_envelope_type_display(),
        type_code=envelope.envelope_type,
        archived_at=envelope.archived_at,
    )


def preview_card() -> EnvelopeCard:
    return EnvelopeCard(
        id=0,
        name="Название конверта",
        icon="M6.5 7.5a5.5 5.5 0 1 1 8 4.9C12 13.7 12 14.5 12 16M12 20v.2",
        color=COLORS_BY_ID["39"],
        is_favorite=False,
        balance=_ZERO,
        spent=_ZERO,
        target=None,
    )


def envelope_details(envelope: Envelope) -> dict:
    from .funding import spent

    first = envelope.budget.local_date().replace(day=1)
    card = _card(
        envelope,
        balance=lifecycle.current_balance(envelope),
        spent=spent(envelope.budget, first).get(envelope.pk, _ZERO),
    )
    archived = card.archived_at is not None
    delete_hint = lifecycle.deletion_reason(envelope)
    can_delete = not delete_hint
    archived_categories = []
    if not archived and not can_delete:
        archived_categories = list(
            envelope.default_categories.filter(
                budget_id=envelope.budget_id, archived_at__isnull=False
            )
            .order_by("name", "pk")
            .values_list("name", flat=True)
        )
    return {
        "id": str(card.id),
        "history_url": reverse(
            "envelope_archived_history" if archived else "envelope_history", args=[card.id]
        ),
        "lifecycle_url": reverse("envelope_lifecycle", args=[card.id]),
        "archived": archived,
        "can_delete": can_delete,
        "archived_categories": archived_categories,
        "delete_hint": delete_hint,
        "subcategories": editor_children(envelope),
        "expense_url": None
        if archived
        else f"{reverse('transactions')}?expense_envelope={envelope.pk}",
        "type_label": card.type_label,
        "name": card.name,
        "envelope_type": envelope.envelope_type,
        "icon_id": envelope.icon_id,
        "color_id": envelope.color_id,
        "description": envelope.description,
        "target_amount": f"{card.target:.2f}" if card.target is not None else None,
        "deadline": envelope.deadline,
        "is_favorite": card.is_favorite,
        "home_slot": card.favorite_slot,
        "balance": card.balance,
        "spent": card.spent,
        "progress": card.progress,
    }


def type_change_details(preview: TypeChangePreview) -> dict:
    target = preview.target_amount
    return {
        "previous_type": preview.previous_type,
        "proposed_type": preview.proposed_type,
        "target_amount": f"{target:.2f}" if target is not None else None,
        "token": preview.token,
        "balance": preview.balance,
        "progress": _progress(preview.balance, target),
    }


def _cards(budget: Budget, first: date, *, archived: bool) -> list[EnvelopeCard]:
    from .funding import balances, spent

    rows = list(
        budget.envelopes.filter(archived_at__isnull=not archived)
        .annotate(
            active_children=Count(
                "subcategories", filter=Q(subcategories__archived_at__isnull=True)
            )
        )
        .order_by("-archived_at", "-pk" if archived else "pk")
    )
    if not rows:
        return []
    amounts = balances(budget)
    spending = spent(budget, first)
    return [
        _card(
            row,
            balance=amounts.get(row.pk, _ZERO),
            spent=spending.get(row.pk, _ZERO),
            count=row.active_children,
        )
        for row in rows
    ]


def archived_envelopes(budget: Budget, first: date | None = None) -> list[EnvelopeCard]:
    return _cards(budget, first or budget.local_date().replace(day=1), archived=True)


def active_envelope_groups(budget: Budget, first: date | None = None) -> tuple[EnvelopeGroup, ...]:
    groups = {
        code: EnvelopeGroup(code=code, name=name, icon=icon_path(icon))
        for code, name, icon in _GROUPS
    }
    for card in _cards(budget, first or budget.local_date().replace(day=1), archived=False):
        groups[card.type_code].cards.append(card)
    return tuple(groups.values())


def envelope_overview(budget: Budget, first: date | None = None) -> EnvelopeOverview:
    from .funding import position

    groups = active_envelope_groups(budget, first)
    state = position(budget, {c.id: c.balance for g in groups for c in g.cards})
    return EnvelopeOverview(
        groups=groups,
        count=sum(len(group.cards) for group in groups),
        archive_count=budget.envelopes.filter(archived_at__isnull=False).count(),
        total=state.assigned,
        aside=sum(
            (
                max(_ZERO, c.balance)
                for group in groups
                if group.code in _SET_ASIDE
                for c in group.cards
            ),
            _ZERO,
        ),
        free=state.free,
        cash=state.cash,
        gap=state.gap,
        overdraft=state.overdraft,
    )
