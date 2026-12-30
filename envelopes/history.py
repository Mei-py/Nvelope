"""Monthly envelope movements, independent of cash account history."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.db.models import Q
from django.http import Http404
from django.utils.formats import date_format

from shared.months import month_navigation

from .models import Envelope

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


@dataclass(frozen=True)
class MonthHistory:
    opening_balance: Decimal = Decimal("0.00")
    movements: tuple[Movement, ...] = ()
    spent: Decimal = Decimal("0.00")


def read_month(envelope: Envelope, first: date) -> MonthHistory:
    # Block 3 introduces the funding journal. Category defaults and past account
    # debits cannot establish which envelope funded a particular purchase.
    return MonthHistory()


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


def movement_history(envelope: Envelope, first: date, *, kind: str, category: str) -> dict:
    if kind and kind not in dict(HISTORY_TYPES):
        raise Http404
    ids = _category_ids(envelope, category) if category else None
    month = read_month(envelope, first)
    return {
        **month_navigation(first),
        "month_name": date_format(first, "F").lower(),
        "spent": month.spent,
        "opening_balance": None if kind or category else month.opening_balance or None,
        "movements": [
            {"date": row.date, "type": row.type, "title": row.title, "amount": row.amount}
            for row in month.movements
            if (not kind or row.type == kind) and (ids is None or row.category_id in ids)
        ],
    }
