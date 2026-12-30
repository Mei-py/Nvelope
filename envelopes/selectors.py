from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from django.urls import reverse

from budgets.models import Budget
from categories.envelope_links import list_links
from categories.models import ExpenseCategory
from shared.palette import COLORS_BY_ID
from shared.templatetags.catalogue_style import icon_path

from . import lifecycle
from .models import Envelope, EnvelopeType
from .services import TypeChangePreview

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
    archived_at: datetime | None = None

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


def _card(envelope: Envelope) -> EnvelopeCard:
    return EnvelopeCard(
        id=envelope.pk,
        name=envelope.name,
        icon=icon_path(envelope.icon_id),
        color=COLORS_BY_ID.get(envelope.color_id, COLORS_BY_ID["01"]),
        is_favorite=envelope.is_favorite,
        balance=lifecycle.current_balance(envelope),
        spent=_ZERO if envelope.target_amount is None else None,
        target=envelope.target_amount,
        type_label=envelope.get_envelope_type_display(),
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
    card = _card(envelope)
    archived = card.archived_at is not None
    can_delete = lifecycle.can_delete(envelope)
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
        "type_label": card.type_label,
        "name": card.name,
        "envelope_type": envelope.envelope_type,
        "icon_id": envelope.icon_id,
        "color_id": envelope.color_id,
        "description": envelope.description,
        "target_amount": f"{card.target:.2f}" if card.target is not None else None,
        "deadline": envelope.deadline,
        "is_favorite": card.is_favorite,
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
        "balance": _ZERO,
        "progress": _progress(_ZERO, target),
    }


def archived_envelopes(budget: Budget) -> list[EnvelopeCard]:
    rows = budget.envelopes.filter(archived_at__isnull=False).order_by("-archived_at", "-pk")
    return [_card(row) for row in rows]


def active_envelope_groups(budget: Budget) -> tuple[EnvelopeGroup, ...]:
    groups = {
        code: EnvelopeGroup(code=code, name=name, icon=icon_path(icon))
        for code, name, icon in _GROUPS
    }
    for envelope in budget.envelopes.filter(archived_at__isnull=True).order_by("pk"):
        groups[envelope.envelope_type].cards.append(_card(envelope))
    return tuple(groups.values())


@dataclass
class CategoryChoice:
    category: ExpenseCategory
    envelope: EnvelopeCard | None
    children: list["CategoryChoice"] = field(default_factory=list)


def category_choices(
    budget: Budget, overview: EnvelopeOverview | None = None
) -> list[CategoryChoice]:
    if overview is None:
        # Read-only archive history needs filter labels, not account totals or current links.
        rows = (
            budget.expense_categories.filter(archived_at__isnull=True)
            .only("name", "parent_id")
            .order_by("pk")
        )
        choices = {row.pk: CategoryChoice(row, None) for row in rows}
    else:
        cards = {card.id: card for group in overview.groups for card in group.cards}
        choices = {
            row.pk: CategoryChoice(row, cards.get(row.effective_envelope_id))
            for row in list_links(budget)
        }
    roots = []
    for choice in choices.values():
        parent_id = choice.category.parent_id
        if parent_id is None:
            roots.append(choice)
        elif parent_id in choices:
            choices[parent_id].children.append(choice)
    return roots


def envelope_overview(budget: Budget) -> EnvelopeOverview:
    groups = active_envelope_groups(budget)
    return EnvelopeOverview(
        groups=groups,
        count=sum(len(group.cards) for group in groups),
        archive_count=budget.envelopes.filter(archived_at__isnull=False).count(),
        total=sum((group.total for group in groups), _ZERO),
        aside=sum((group.total for group in groups if group.code in _SET_ASIDE), _ZERO),
        # Account balances cannot stand in for the eligible funds calculation in block 3.
        free=None if budget.accounts.filter(archived_at__isnull=True).exists() else _ZERO,
    )
