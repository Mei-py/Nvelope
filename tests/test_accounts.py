from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import DataError, IntegrityError, connections, transaction
from django.db.models import ProtectedError
from django.utils.timezone import is_aware, now

from access.services import create_user
from accounts.models import Account, AccountMovement, AccountType, MovementType
from accounts.validators import parse_money


@pytest.fixture
def budget(db):
    return create_user("mira_example").budget


def account(budget, **overrides):
    fields = {
        "budget": budget,
        "name": "Карта",
        "account_type": "debit",
        "icon_id": "home-house",
        "color_id": "01",
        "include_in_total": True,
        "include_in_budget": False,
        "is_default": False,
        "current_balance": Decimal("0.00"),
        "creation_key": uuid4(),
        "creation_digest": "a" * 64,
    }
    return Account(**(fields | overrides))


def opening(parent, **overrides):
    fields = {
        "account": parent,
        "movement_type": "opening",
        "amount": Decimal("0.00"),
        "effective_date": date(2026, 1, 31),
    }
    return AccountMovement(**(fields | overrides))


def test_new_budgets_are_empty_and_models_are_private(budget):
    assert not budget.accounts.exists()
    assert not AccountMovement.objects.exists()
    assert not admin.site.is_registered(Account)
    assert not admin.site.is_registered(AccountMovement)
    assert set(AccountType.values) == {"debit", "cash", "savings", "other"}
    assert MovementType.values == [
        "opening",
        "income",
        "expense",
        "transfer_out",
        "transfer_in",
        "transfer_fee",
        "adjustment",
    ]


@pytest.mark.parametrize("kind", ["debit", "cash", "savings", "other"])
def test_account_and_dated_zero_opening_round_trip(budget, kind):
    parent = account(budget, account_type=kind)
    parent.save()
    movement = opening(parent)
    movement.save()
    saved = budget.accounts.get()
    posted = saved.movements.get()
    for row in (saved, posted):
        assert is_aware(row.created_at)
        assert is_aware(row.updated_at)
    assert saved.account_type == kind
    assert saved.bank_name == saved.comment == ""
    assert saved.color_id == "01"
    assert saved.icon_id == "home-house"
    assert saved.archived_at is None
    assert saved.include_in_total and not saved.include_in_budget
    assert saved.creation_key == parent.creation_key
    assert saved.creation_digest == parent.creation_digest
    assert saved.current_balance == posted.amount == Decimal("0.00")
    assert posted.effective_date == date(2026, 1, 31)
    assert posted.effective_time is None and posted.income_source_id is None
    assert posted.comment == ""
    with pytest.raises(ProtectedError):
        budget.delete()
    with pytest.raises(ProtectedError):
        saved.delete()


@pytest.mark.parametrize("balance", [Decimal("0.01"), Decimal("-0.01")])
def test_database_requires_zero_balance_on_archive_and_while_archived(budget, balance):
    row = account(budget, current_balance=balance)
    row.save()
    target = budget.accounts.filter(pk=row.pk)
    with pytest.raises(IntegrityError, match="account_archived_zero_balance"), transaction.atomic():
        target.update(archived_at=now())
    target.update(current_balance=0, archived_at=now())
    with pytest.raises(IntegrityError, match="account_archived_zero_balance"), transaction.atomic():
        target.update(current_balance=balance)
    row.refresh_from_db()
    assert row.archived_at is not None and row.current_balance == 0


def test_text_limits_allow_multiline_comments_and_preserve_case(budget):
    row = account(budget, name="Я" * 100, bank_name="Б" * 150, comment="А\n" + "Я" * 998)
    row.save()
    saved = Account.objects.get()
    assert (saved.name, saved.bank_name, saved.comment) == (row.name, row.bank_name, row.comment)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "  "),
        ("name", "А\nБ"),
        ("name", "Я" * 101),
        ("bank_name", "Б" * 151),
        ("comment", "Я" * 1001),
        ("account_type", ""),
        ("account_type", "credit"),
        ("icon_id", "missing-example"),
        ("icon_id", "<svg>"),
        ("color_id", "#abcdef"),
        ("color_id", "99"),
        ("color_id", "1"),
        ("creation_digest", "x" * 64),
        ("creation_digest", "a" * 63),
        ("current_balance", None),
        ("current_balance", Decimal("1.234")),
        ("current_balance", Decimal("10000000000")),
        ("current_balance", 1.25),
    ],
)
def test_account_validation_prevents_invalid_writes(budget, field, value):
    with pytest.raises(ValidationError):
        account(budget, **{field: value}).save()
    assert not Account.objects.exists()


@pytest.mark.parametrize(
    "changes",
    [
        {"account_type": "credit"},
        {"name": "  "},
        {"name": "Две  карты"},
        {"name": "Две\u00a0карты"},
        {"creation_digest": "z" * 64},
        {"comment": "Я" * 1001},
        {"comment": None},
        {"bank_name": None},
        {"current_balance": None},
        {"include_in_total": None},
        {"include_in_budget": None},
        {"is_default": None},
        {"budget_id": None},
        {"creation_key": None},
        {"creation_digest": None},
        {"icon_id": "A"},
        {"icon_id": "ё"},
        {"icon_id": ""},
        {"color_id": "０１"},
        {"color_id": "1"},
        {"is_default": True, "archived_at": now()},
    ],
)
def test_database_checks_bypass_model_validation(budget, changes):
    row = account(budget)
    row.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        Account.objects.filter(pk=row.pk).update(**changes)


@pytest.mark.parametrize(
    "changes",
    [{"name": "Я" * 101}, {"bank_name": "Б" * 151}, {"current_balance": Decimal("10000000000")}],
)
def test_database_rejects_overflow(budget, changes):
    account(budget).save()
    with pytest.raises(DataError), transaction.atomic():
        Account.objects.update(**changes)


@pytest.mark.parametrize("separator", ["   ", "\t"])
def test_active_names_and_defaults_are_budget_scoped(budget, separator):
    row = account(budget, name=f"  МоЯ{separator}Ёлка  ", is_default=True)
    row.save()
    row.refresh_from_db()
    assert row.name == "МоЯ Ёлка"
    with pytest.raises(IntegrityError), transaction.atomic():
        account(budget, name="моя  ёЛКА", account_type="cash").save()
    distinct = account(budget, name="моя елка")
    distinct.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        Account.objects.filter(pk=distinct.pk).update(is_default=True)
    other = create_user("igor_example").budget
    account(other, name=row.name, creation_key=row.creation_key, is_default=True).save()
    row.archived_at = now()
    row.is_default = False
    row.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        account(budget, name="Другая", creation_key=row.creation_key).save()
    account(budget, name="моя ёлка", is_default=True).save()
    with pytest.raises(IntegrityError), transaction.atomic():
        Account.objects.filter(pk=row.pk).update(archived_at=None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0", "0.00"),
        ("1 234 567,89", "1234567.89"),
        ("12.5", "12.50"),
        (Decimal("-9999999999.99"), "-9999999999.99"),
        ("9 999 999 999.99", "9999999999.99"),
    ],
)
def test_parse_exact_rubles(raw, expected):
    parsed = parse_money(raw)
    assert isinstance(parsed, Decimal)
    assert parsed == Decimal(expected)


@pytest.mark.parametrize(
    "raw",
    [
        "1.230",
        "1,005",
        "1e2",
        "NaN",
        "Infinity",
        "",
        "1 23",
        "10000000000",
        "-10000000000",
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("0.001"),
        1.25,
    ],
)
def test_invalid_money_is_never_rounded(raw):
    with pytest.raises(ValidationError):
        parse_money(raw)


def test_single_kopeck_round_trip(budget):
    kopeck = Decimal("0.01")
    row = account(budget, current_balance=kopeck)
    row.save()
    opening(row, amount=kopeck).save()
    assert Account.objects.get().current_balance == kopeck
    assert AccountMovement.objects.get().amount == kopeck


def test_exact_storage_limits_and_opening_sign(budget):
    limit = Decimal("9999999999.99")
    row = account(budget, current_balance=-limit)
    row.save()
    opening(row, amount=limit).save()
    assert Account.objects.get().current_balance == -limit
    assert AccountMovement.objects.get().amount == limit
    with pytest.raises(DataError), transaction.atomic():
        AccountMovement.objects.update(amount=limit + Decimal("0.01"))


def test_postgres_rejects_numeric_nan_even_without_django_validation(budget):
    row = account(budget)
    row.save()
    opening(row).save()
    with connections["default"].cursor() as cursor:
        with pytest.raises(IntegrityError), transaction.atomic():
            cursor.execute("UPDATE accounts_account SET current_balance = 'NaN'::numeric")
        with pytest.raises(IntegrityError), transaction.atomic():
            cursor.execute("UPDATE accounts_accountmovement SET amount = 'NaN'::numeric")


@pytest.mark.parametrize(
    "changes",
    [
        {"movement_type": "unknown"},
        {"amount": Decimal("-0.01")},
        {"amount": None},
        {"effective_date": None},
        {"account_id": None},
    ],
)
def test_database_enforces_opening_rules(budget, changes):
    row = account(budget)
    row.save()
    opening(row).save()
    with pytest.raises(IntegrityError), transaction.atomic():
        AccountMovement.objects.update(**changes)


@pytest.mark.parametrize(
    "amount", [Decimal("-0.01"), Decimal("1.005"), Decimal("10000000000"), 0.1]
)
def test_opening_rejected_before_storage(budget, amount):
    row = account(budget)
    row.save()
    with pytest.raises(ValidationError):
        opening(row, amount=amount).save()
    assert not AccountMovement.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_missing_foreign_keys_fail_on_commit():
    budget = create_user("fk_example").budget
    row = account(budget)
    row.save()
    opening(row).save()
    with pytest.raises(IntegrityError) as missing_budget, transaction.atomic():
        accounts_updated = Account.objects.update(budget_id=-1)
    assert accounts_updated == 1
    assert missing_budget.value.__cause__.sqlstate == "23503"
    with pytest.raises(IntegrityError) as missing_account, transaction.atomic():
        movements_updated = AccountMovement.objects.update(account_id=-1)
    assert movements_updated == 1
    assert missing_account.value.__cause__.sqlstate == "23503"
    assert Account.objects.get().budget_id == budget.pk
    assert AccountMovement.objects.get().account_id == row.pk


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("conflict", ["name", "default", "creation_key", "opening"])
def test_concurrent_inserts_have_one_winner(conflict):
    budget = create_user("race_example").budget
    if conflict == "opening":
        parent = account(budget)
        parent.save()
        rows = [opening(parent), opening(parent)]
    else:
        first = account(budget, name="Карта", is_default=True)
        second = account(budget, name="Другая")
        if conflict == "name":
            second.name = "кАРТА"
        elif conflict == "default":
            second.is_default = True
        else:
            second.creation_key = first.creation_key
        rows = [first, second]
    barrier = Barrier(2)

    def insert(row):
        try:
            with transaction.atomic():
                barrier.wait(timeout=10)
                row.save()
            return True
        except IntegrityError as error:
            assert error.__cause__.sqlstate == "23505"
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(insert, rows, timeout=20)) == [False, True]
    assert Account.objects.count() == 1
    assert AccountMovement.objects.count() == int(conflict == "opening")
