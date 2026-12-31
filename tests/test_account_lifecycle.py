from concurrent.futures import ThreadPoolExecutor
from datetime import date, time
from threading import Barrier
from uuid import uuid4

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connections
from django.http import Http404

from access.services import create_user
from accounts.lifecycle import (
    archive_account,
    delete_account,
    preview_account_archive,
    preview_account_deletion,
    preview_account_restore,
    restore_account,
)
from accounts.models import Account, AccountMovement, Reconciliation
from accounts.selectors import account_overview, archived_account_count
from accounts.services import create_account, edit_account, new_creation_key
from budgets.models import Budget
from categories.models import SpendingType
from transactions.models import ExpenseLine, Submission, Transfer
from transactions.reconciliation import post_reconciliation
from transactions.services import post_expense, post_income
from transactions.transfers import post_transfer

pytestmark = pytest.mark.django_db(transaction=True)
REMOVE = [(preview_account_archive, archive_account), (preview_account_deletion, delete_account)]
RESTORE = (preview_account_restore, restore_account)


@pytest.fixture
def owner():
    return create_user("archive_example")


def revision(user):
    return Budget.objects.get(owner=user).revision


def opening(user, name="Для поездок", amount=0, **fields):
    return dict(
        name=name,
        account_type="debit",
        bank_name="Банк Север",
        icon_id="finance-card",
        color_id="02",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=revision(user),
        **fields,
    )


def add(user, *args, **fields):
    return create_account(user, **opening(user, *args, **fields))


def snapshot(*models):
    return [list(model.objects.order_by("pk").values()) for model in models]


def archive(user, row, **fields):
    args = {"revision": revision(user), **fields}
    preview = preview_account_archive(user, row.pk, **args)
    archive_account(user, row.pk, **args, confirmation=preview.token)


def test_last_account_round_trip_preserves_settings_and_history(owner):
    row = add(owner, include_in_total=False, comment="Отпуск")
    original = Account.objects.values().get()
    before = snapshot(AccountMovement)
    archive(owner, row)
    row.refresh_from_db()
    assert row.archived_at and not row.is_default
    assert archived_account_count(owner) == 1
    assert not account_overview(owner).groups
    assert revision(owner) == 2
    preview = preview_account_restore(owner, row.pk, revision=2)
    restore_account(owner, row.pk, revision=2, confirmation=preview.token)
    restored = Account.objects.values().get()
    assert restored == original | {"updated_at": restored["updated_at"]}
    assert archived_account_count(owner) == 0
    assert revision(owner) == 3
    assert snapshot(AccountMovement) == before


@pytest.mark.parametrize("amount", [0, 5000])
def test_delete_last_unused_account_previews_amount_and_removes_opening(owner, amount):
    original = opening(owner, amount=amount, include_in_total=False)
    row = create_account(owner, **original)
    before = snapshot(Budget, Account, AccountMovement)
    preview = preview_account_deletion(owner, row.pk, revision=1)
    assert snapshot(Budget, Account, AccountMovement) == before
    assert preview.old_amount == amount and preview.new_amount == 0
    assert (preview.before.total, preview.before.budget) == (0, amount)
    assert (preview.after.total, preview.after.budget) == (0, 0)
    delete_account(owner, row.pk, revision=1, confirmation=preview.token)
    with pytest.raises(ValidationError) as error:
        create_account(owner, **original)
    assert "revision" in error.value.message_dict
    assert not Account.objects.exists() and not AccountMovement.objects.exists()
    assert revision(owner) == 2
    assert add(owner).is_default


@pytest.mark.parametrize(("preview", "write"), REMOVE)
def test_default_replacement_is_explicit_owned_active_and_bound_to_confirmation(
    owner, preview, write
):
    row = add(owner)
    second = add(owner, "Основная")
    third = add(owner, "Запасная")
    archived = add(owner, "Архив")
    archive(owner, archived)
    foreign = add(create_user("replacement_example"))
    before = snapshot(Budget, Account, AccountMovement)
    for replacement in (foreign, archived):
        with pytest.raises(Http404):
            preview(owner, row.pk, revision=5, replacement_id=replacement.pk)
    for target, replacement in ((row, None), (row, row.pk), (third, second.pk)):
        with pytest.raises(ValidationError) as error:
            preview(owner, target.pk, revision=5, replacement_id=replacement)
        assert "replacement_id" in error.value.message_dict
    token = preview(owner, row.pk, revision=5, replacement_id=second.pk).token
    with pytest.raises(ValidationError):
        write(owner, row.pk, revision=5, replacement_id=third.pk, confirmation=token)
    assert snapshot(Budget, Account, AccountMovement) == before
    write(owner, row.pk, revision=5, replacement_id=second.pk, confirmation=token)
    assert Account.objects.get(budget=row.budget, is_default=True) == second
    assert revision(owner) == 6


def test_restore_rename_only_on_conflict_preserves_active_default(owner):
    row = add(owner)
    archive(owner, row)
    with pytest.raises(ValidationError):
        preview_account_restore(owner, row.pk, revision=2, name="Другое имя")
    active = add(owner, "ДЛЯ ПОЕЗДОК")
    for name in (None, " ", " для   поездок ", "Я" * 101):
        with pytest.raises(ValidationError) as error:
            preview_account_restore(owner, row.pk, revision=3, name=name)
        assert "name" in error.value.message_dict
    args = {"name": "  Старая   карта ", "revision": 3}
    token = preview_account_restore(owner, row.pk, **args).token
    with pytest.raises(ValidationError):
        restore_account(owner, row.pk, revision=3, name="Подмена", confirmation=token)
    restore_account(owner, row.pk, **args, confirmation=token)
    row.refresh_from_db()
    assert row.name == "Старая карта" and row.archived_at is None
    assert Account.objects.get(is_default=True) == active


@pytest.mark.parametrize(("preview", "write"), [*REMOVE, RESTORE])
def test_owner_scope_and_state_checked_for_reads_and_writes(owner, preview, write):
    row = add(owner)
    foreign = add(create_user("outside_archive_example"))
    archived = add(owner, "Закрытый")
    archive(owner, archived)
    if write == restore_account:
        archive(foreign.budget.owner, foreign)
        row, archived = archived, row
    before = snapshot(Budget, Account, AccountMovement)
    owner.is_active = False
    for action in (preview, write):
        for user in (owner, AnonymousUser()):
            with pytest.raises(PermissionDenied):
                action(user, row.pk, revision=3)
    owner.is_active = True
    for action in (preview, write):
        for unavailable in (foreign, archived):
            with pytest.raises(Http404):
                action(owner, unavailable.pk, revision=3)
    assert snapshot(Budget, Account, AccountMovement) == before


@pytest.mark.parametrize(("preview", "write"), [*REMOVE, RESTORE])
def test_confirmation_required_and_replay_does_not_write(owner, preview, write):
    row = add(owner)
    if write == restore_account:
        archive(owner, row)
    version = revision(owner)
    token = preview(owner, row.pk, revision=version).token
    before = snapshot(Budget, Account, AccountMovement)
    for invalid in (None, token + "x"):
        with pytest.raises(ValidationError) as error:
            write(owner, row.pk, revision=version, confirmation=invalid)
        assert "confirmation" in error.value.message_dict
    assert snapshot(Budget, Account, AccountMovement) == before
    write(owner, row.pk, revision=version, confirmation=token)
    after = snapshot(Budget, Account, AccountMovement)
    with pytest.raises(Http404):
        write(owner, row.pk, revision=version, confirmation=token)
    assert snapshot(Budget, Account, AccountMovement) == after


def test_delete_token_cannot_authorize_archive_or_survive_an_edit(owner):
    row = add(owner)
    token = preview_account_deletion(owner, row.pk, revision=1).token
    with pytest.raises(ValidationError):
        archive_account(owner, row.pk, revision=1, confirmation=token)
    edit_account(owner, row.pk, revision=1, name="Новая карта")
    for version in (1, 2):
        with pytest.raises(ValidationError):
            delete_account(owner, row.pk, revision=version, confirmation=token)
    assert Account.objects.get().name == "Новая карта" and revision(owner) == 2


@pytest.mark.parametrize("amount", ["0.01", "-0.01"])
def test_nonzero_balance_must_be_settled(owner, amount):
    row = add(owner)
    add(owner, "Запасной", amount=1)
    post_reconciliation(
        owner,
        account_id=row.pk,
        revision=revision(owner),
        confirm_overdraft=amount.startswith("-"),
        observed_balance=amount,
        adjust=True,
        submission_key=uuid4(),
    )
    with pytest.raises(ValidationError) as error:
        preview_account_archive(owner, row.pk, revision=revision(owner))
    assert "current_balance" in error.value.message_dict


@pytest.mark.parametrize("history", ["match", "adjustment", "purchase", "transfer"])
def test_settled_history_blocks_deletion_and_survives_archive(owner, history):
    row = add(owner, amount={"adjustment": 100, "transfer": 101}.get(history, 0))
    args = dict(amount=100, effective_date=date(2024, 1, 1), effective_time=time(10, 0))
    replacement = None
    if history == "transfer":
        replacement = add(owner, "Кошелёк").pk
        post_transfer(
            owner,
            source_id=row.pk,
            destination_id=replacement,
            fee=1,
            revision=2,
            submission_key=uuid4(),
            **args,
        )
    elif history == "purchase":
        category = row.budget.expense_categories.create(
            name="Продукты",
            icon_id="home-house",
            color_id="01",
            spending_type=SpendingType.EVERYDAY,
        )
        post_income(owner, account_id=row.pk, submission_key=uuid4(), revision=1, **args)
        post_expense(
            owner,
            account_id=row.pk,
            category_id=category.pk,
            submission_key=uuid4(),
            revision=2,
            **args,
        )
    else:
        post_reconciliation(
            owner,
            account_id=row.pk,
            revision=1,
            observed_balance=0,
            adjust=history == "adjustment",
            submission_key=uuid4(),
        )
    models = (AccountMovement, ExpenseLine, Reconciliation, Submission, Transfer)
    before = snapshot(*models)
    with pytest.raises(ValidationError) as error:
        preview_account_deletion(
            owner, row.pk, revision=revision(owner), replacement_id=replacement
        )
    assert "account" in error.value.message_dict
    archive(owner, row, replacement_id=replacement)
    assert snapshot(*models) == before
    assert archived_account_count(owner) == 1


@pytest.mark.parametrize("damage", ["missing", "mismatch"])
def test_invalid_opening_blocks_archive_and_deletion(owner, damage):
    row = add(owner)
    if damage == "missing":
        row.movements.all().delete()
    else:
        row.movements.update(amount=1)
    for preview, _ in REMOVE:
        with pytest.raises(ValidationError):
            preview(owner, row.pk, revision=1)


@pytest.mark.parametrize(("preview", "write"), [*REMOVE, RESTORE])
def test_failure_before_revision_update_rolls_back_every_change(owner, monkeypatch, preview, write):
    row = add(owner)
    if write == restore_account:
        archive(owner, row)
    version = revision(owner)
    token = preview(owner, row.pk, revision=version).token
    before = snapshot(Budget, Account, AccountMovement)

    def interrupt(*args, **kwargs):
        raise RuntimeError("interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(Budget, "save", interrupt)
        with pytest.raises(RuntimeError, match="interrupted"):
            write(owner, row.pk, revision=version, confirmation=token)
    assert snapshot(Budget, Account, AccountMovement) == before
    write(owner, row.pk, revision=version, confirmation=token)
    assert revision(owner) == version + 1


@pytest.mark.parametrize(("preview", "write"), REMOVE)
def test_concurrent_income_and_account_removal_cannot_both_commit(owner, preview, write):
    row = add(owner)
    token = preview(owner, row.pk, revision=1).token
    day = row.budget.local_date()
    start = Barrier(2, timeout=10)

    def submit(action):
        try:
            start.wait()
            if action == "income":
                post_income(
                    owner,
                    account_id=row.pk,
                    amount=500,
                    effective_date=day,
                    effective_time=time(10),
                    submission_key=uuid4(),
                    revision=1,
                )
            else:
                write(owner, row.pk, revision=1, confirmation=token)
            return True
        except (ValidationError, Http404):
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        posted, removed = pool.map(submit, ("income", "remove"))
    assert posted != removed and revision(owner) == 2
    assert Submission.objects.count() == int(posted)
    if posted:
        row.refresh_from_db()
        assert row.archived_at is None and row.current_balance == 500
        assert row.movements.count() == 2
    elif write == delete_account:
        assert not Account.objects.exists() and not AccountMovement.objects.exists()
    else:
        row.refresh_from_db()
        assert row.archived_at and row.current_balance == 0
        assert row.movements.count() == 1
