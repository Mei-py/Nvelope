from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from queue import Queue
from threading import Barrier
from time import monotonic, sleep

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, connections, transaction

from access.services import create_user
from accounts.models import AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.archiving import (
    archive_category,
    preview_category_archive,
    preview_category_restore,
    restore_category,
)
from categories.models import ExpenseCategory, SpendingType
from categories.services import create_category
from categories.sources import create_income_source, edit_income_source

pytestmark = pytest.mark.django_db(transaction=True)


def new_category(owner, *, revision, parent=None, name="Питание"):
    return create_category(
        owner,
        revision=revision,
        name=name,
        icon_id="home-house",
        parent_id=parent.pk if parent else None,
        color_id=None if parent else "01",
        spending_type=None if parent else SpendingType.EVERYDAY,
    )


def new_source(owner, *, revision):
    return create_income_source(
        owner, revision=revision, name="Зарплата", icon_id="finance-wallet", color_id="01"
    )


def race(*actions):
    barrier = Barrier(len(actions))

    def submit(action):
        try:
            barrier.wait(timeout=10)
            action()
            return "committed"
        except ValidationError as error:
            assert set(error.message_dict) == {"revision"}
            return "stale"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=len(actions)) as pool:
        return list(pool.map(submit, actions, timeout=30))


def test_account_and_both_catalogues_share_one_revision():
    # Settings: simultaneous changes from separate tabs use one budget revision.
    owner = create_user("shared_revision_example")
    key = new_creation_key()

    def new_account():
        return create_account(
            owner,
            revision=0,
            name="Кошелёк",
            account_type="cash",
            icon_id="finance-wallet",
            color_id="01",
            opening_amount="125,50",
            opening_date=date(2020, 1, 1),
            creation_key=key,
        )

    results = race(
        new_account,
        lambda: new_category(owner, revision=0),
        lambda: new_source(owner, revision=0),
    )
    budget = Budget.objects.get(owner=owner)
    assert results.count("committed") == 1
    assert results.count("stale") == 2
    assert budget.revision == 1
    assert budget.accounts.count() == int(results[0] == "committed")
    assert budget.expense_categories.count() == int(results[1] == "committed")
    assert budget.income_sources.count() == int(results[2] == "committed")
    assert AccountMovement.objects.filter(account__budget=budget).count() == budget.accounts.count()
    if results[0] == "committed":
        account = budget.accounts.get()
        assert account.current_balance == account.movements.get().amount == Decimal("125.50")
        assert account.is_default


def test_held_budget_lock_does_not_block_another_owners_catalogue():
    owner = create_user("held_catalogue_example")
    other = create_user("independent_catalogue_example")
    pid = Queue()

    def blocked_category():
        try:
            connection.ensure_connection()
            pid.put(connection.connection.info.backend_pid)
            return new_category(owner, revision=0).pk
        finally:
            connections.close_all()

    def independent_source():
        try:
            return new_source(other, revision=0).pk
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        with transaction.atomic():
            Budget.objects.select_for_update().get(owner=owner)
            waiting = pool.submit(blocked_category)
            blocked = pid.get(timeout=10)
            deadline = monotonic() + 10
            with connection.cursor() as cursor:
                while True:
                    cursor.execute("SELECT pg_backend_pid() = ANY(pg_blocking_pids(%s))", [blocked])
                    if cursor.fetchone()[0]:
                        break
                    assert not waiting.done() and monotonic() < deadline
                    sleep(0.01)
            source_id = pool.submit(independent_source).result(timeout=10)
            assert not waiting.done()
        category_id = waiting.result(timeout=10)
    first = Budget.objects.get(owner=owner)
    second = Budget.objects.get(owner=other)
    assert first.revision == second.revision == 1
    assert first.expense_categories.get().pk == category_id
    assert second.income_sources.get().pk == source_id
    assert not first.income_sources.exists()
    assert not second.expense_categories.exists()


def test_restore_confirmation_races_with_source_edit():
    # D250/D267: a stale confirmation must never partially restore a branch.
    owner = create_user("restore_race_example")
    parent = new_category(owner, revision=0)
    child = new_category(owner, revision=1, parent=parent, name="Продукты")
    source = new_source(owner, revision=2)
    archive = preview_category_archive(owner, parent.pk, revision=3)
    archive_category(owner, parent.pk, revision=3, confirmation=archive.token)
    parent.refresh_from_db()
    child.refresh_from_db()
    archived_state = (parent.archived_at, parent.archive_batch)
    assert archived_state == (child.archived_at, child.archive_batch)
    restore = preview_category_restore(owner, parent.pk, revision=4)

    results = race(
        lambda: restore_category(owner, parent.pk, revision=4, confirmation=restore.token),
        lambda: edit_income_source(owner, source.pk, revision=4, name="Премия"),
    )
    assert results.count("committed") == results.count("stale") == 1
    assert Budget.objects.get(owner=owner).revision == 5
    parent.refresh_from_db()
    child.refresh_from_db()
    source.refresh_from_db()
    expected_state = (None, None) if results[0] == "committed" else archived_state
    assert (parent.archived_at, parent.archive_batch) == expected_state
    assert (child.archived_at, child.archive_batch) == expected_state
    assert source.name == ("Премия" if results[1] == "committed" else "Зарплата")
    assert ExpenseCategory.objects.filter(budget__owner=owner).count() == 2
