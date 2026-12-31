from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from decimal import Decimal
from queue import Queue
from threading import Barrier
from time import monotonic, sleep
from uuid import UUID, uuid4

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, connections, transaction
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner():
    return create_user("mira_example")


def proposal(**changes):
    return {
        "name": "  Моя   Ёлка ",
        "account_type": "debit",
        "icon_id": "home-house",
        "color_id": "01",
        "opening_amount": "1 234,50",
        "opening_date": date(2020, 1, 31),
        "revision": 0,
        "creation_key": uuid4(),
    } | changes


def assert_budget(owner, revision, count):
    budget = Budget.objects.get(owner=owner)
    assert budget.revision == revision
    assert budget.accounts.count() == count
    active = budget.accounts.filter(archived_at=None)
    assert active.filter(is_default=True).count() == int(active.exists())
    for row in budget.accounts.all():
        movement = row.movements.get()
        assert movement.movement_type == "opening"
        assert movement.amount == row.current_balance


def test_server_keys_are_independent_uuid4():
    first, second = new_creation_key(), new_creation_key()
    assert first != second
    assert first.version == second.version == 4


def test_savings_retry_preserves_original_digest_default(owner):
    data = proposal(account_type="savings")
    row = create_account(owner, **data, include_in_budget=False)
    assert create_account(owner, **data).pk == row.pk
    assert row.include_in_budget and row.movements.count() == 1
    assert_budget(owner, 1, 1)


@pytest.mark.parametrize("kind", ["cash", "debit", "other", "savings"])
@pytest.mark.parametrize("amount", ["0", "0.01", "9999999999.99"])
def test_first_account_posts_exact_opening(owner, kind, amount):
    data = proposal(account_type=kind, opening_amount=amount)
    row = create_account(owner, **data)
    row.refresh_from_db()
    assert row.budget_id == owner.budget.pk
    assert row.account_type == kind
    assert row.name == "Моя Ёлка"
    assert (row.icon_id, row.color_id) == ("home-house", "01")
    assert row.bank_name == row.comment == ""
    assert row.is_default and row.include_in_total
    assert row.include_in_budget
    assert row.current_balance == Decimal(amount)
    assert row.movements.get().effective_date == data["opening_date"]
    assert row.creation_key == data["creation_key"]
    assert_budget(owner, 1, 1)


def test_legacy_request_cannot_exclude_savings_from_budget(owner):
    data = proposal(account_type="savings", include_in_budget=False, include_in_total=False)
    account = create_account(owner, **data)
    account.refresh_from_db()
    assert account.include_in_budget and not account.include_in_total
    assert create_account(owner, **data) == account
    assert_budget(owner, 1, 1)


def test_explicit_settings_and_default_replacement(owner):
    first = create_account(owner, **proposal())
    second = create_account(
        owner,
        **proposal(
            name="Моя Елка",
            revision=1,
            account_type="savings",
            include_in_total=False,
            bank_name="  Банк   Пример ",
            comment="Один\nДва",
        ),
    )
    assert not second.is_default
    assert second.include_in_budget and not second.include_in_total
    assert (second.bank_name, second.comment) == ("Банк Пример", "Один\nДва")
    third = create_account(owner, **proposal(name="Наличные", revision=2, is_default=True))
    first.refresh_from_db()
    assert third.is_default and not first.is_default
    assert_budget(owner, 3, 3)


@pytest.mark.parametrize("kind", ["cash", "debit", "other", "savings"])
def test_negative_opening_cannot_replace_default(owner, kind):
    first = create_account(owner, **proposal())
    with pytest.raises(ValidationError) as error:
        create_account(
            owner,
            **proposal(
                account_type=kind, name="Запас", opening_amount="-0.01", revision=1, is_default=True
            ),
        )
    assert "opening_amount" in error.value.message_dict
    assert Account.objects.get(is_default=True) == first
    assert_budget(owner, 1, 1)


@pytest.mark.parametrize(
    ("field", "invalid"),
    [
        ("name", "  "),
        ("name", "А\nБ"),
        ("bank_name", "Банк\nПример"),
        ("account_type", ""),
        ("icon_id", "missing-example"),
        ("color_id", "99"),
        ("opening_amount", "0.001"),
        ("opening_amount", "10000000000"),
        ("opening_amount", None),
        ("opening_date", None),
        ("creation_key", UUID(int=1)),
        ("revision", False),
        ("is_default", "False"),
    ],
)
def test_invalid_proposal_leaves_budget_empty(owner, field, invalid):
    with pytest.raises(ValidationError):
        create_account(owner, **proposal(**{field: invalid}))
    assert_budget(owner, 0, 0)


def test_opening_cutoff_is_budget_midnight(owner, monkeypatch):
    monkeypatch.setattr(timezone, "now", lambda: datetime(2026, 1, 31, 21, tzinfo=UTC))
    data = proposal(opening_date=date(2026, 2, 1))
    other = create_user("igor_example")
    Budget.objects.filter(owner=other).update(timezone="UTC")
    create_account(owner, **data)
    with pytest.raises(ValidationError) as error:
        create_account(other, **data)
    assert "opening_date" in error.value.message_dict
    assert_budget(owner, 1, 1)
    assert_budget(other, 0, 0)


def test_retry_after_edit_and_archiving_is_read_only(owner, caplog):
    data = proposal(comment="Тестовая заметка", opening_amount="0,00")
    first = create_account(owner, **data)
    Account.objects.filter(pk=first.pk).update(
        name="Новое имя", archived_at=timezone.now(), is_default=False
    )
    Budget.objects.filter(owner=owner).update(revision=2)
    fresh = create_account(owner, **proposal(revision=2))
    assert fresh.is_default
    before = list(Account.objects.order_by("pk").values())
    movements = list(AccountMovement.objects.order_by("pk").values())
    replay = create_account(owner, **(data | {"opening_amount": "0", "name": "Моя Ёлка"}))
    assert replay.pk == first.pk
    assert list(Account.objects.order_by("pk").values()) == before
    assert list(AccountMovement.objects.order_by("pk").values()) == movements
    assert_budget(owner, 3, 2)
    assert data["comment"] not in caplog.text


@pytest.mark.parametrize(
    "change",
    [
        {"opening_amount": "1234.51"},
        {"opening_date": date(2020, 1, 30)},
        {"name": "Иная"},
        {"account_type": "cash"},
        {"icon_id": "nature-cottage"},
        {"color_id": "02"},
        {"include_in_total": False},
        {"include_in_budget": False},
        {"bank_name": "Банк Пример"},
        {"comment": "Пометка"},
        {"is_default": True},
    ],
)
def test_key_conflict_precedes_revision_and_duplicate_name(owner, change):
    data = proposal()
    create_account(owner, **data)
    with pytest.raises(ValidationError) as error:
        create_account(owner, **(data | change))
    assert "creation_key" in error.value.message_dict
    assert_budget(owner, 1, 1)


def test_duplicate_name_and_stale_explicit_replacement(owner):
    first = create_account(owner, **proposal())
    with pytest.raises(ValidationError) as duplicate:
        create_account(owner, **proposal(name="моЯ ёЛКА", account_type="cash", revision=1))
    assert "name" in duplicate.value.message_dict
    with pytest.raises(ValidationError) as stale:
        create_account(owner, **proposal(name="Запас", is_default=True))
    assert "revision" in stale.value.message_dict
    assert Account.objects.get(is_default=True) == first
    assert_budget(owner, 1, 1)


def test_key_and_name_are_scoped_before_retry_lookup(owner):
    data = proposal()
    first = create_account(owner, **data)
    other = create_user("igor_example")
    second = create_account(other, **data)
    assert first.pk != second.pk
    assert first.budget_id != second.budget_id
    assert create_account(owner, **data).pk == first.pk
    assert create_account(other, **data).pk == second.pk
    User.objects.filter(pk=owner.pk).update(is_active=False)
    for denied in (AnonymousUser(), owner):
        with pytest.raises(PermissionDenied):
            create_account(denied, **data)
    assert_budget(owner, 1, 1)
    assert_budget(other, 1, 1)


def test_missing_budget_never_created_on_write(owner):
    Budget.objects.filter(owner=owner).delete()
    with pytest.raises(PermissionDenied):
        create_account(owner, **proposal())
    assert not Budget.objects.exists()


@pytest.mark.parametrize(
    "statement",
    [
        'INSERT INTO "accounts_account"',
        'INSERT INTO "accounts_accountmovement"',
        'UPDATE "budgets_budget"',
    ],
)
def test_partial_failure_restores_default_and_releases_key(owner, statement):
    first = create_account(owner, **proposal())
    data = proposal(name="Запас", revision=1, is_default=True)

    def interrupt(execute, sql, params, many, context):
        result = execute(sql, params, many, context)
        if sql.startswith(statement):
            raise RuntimeError("interrupted write")
        return result

    with connection.execute_wrapper(interrupt), pytest.raises(RuntimeError, match="interrupted"):
        create_account(owner, **data)
    first.refresh_from_db()
    assert first.is_default
    assert_budget(owner, 1, 1)
    assert create_account(owner, **data).is_default
    assert_budget(owner, 2, 2)


@pytest.mark.parametrize("race", ["retry", "different", "replacement", "conflict"])
def test_simultaneous_submissions(owner, race):
    replacing = race == "replacement"
    if replacing:
        create_account(owner, **proposal(name="Старый"))
    first = proposal(revision=int(replacing), is_default=replacing)
    second = first.copy()
    if race in ("different", "replacement"):
        second.update(name="Запас", creation_key=uuid4())
    elif race == "conflict":
        second.update(opening_amount="20.01")
    barrier = Barrier(2)

    def submit(data):
        try:
            barrier.wait(timeout=10)
            return create_account(owner, **data).pk
        except ValidationError as error:
            return next(iter(error.message_dict))
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, [first, second], timeout=20))
    winner = Account.objects.get(is_default=True)
    if race == "retry":
        assert results == [winner.pk, winner.pk]
    else:
        field = "creation_key" if race == "conflict" else "revision"
        assert set(results) == {winner.pk, field}
    assert_budget(owner, 2 if replacing else 1, 2 if replacing else 1)


def test_budget_lock_serializes_only_its_own_writers(owner):
    other = create_user("igor_example")
    pid = Queue()

    def submit(user):
        try:
            connection.ensure_connection()
            pid.put(connection.connection.info.backend_pid)
            return create_account(user, **proposal()).pk
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        with transaction.atomic():
            Budget.objects.select_for_update().get(owner=owner)
            waiting = pool.submit(submit, owner)
            blocked = pid.get(timeout=10)
            deadline = monotonic() + 10
            with connection.cursor() as cursor:
                while True:
                    cursor.execute("SELECT pg_backend_pid() = ANY(pg_blocking_pids(%s))", [blocked])
                    if cursor.fetchone()[0]:
                        break
                    assert not waiting.done() and monotonic() < deadline
                    sleep(0.01)
            assert pool.submit(submit, other).result(timeout=10)
            assert not waiting.done()
        assert waiting.result(timeout=10)
    assert_budget(owner, 1, 1)
    assert_budget(other, 1, 1)
