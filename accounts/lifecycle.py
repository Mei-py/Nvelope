"""Signed changes to the set of active accounts."""

from decimal import Decimal

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.http import Http404
from django.utils import timezone

from budgets.models import Budget
from budgets.selectors import get_budget
from transactions.revisions import record_revision, snapshot

from .confirmations import AccountPreview, build_preview
from .models import Account, AccountMovement, MovementType
from .selectors import account_totals
from .services import (
    _account_transaction,
    _active_accounts,
    _apply_fields,
    _check_revision,
    _finish_change,
    _name_taken,
    check_account_journal,
    check_account_name,
)


def _unused_opening(account: Account, *, lock: bool) -> AccountMovement:
    rows = account.movements.order_by("pk")
    if lock:
        rows = rows.select_for_update()
    movements = list(rows[:2])
    if (
        len(movements) != 1
        or movements[0].movement_type != MovementType.OPENING
        or account.reconciliations.exists()
    ):
        raise ValidationError(
            {"account": "Счёт с операциями или сверками можно только архивировать."}
        )
    return movements[0]


def _prepare_removal(
    budget: Budget,
    account_id: int,
    revision: int,
    replacement_id: int | None,
    *,
    delete: bool,
    lock: bool,
) -> tuple[AccountPreview, Account, Account | None, AccountMovement | None]:
    active = _active_accounts(budget, account_id, revision, lock=lock)
    if replacement_id is not None and (
        type(replacement_id) is not int or replacement_id not in active
    ):
        raise Http404
    before = account_totals(active.values())
    account = active.pop(account_id)
    today = budget.local_date()
    check_account_journal(account, today)
    if not delete and account.current_balance:
        raise ValidationError({"current_balance": "Для архивации нужен нулевой остаток."})
    opening = _unused_opening(account, lock=lock) if delete else None
    replacement = active.get(replacement_id) if replacement_id is not None else None
    if account.is_default and active:
        if replacement is None:
            raise ValidationError({"replacement_id": "Выберите другой основной счёт."})
    elif replacement_id is not None:
        raise ValidationError({"replacement_id": "Замена основного счёта не требуется."})

    previous = account.current_balance
    account.current_balance = Decimal("0.00")
    preview = build_preview(
        budget,
        account,
        before,
        account_totals(active.values()),
        previous,
        today,
        action="delete" if delete else "archive",
        proposal={
            "name": account.name,
            "default": account.is_default,
            "replacement": replacement_id,
            "opening": opening.pk if opening else None,
        },
    )
    return preview, account, replacement, opening


def preview_account_archive(
    user: User | AnonymousUser, account_id: int, *, revision: int, replacement_id: int | None = None
) -> AccountPreview:
    return _prepare_removal(
        get_budget(user), account_id, revision, replacement_id, delete=False, lock=False
    )[0]


def preview_account_deletion(
    user: User | AnonymousUser, account_id: int, *, revision: int, replacement_id: int | None = None
) -> AccountPreview:
    return _prepare_removal(
        get_budget(user), account_id, revision, replacement_id, delete=True, lock=False
    )[0]


def _finish_removal(budget: Budget, replacement: Account | None) -> None:
    if replacement is not None:
        replacement.is_default = True
        replacement.save(update_fields=["is_default", "updated_at"])
    _finish_change(budget)


def archive_account(
    user: User | AnonymousUser,
    account_id: int,
    *,
    revision: int,
    replacement_id: int | None = None,
    confirmation: str | None = None,
) -> Account:
    with _account_transaction(user) as budget:
        preview, account, replacement, _ = _prepare_removal(
            budget, account_id, revision, replacement_id, delete=False, lock=True
        )
        preview.verify(confirmation)
        account.archived_at = timezone.now()
        account.is_default = False
        account.save(update_fields=["archived_at", "is_default", "updated_at"])
        _finish_removal(budget, replacement)
        return account


def delete_account(
    user: User | AnonymousUser,
    account_id: int,
    *,
    revision: int,
    replacement_id: int | None = None,
    confirmation: str | None = None,
) -> None:
    with _account_transaction(user) as budget:
        preview, account, replacement, opening = _prepare_removal(
            budget, account_id, revision, replacement_id, delete=True, lock=True
        )
        preview.verify(confirmation)
        assert opening is not None
        before = snapshot(budget, opening)
        opening.delete()
        record_revision(budget, opening, before)
        account.delete()
        _finish_removal(budget, replacement)


def _prepare_restore(
    budget: Budget, account_id: int, revision: int, name: str | None, *, lock: bool
) -> tuple[AccountPreview, Account]:
    if type(account_id) is not int:
        raise Http404
    archived = budget.accounts.filter(archived_at__isnull=False)
    if lock:
        archived = archived.select_for_update()
    try:
        account = archived.get(pk=account_id)
    except Account.DoesNotExist:
        raise Http404 from None
    _check_revision(budget, revision)
    today = budget.local_date()
    check_account_journal(account, today)
    original = account.name
    if name is None:
        check_account_name(budget, original)
    else:
        if not _name_taken(budget, original):
            raise ValidationError({"name": "Переименование нужно только при совпадении названий."})
        _apply_fields(account, {"name": name})
        if account.name == original:
            check_account_name(budget, original)

    active = list(budget.accounts.filter(archived_at__isnull=True))
    account.is_default = not active
    account.archived_at = None
    totals = account_totals(active)
    # Archived balances are zero by database constraint.
    preview = build_preview(
        budget,
        account,
        totals,
        totals,
        account.current_balance,
        today,
        action="restore",
        proposal={"original": original, "name": account.name, "default": account.is_default},
    )
    return preview, account


def preview_account_restore(
    user: User | AnonymousUser, account_id: int, *, revision: int, name: str | None = None
) -> AccountPreview:
    return _prepare_restore(get_budget(user), account_id, revision, name, lock=False)[0]


def restore_account(
    user: User | AnonymousUser,
    account_id: int,
    *,
    revision: int,
    name: str | None = None,
    confirmation: str | None = None,
) -> Account:
    with _account_transaction(user) as budget:
        preview, account = _prepare_restore(budget, account_id, revision, name, lock=True)
        preview.verify(confirmation)
        account.save(update_fields=["name", "archived_at", "is_default", "updated_at"])
        _finish_change(budget)
        return account
