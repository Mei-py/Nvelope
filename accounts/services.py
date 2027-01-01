import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Max, Min, Q, Sum, Value
from django.http import Http404
from django.utils import timezone

from budgets.models import Budget
from budgets.selectors import get_budget
from shared.names import normalize_name, normalized_name
from transactions.revisions import record_revision, snapshot

from .confirmations import AccountPreview, build_preview
from .models import Account, AccountMovement, AccountType, MovementType
from .selectors import account_totals
from .validators import parse_money

_DUPLICATE_NAME = "Активный счёт с таким названием уже существует."
_KEY_CONFLICT = "Этот ключ уже использован для создания счёта с другими данными."
_CONFLICTS = {
    "account_unique_active_name": ("name", _DUPLICATE_NAME),
    "account_unique_creation_key": ("creation_key", _KEY_CONFLICT),
    "account_one_active_default": ("is_default", "Основной счёт изменился. Обновите данные."),
}


def new_creation_key() -> UUID:
    """Issue once per new form. Preserve the same key on retry."""
    return uuid4()


def _lock_budget(user: User | AnonymousUser) -> Budget:
    try:
        return Budget.objects.select_for_update(of=("self",)).get(
            owner_id=user.pk, owner__is_active=True, free_funds_started_at__isnull=False
        )
    except Budget.DoesNotExist:
        raise PermissionDenied from None


@contextmanager
def _account_transaction(user: User | AnonymousUser) -> Iterator[Budget]:
    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied
    try:
        with transaction.atomic(durable=True):
            yield _lock_budget(user)
    except IntegrityError as error:
        diag = getattr(error.__cause__, "diag", None)
        conflict = _CONFLICTS.get(getattr(diag, "constraint_name", None))
        if conflict is None:
            raise
        field, message = conflict
        raise ValidationError({field: message}) from None


def _check_revision(budget: Budget, revision: int) -> None:
    if type(revision) is not int or revision != budget.revision:
        raise ValidationError({"revision": "Бюджет изменился. Обновите данные."})


def _finish_change(budget: Budget) -> None:
    active = budget.accounts.filter(archived_at__isnull=True)
    if not active.filter(is_default=True).exists() and active.exists():
        raise ValidationError({"is_default": "Укажите один основной счёт."})
    budget.revision += 1
    budget.save(update_fields=["revision"])


def check_account_journal(account: Account, today: date, field: str = "account") -> date:
    """Check the stored balance and return the first financial day."""
    history = account.movements.aggregate(
        opening=Min("effective_date", filter=Q(movement_type=MovementType.OPENING)),
        earliest=Min("effective_date"),
        latest=Max("effective_date"),
        balance=Sum("amount"),
    )
    if (
        history["opening"] is None
        or history["earliest"] != history["opening"]
        or history["latest"] > today
        or history["balance"] != account.current_balance
    ):
        raise ValidationError({field: "Проверьте историю и остаток счёта."})
    return history["opening"]


def _opening_amount(value: Decimal | str | int, day: date) -> Decimal:
    if type(day) is not date:
        raise ValidationError({"opening_date": "Укажите дату начального остатка."})
    try:
        amount = parse_money(value)
    except ValidationError as error:
        raise ValidationError({"opening_amount": error}) from error
    if amount < 0:
        raise ValidationError({"opening_amount": "Начальный остаток не может быть отрицательным."})
    return amount


def _check_day(day: date, today: date) -> None:
    if day > today:
        raise ValidationError({"opening_date": "Дата не может быть в будущем."})


def _name_taken(budget: Budget, name: str, *, exclude_pk: int | None = None) -> bool:
    return (
        budget.accounts.filter(archived_at__isnull=True)
        .exclude(pk=exclude_pk)
        .alias(key=normalized_name("name"))
        .filter(key=normalized_name(Value(name)))
        .exists()
    )


def check_account_name(budget: Budget, name: str, *, exclude_pk: int | None = None) -> None:
    if _name_taken(budget, name, exclude_pk=exclude_pk):
        raise ValidationError({"name": _DUPLICATE_NAME})


def _clean_name(field: str, value: str) -> str:
    try:
        return normalize_name(value)
    except ValidationError as error:
        raise ValidationError({field: error}) from error


def _creation_digest(account: Account, amount: Decimal, day: date) -> str:
    # Capture the user's choice before assigning the first default automatically.
    inputs = {
        "name": account.name,
        "account_type": account.account_type,
        "bank_name": account.bank_name,
        "comment": account.comment,
        "icon_id": account.icon_id,
        "color_id": account.color_id,
        "include_in_total": account.include_in_total,
        "include_in_budget": account.include_in_budget,
        "is_default": account.is_default,
        "opening_amount": format(amount or Decimal(0), ".2f"),
        "opening_date": day.isoformat(),
    }
    data = json.dumps(inputs, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def _post_opening(account: Account, amount: Decimal, day: date) -> None:
    opening = AccountMovement.objects.create(
        account=account, movement_type=MovementType.OPENING, amount=amount, effective_date=day
    )
    record_revision(account.budget, opening)
    account.current_balance = amount
    account.save(update_fields=["current_balance", "updated_at"])


def _create_locked(account: Account, amount: Decimal, day: date, revision: int) -> Account:
    budget = account.budget
    # Include archived accounts. Later edits must not change the original retry result.
    existing = budget.accounts.filter(creation_key=account.creation_key).first()
    if existing is not None:
        if existing.creation_digest != account.creation_digest:
            raise ValidationError({"creation_key": _KEY_CONFLICT})
        return existing

    _check_revision(budget, revision)
    _check_day(day, budget.local_date())
    check_account_name(budget, account.name)

    active = budget.accounts.filter(archived_at__isnull=True)
    defaults = active.filter(is_default=True)
    if account.is_default:
        former = defaults.select_for_update().order_by("pk").first()
        if former is not None:
            defaults.filter(pk=former.pk).update(is_default=False, updated_at=timezone.now())
    elif not active.exists():
        account.is_default = True

    # Preserve the original digest for retries. The legacy column has no effect on funding.
    account.include_in_budget = True
    account.save(force_insert=True)
    _post_opening(account, amount, day)
    _finish_change(budget)
    account.newly_created = True
    return account


def create_account(
    user: User | AnonymousUser,
    *,
    name: str,
    account_type: str,
    icon_id: str,
    color_id: str,
    opening_amount: Decimal | str | int,
    opening_date: date,
    creation_key: UUID,
    revision: int,
    bank_name: str = "",
    comment: str = "",
    include_in_total: bool | None = None,
    include_in_budget: bool | None = None,
    is_default: bool = False,
) -> Account:
    """Commit a dated opening or return the account from an identical submission."""
    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied
    if not isinstance(creation_key, UUID) or creation_key.version != 4:
        raise ValidationError({"creation_key": "Неверный ключ создания счёта."})
    amount = _opening_amount(opening_amount, opening_date)
    for field, text in {
        "name": name,
        "bank_name": bank_name,
        "comment": comment,
        "account_type": account_type,
        "icon_id": icon_id,
        "color_id": color_id,
    }.items():
        if not isinstance(text, str) or "\x00" in text:
            raise ValidationError({field: "Неверное текстовое значение."})
    if include_in_total is None:
        include_in_total = True
    if include_in_budget is None:
        # Match pre-upgrade creation keys. _create_locked always enables new accounts.
        include_in_budget = account_type != AccountType.SAVINGS
    for field, flag in {
        "include_in_total": include_in_total,
        "include_in_budget": include_in_budget,
        "is_default": is_default,
    }.items():
        if not isinstance(flag, bool):
            raise ValidationError({field: "Неверное значение переключателя."})

    account = Account(
        name=_clean_name("name", name),
        account_type=account_type,
        icon_id=icon_id,
        color_id=color_id,
        bank_name=_clean_name("bank_name", bank_name) if bank_name else "",
        comment=comment,
        include_in_total=include_in_total,
        include_in_budget=include_in_budget,
        is_default=is_default,
        current_balance=Decimal(0),
        creation_key=creation_key,
    )
    account.creation_digest = _creation_digest(account, amount, opening_date)
    with _account_transaction(user) as budget:
        account.budget = budget
        return _create_locked(account, amount, opening_date, revision)


_TEXT_FIELDS = {"name", "bank_name", "comment", "account_type", "icon_id", "color_id"}
_INCLUSION = {"include_in_total"}


def _active_accounts(
    budget: Budget, account_id: int, revision: int, *, lock: bool
) -> dict[int, Account]:
    # Both totals must describe the same set of active accounts.
    rows = budget.accounts.filter(archived_at__isnull=True).order_by("pk")
    if lock:
        rows = rows.select_for_update()
    accounts = {row.pk: row for row in rows}
    if type(account_id) is not int or account_id not in accounts:
        raise Http404
    _check_revision(budget, revision)
    return accounts


def _apply_fields(account: Account, changes: dict[str, object]) -> set[str]:
    changed = set()
    for field, value in changes.items():
        if field in _TEXT_FIELDS:
            if not isinstance(value, str) or "\x00" in value:
                raise ValidationError({field: "Неверное текстовое значение."})
            if field == "name" or (field == "bank_name" and value):
                value = _clean_name(field, value)
        elif field in _INCLUSION or field == "is_default":
            if not isinstance(value, bool):
                raise ValidationError({field: "Неверное значение переключателя."})
        else:
            raise ValidationError({field: "Это поле нельзя изменить."})
        if value != getattr(account, field):
            changed.add(field)
            setattr(account, field, value)
    account.full_clean(validate_unique=False, validate_constraints=False)
    if "name" in changed:
        check_account_name(account.budget, account.name, exclude_pk=account.pk)
    return changed


def _prepare_edit(
    budget: Budget,
    account: Account,
    accounts: dict[int, Account],
    changes: dict[str, object],
    replacement_id: int | None,
) -> tuple[AccountPreview, set[str], Account | None]:
    before = account_totals(accounts.values())
    previous = next((row for row in accounts.values() if row.is_default), None)
    if replacement_id is not None:
        if type(replacement_id) is not int or replacement_id not in accounts:
            raise Http404
        if (
            previous != account
            or changes.get("is_default") is not False
            or replacement_id == account.pk
        ):
            raise ValidationError({"replacement_id": "Выберите другой основной счёт."})
    changed = _apply_fields(account, changes)
    other = None
    if "is_default" in changed:
        if account.is_default:
            other = previous
        elif replacement_id is None:
            raise ValidationError({"replacement_id": "Выберите другой основной счёт."})
        else:
            other = accounts[replacement_id]
    preview = build_preview(
        budget,
        account,
        before,
        account_totals(accounts.values()),
        account.current_balance,
        budget.local_date(),
        proposal={
            "fields": {field: getattr(account, field) for field in changes},
            "previous": previous.pk if previous else None,
            "replacement": replacement_id,
            "changed": sorted(changed),
        },
    )
    return preview, changed, other


def preview_account_edit(
    user: User | AnonymousUser,
    account_id: int,
    *,
    revision: int,
    replacement_id: int | None = None,
    **changes: object,
) -> AccountPreview:
    budget = get_budget(user)
    accounts = _active_accounts(budget, account_id, revision, lock=False)
    preview, _, _ = _prepare_edit(budget, accounts[account_id], accounts, changes, replacement_id)
    return preview


def edit_account(
    user: User | AnonymousUser,
    account_id: int,
    *,
    revision: int,
    confirmation: str | None = None,
    replacement_id: int | None = None,
    **changes: object,
) -> Account:
    with _account_transaction(user) as budget:
        accounts = _active_accounts(budget, account_id, revision, lock=True)
        account = accounts[account_id]
        preview, changed, other = _prepare_edit(budget, account, accounts, changes, replacement_id)
        if changed & _INCLUSION or confirmation is not None:
            preview.verify(confirmation)
        if changed:
            # Release the partial unique index slot before assigning the new default.
            if other and account.is_default:
                other.is_default = False
                other.save(update_fields=["is_default", "updated_at"])
            account.save(update_fields=[*changed, "updated_at"])
            if other and not account.is_default:
                other.is_default = True
                other.save(update_fields=["is_default", "updated_at"])
            _finish_change(budget)
        return account


def _prepare_opening(
    budget: Budget,
    account: Account,
    accounts: dict[int, Account],
    opening_amount: Decimal | str | int,
    opening_date: date,
    *,
    lock: bool,
) -> tuple[AccountPreview, AccountMovement]:
    amount = _opening_amount(opening_amount, opening_date)
    movements = account.movements.order_by("pk")
    if lock:
        movements = movements.select_for_update()
    rows = list(movements[:2])
    if len(rows) != 1 or rows[0].movement_type != MovementType.OPENING:
        raise ValidationError({"opening_amount": "Начальный остаток нельзя исправить."})
    opening = rows[0]
    if opening.amount != account.current_balance:
        raise ValidationError({"opening_amount": "Остаток счёта не совпадает с историей."})
    today = budget.local_date()
    _check_day(opening_date, today)
    before = account_totals(accounts.values())
    account.current_balance += amount - opening.amount
    preview = build_preview(
        budget,
        account,
        before,
        account_totals(accounts.values()),
        opening.amount,
        today,
        proposal={
            "movement": opening.pk,
            "total": account.include_in_total,
        },
        old_date=opening.effective_date,
        new_date=opening_date,
    )
    return preview, opening


def preview_opening_correction(
    user: User | AnonymousUser,
    account_id: int,
    *,
    revision: int,
    opening_amount: Decimal | str | int,
    opening_date: date,
) -> AccountPreview:
    budget = get_budget(user)
    accounts = _active_accounts(budget, account_id, revision, lock=False)
    preview, _ = _prepare_opening(
        budget, accounts[account_id], accounts, opening_amount, opening_date, lock=False
    )
    return preview


def correct_opening(
    user: User | AnonymousUser,
    account_id: int,
    *,
    revision: int,
    opening_amount: Decimal | str | int,
    opening_date: date,
    confirmation: str | None = None,
) -> Account:
    with _account_transaction(user) as budget:
        accounts = _active_accounts(budget, account_id, revision, lock=True)
        account = accounts[account_id]
        preview, opening = _prepare_opening(
            budget, account, accounts, opening_amount, opening_date, lock=True
        )
        preview.verify(confirmation)
        if opening.amount != account.current_balance or opening.effective_date != opening_date:
            before = snapshot(budget, opening)
            opening.amount = account.current_balance
            opening.effective_date = opening_date
            opening.save(update_fields=["amount", "effective_date", "updated_at"])
            record_revision(budget, opening, before)
            account.save(update_fields=["current_balance", "updated_at"])
            _finish_change(budget)
        return account
