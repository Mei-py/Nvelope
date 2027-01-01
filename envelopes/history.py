"""Monthly envelope movements, independent of cash account history."""

import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.db.models import OuterRef, Q, Subquery
from django.http import Http404
from django.utils.formats import date_format

from shared.months import month_navigation

from .models import Envelope, EnvelopeEntry, EnvelopeVersion, FundingEvent
from .subcategories import child_details

HISTORY_TYPES = (
    ("allocation", "Пополнение"),
    ("expense", "Расход"),
    ("reallocation", "Перераспределение"),
)


@dataclass(frozen=True)
class Movement:
    date: date
    type: str
    title: str
    amount: Decimal
    category_id: int | None = None
    subcategory_id: int | None = None
    split_id: int | None = None


@dataclass(frozen=True)
class MonthHistory:
    opening_balance: Decimal = Decimal("0.00")
    movements: tuple[Movement, ...] = ()
    spent: Decimal = Decimal("0.00")


def read_month(envelope: Envelope, first: date) -> MonthHistory:
    from .funding import read_month as funded_history

    return funded_history(envelope, first)


def _category_ids(envelope: Envelope, value: str) -> set[int]:
    if not re.fullmatch(r"[1-9][0-9]{0,18}", value) or int(value) >= 2**63:
        raise Http404
    pk = int(value)
    active = envelope.budget.expense_categories.filter(archived_at__isnull=True).filter(
        Q(parent__isnull=True)
        | Q(parent__budget_id=envelope.budget_id, parent__archived_at__isnull=True)
    )
    ids = set(active.filter(Q(pk=pk) | Q(parent_id=pk)).values_list("pk", flat=True))
    if pk not in ids:
        raise Http404
    return ids


def _splits(envelope: Envelope, rows: list[Movement]) -> dict[int, dict]:
    """Fetch all legs for the visible reallocations, including archived participants."""
    ids = {row.split_id for row in rows if row.split_id}
    if not ids:
        return {}
    version = EnvelopeVersion.objects.filter(
        envelope_id=OuterRef("envelope_id"),
        budget_revision__lte=OuterRef("event__budget_revision"),
    ).order_by("-budget_revision")
    entries = (
        EnvelopeEntry.objects.filter(
            event_id__in=ids,
            event__kind=FundingEvent.Kind.REALLOCATION,
            event__budget_id=envelope.budget_id,
            envelope__budget_id=envelope.budget_id,
        )
        .select_related("event", "envelope")
        .annotate(label=Subquery(version.values("name")[:1]))
        .order_by("event_id", "pk")
    )
    grouped = defaultdict(list)
    for entry in entries:
        grouped[entry.event_id].append(entry)
    results = {}
    zone = ZoneInfo(envelope.budget.timezone)
    for event_id, legs in grouped.items():
        sources = [leg for leg in legs if leg.amount < 0]
        if len(sources) != 1:
            continue
        source = sources[0]
        event = source.event
        archived = source.envelope.archived_at
        local = archived.astimezone(zone) if archived else None
        results[event_id] = {
            "source": source.label or source.envelope.name,
            "total": -source.amount,
            "destinations": [
                {"name": leg.label or leg.envelope.name, "amount": leg.amount}
                for leg in legs
                if leg.amount > 0
            ],
            "release": -sum(leg.amount for leg in legs),
            "comment": event.comment,
            "time": event.effective_time.strftime("%H:%M"),
            "archive": bool(
                local
                and (local.date(), local.time()) == (event.effective_date, event.effective_time)
            ),
        }
    return results


def movement_history(
    envelope: Envelope, first: date, *, kind: str, category: str = "", subcategory: str = ""
) -> dict:
    if kind and kind not in dict(HISTORY_TYPES):
        raise Http404
    children = list(envelope.subcategories.order_by("name", "pk"))
    if subcategory and (category or subcategory not in {str(row.pk) for row in children}):
        raise Http404
    ids = _category_ids(envelope, category) if category else None
    month = read_month(envelope, first)
    spending = defaultdict(Decimal)
    for row in month.movements:
        if row.type == "expense" and row.subcategory_id is not None:
            spending[row.subcategory_id] -= row.amount
    visible = [
        row
        for row in month.movements
        if (not kind or row.type == kind)
        and (ids is None or row.category_id in ids)
        and (not subcategory or row.subcategory_id == int(subcategory))
    ]
    splits = _splits(envelope, visible)
    return {
        **month_navigation(first),
        "month_name": date_format(first, "F").lower(),
        "spent": month.spent,
        "opening_balance": None
        if kind or category or subcategory
        else month.opening_balance or None,
        "subcategories": [
            {**child_details(child), "spent": spending.get(child.pk, Decimal("0.00"))}
            for child in children
            if not child.archived_at or child.pk in spending
        ],
        "movements": [
            {
                "date": row.date,
                "type": row.type,
                "title": row.title,
                "amount": row.amount,
                **({"split": splits[row.split_id]} if row.split_id in splits else {}),
            }
            for row in visible
        ],
    }
