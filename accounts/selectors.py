from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from django.contrib.auth.models import AnonymousUser, User

from budgets.models import Budget
from budgets.selectors import get_budget

from .models import Account, MovementType


@dataclass(frozen=True)
class AccountTotals:
    total: Decimal
    budget: Decimal


@dataclass(frozen=True)
class AccountGroup:
    accounts: tuple[Account, ...]
    total: Decimal


@dataclass(frozen=True)
class AccountOverview:
    budget: Budget
    totals: AccountTotals
    groups: dict[str, AccountGroup]


def account_totals(accounts: Iterable[Account]) -> AccountTotals:
    total = eligible = Decimal("0.00")
    for account in accounts:
        if account.archived_at is not None:
            continue
        if account.include_in_total:
            total += account.current_balance
        if account.include_in_budget:
            eligible += account.current_balance
    return AccountTotals(total, eligible)


def account_overview(user: User | AnonymousUser) -> AccountOverview:
    budget = get_budget(user)
    # Materialize once so cards and all totals describe the same statement snapshot.
    rows = list(
        budget.accounts.filter(archived_at__isnull=True).order_by(
            "-is_default", "-created_at", "-pk"
        )
    )
    grouped = defaultdict(list)
    for row in rows:
        grouped[row.account_type].append(row)
    groups = {
        kind: AccountGroup(tuple(cards), sum((card.current_balance for card in cards), Decimal(0)))
        for kind, cards in grouped.items()
    }
    return AccountOverview(budget, account_totals(rows), groups)


def archived_account_count(user: User | AnonymousUser) -> int:
    if not user.is_authenticated or not user.is_active:
        return 0
    return Account.objects.filter(budget__owner=user, archived_at__isnull=False).count()


def has_only_opening(account: Account) -> bool:
    return list(account.movements.values_list("movement_type", flat=True)[:2]) == [
        MovementType.OPENING
    ]


def lifecycle_action(account: Account, *, opening_only: bool) -> str:
    if account.archived_at is not None:
        return "restore"
    if opening_only and not account.reconciliations.exists():
        return "delete"
    return "archive"


def bank_suggestions(user: User | AnonymousUser) -> tuple[str, ...]:
    return tuple(
        get_budget(user)
        .accounts.exclude(bank_name="")
        .values_list("bank_name", flat=True)
        .order_by("bank_name")
        .distinct()
    )
