from dataclasses import dataclass, field
from decimal import Decimal

from budgets.models import Budget
from shared.palette import COLORS_BY_ID
from shared.templatetags.catalogue_style import icon_path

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
    # Block 1 has no allocations or envelope-funded purchases. Targets are never balances.
    return EnvelopeCard(
        id=envelope.pk,
        name=envelope.name,
        icon=icon_path(envelope.icon_id),
        color=COLORS_BY_ID.get(envelope.color_id, COLORS_BY_ID["01"]),
        is_favorite=envelope.is_favorite,
        balance=_ZERO,
        spent=_ZERO if envelope.target_amount is None else None,
        target=envelope.target_amount,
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
    return {
        "id": str(card.id),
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


def envelope_overview(budget: Budget) -> EnvelopeOverview:
    groups = {
        code: EnvelopeGroup(code=code, name=name, icon=icon_path(icon))
        for code, name, icon in _GROUPS
    }
    active = budget.envelopes.filter(archived_at__isnull=True).order_by("pk")
    for envelope in active:
        groups[envelope.envelope_type].cards.append(_card(envelope))

    return EnvelopeOverview(
        groups=tuple(groups.values()),
        count=len(active),
        archive_count=budget.envelopes.filter(archived_at__isnull=False).count(),
        total=sum((group.total for group in groups.values()), _ZERO),
        aside=sum((groups[code].total for code in _SET_ASIDE), _ZERO),
        # Account balances cannot stand in for the eligible funds calculation in block 3.
        free=None if budget.accounts.filter(archived_at__isnull=True).exists() else _ZERO,
    )
