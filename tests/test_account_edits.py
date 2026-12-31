from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, connections
from django.http import Http404
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.selectors import account_overview
from accounts.services import (
    correct_opening,
    create_account,
    edit_account,
    new_creation_key,
    preview_account_edit,
    preview_opening_correction,
)
from budgets.models import Budget

pytestmark = pytest.mark.django_db(transaction=True)
ORIGINAL = date(2020, 2, 1)
CORRECTION = {"opening_amount": "55 000,01", "opening_date": date(2020, 1, 31)}


@pytest.fixture
def owner():
    return create_user("mira_example")


def add(user, name="Моя карта", amount=50000, **fields):
    return create_account(
        user,
        name=name,
        account_type="debit",
        opening_amount=amount,
        opening_date=ORIGINAL,
        revision=Budget.objects.get(owner=user).revision,
        icon_id="home-house",
        color_id="01",
        creation_key=new_creation_key(),
        **fields,
    )


def snapshot():
    return [
        list(model.objects.order_by("pk").values()) for model in (Budget, Account, AccountMovement)
    ]


def test_details_preserve_headline_setting_creation_identity_and_opening(owner):
    row = add(owner, include_in_total=False)
    original = row.movements.values().get()
    edited = edit_account(
        owner,
        row.pk,
        revision=1,
        name="  МОЯ    карта ",
        bank_name="Банк Пример",
        comment="Строка 1\nСтрока 2",
        account_type="savings",
        color_id="02",
        icon_id="nature-cottage",
    )
    edited.refresh_from_db()
    assert edited.name == "МОЯ карта"
    assert edited.account_type == "savings"
    assert (edited.color_id, edited.icon_id) == ("02", "nature-cottage")
    assert edited.bank_name == "Банк Пример"
    assert edited.comment == "Строка 1\nСтрока 2"
    assert not edited.include_in_total and edited.include_in_budget
    assert edited.is_default and edited.current_balance == 50000
    assert edited.created_at == row.created_at
    assert edited.creation_key == row.creation_key and edited.creation_digest == row.creation_digest
    assert edited.movements.values().get() == original
    assert Budget.objects.get(owner=owner).revision == 2
    cleared = edit_account(owner, row.pk, revision=2, bank_name="", comment="")
    assert cleared.bank_name == cleared.comment == ""


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "  ДРУГОЙ    счёт "},
        {"name": "  "},
        {"color_id": "99"},
        {"icon_id": "unknown-icon"},
        {"account_type": "unknown"},
        {"comment": "Я" * 1001},
        {"current_balance": "1.00"},
        {"budget_id": 99},
        {"is_default": False},
        {"include_in_budget": False},
    ],
)
def test_invalid_or_unconfirmed_edit_is_atomic(owner, changes):
    row = add(owner)
    add(owner, "Другой счёт")
    before = snapshot()
    with pytest.raises(ValidationError):
        edit_account(owner, row.pk, revision=2, **changes)
    assert snapshot() == before


def test_default_switch_and_required_replacement_preserve_card_order(owner):
    first = add(owner)
    second = add(owner, "Вторая")
    last = add(owner, "Третья")
    edit_account(owner, second.pk, revision=3, is_default=True)
    assert account_overview(owner).groups["debit"].accounts == (second, last, first)
    with pytest.raises(ValidationError):
        edit_account(owner, second.pk, revision=4, is_default=False, replacement_id=second.pk)
    edit_account(owner, second.pk, revision=4, is_default=False, replacement_id=first.pk)
    assert account_overview(owner).groups["debit"].accounts == (first, last, second)
    assert Account.objects.get(is_default=True) == first
    assert Budget.objects.get(owner=owner).revision == 5


def test_ownership_checked_for_reads_writes_and_replacements(owner):
    row = add(owner)
    other = create_user("ira_example")
    foreign = add(other)
    before = snapshot()
    with pytest.raises(Http404):
        edit_account(owner, row.pk, revision=1, is_default=False, replacement_id=foreign.pk)
    for action, changes in (
        (preview_account_edit, {"name": "Счёт"}),
        (edit_account, {"name": "Счёт"}),
        (preview_opening_correction, CORRECTION),
        (correct_opening, CORRECTION),
    ):
        with pytest.raises(Http404):
            action(owner, foreign.pk, revision=1, **changes)
        with pytest.raises(PermissionDenied):
            action(AnonymousUser(), row.pk, revision=1, **changes)
    assert snapshot() == before


def test_archived_target_and_replacement_are_unavailable(owner):
    row = add(owner)
    archived = add(owner, "Архив", 0)
    Account.objects.filter(pk=archived.pk).update(archived_at=timezone.now())
    with pytest.raises(Http404):
        edit_account(owner, archived.pk, revision=2, name="Новое")
    with pytest.raises(Http404):
        edit_account(owner, row.pk, revision=2, is_default=False, replacement_id=archived.pk)
    with pytest.raises(Http404):
        preview_opening_correction(owner, archived.pk, revision=2, **CORRECTION)


def test_headline_preview_is_read_only_and_bound_to_proposal(owner):
    row = add(owner)
    Account.objects.filter(pk=row.pk).update(include_in_budget=False)
    other = add(owner, "Запас", 10)
    change = {"include_in_total": False}
    before = snapshot()
    preview = preview_account_edit(owner, row.pk, revision=2, **change)
    assert (preview.before.total, preview.before.budget) == (50010, 50010)
    assert (preview.after.total, preview.after.budget) == (10, 50010)
    for target, fields in [
        (row, change | {"name": "Подмена"}),
        (other, change),
        (row, change | {"account_type": "savings"}),
    ]:
        with pytest.raises(ValidationError):
            edit_account(owner, target.pk, revision=2, confirmation=preview.token, **fields)
    with pytest.raises(ValidationError):
        correct_opening(owner, row.pk, revision=2, confirmation=preview.token, **CORRECTION)
    assert snapshot() == before
    edit_account(owner, row.pk, revision=2, confirmation=preview.token, **change)
    assert account_overview(owner).totals == preview.after
    assert Budget.objects.get(owner=owner).revision == 3
    assert row.movements.get().amount == 50000


def test_correction_updates_existing_movement_and_rejects_replay(owner):
    row = add(owner, include_in_total=False)
    opening = row.movements.get()
    before = snapshot()
    preview = preview_opening_correction(owner, row.pk, revision=1, **CORRECTION)
    assert snapshot() == before
    assert (preview.old_amount, preview.new_amount) == (50000, Decimal("55000.01"))
    assert (preview.old_date, preview.new_date) == (ORIGINAL, CORRECTION["opening_date"])
    assert preview.before.total == preview.after.total == 0
    assert preview.before.budget == 50000
    assert preview.after.budget == Decimal("55000.01")
    args = CORRECTION | {"revision": 1, "confirmation": preview.token}
    correct_opening(owner, row.pk, **args)
    row.refresh_from_db()
    updated = row.movements.get()
    assert updated.pk == opening.pk and updated.created_at == opening.created_at
    assert updated.effective_date == preview.new_date
    assert updated.amount == row.current_balance == preview.new_amount
    assert account_overview(owner).totals == preview.after
    assert Budget.objects.get(owner=owner).revision == 2
    after = snapshot()
    with pytest.raises(ValidationError):
        correct_opening(owner, row.pk, **args)
    assert snapshot() == after


@pytest.mark.parametrize("amount,day", [(0, ORIGINAL), (50000, date(2020, 3, 1))])
def test_change_only_amount_or_date(owner, amount, day):
    row = add(owner)
    change = {"revision": 1, "opening_amount": amount, "opening_date": day}
    preview = preview_opening_correction(owner, row.pk, **change)
    correct_opening(owner, row.pk, confirmation=preview.token, **change)
    row.refresh_from_db()
    assert row.current_balance == row.movements.get().amount == amount
    assert row.movements.get().effective_date == day


@pytest.mark.parametrize(
    "changes",
    [
        {"opening_amount": "-0.01"},
        {"opening_amount": "1.001"},
        {"opening_amount": "10000000000"},
        {"opening_date": date.max},
    ],
)
def test_invalid_correction_never_produces_preview(owner, changes):
    row = add(owner)
    with pytest.raises(ValidationError):
        preview_opening_correction(owner, row.pk, revision=1, **(CORRECTION | changes))


def test_confirmation_rejects_missing_token_tampering_and_stale_version(owner):
    row = add(owner)
    preview = preview_opening_correction(owner, row.pk, revision=1, **CORRECTION)
    args = CORRECTION | {"revision": 1, "confirmation": preview.token}
    before = snapshot()
    for change in (
        {"confirmation": None},
        {"confirmation": preview.token + "x"},
        {"opening_date": ORIGINAL},
        {"opening_amount": 10},
    ):
        with pytest.raises(ValidationError):
            correct_opening(owner, row.pk, **(args | change))
    assert snapshot() == before
    add(owner, "Запас")
    after = snapshot()
    for revision in (1, 2):
        with pytest.raises(ValidationError):
            correct_opening(owner, row.pk, **(args | {"revision": revision}))
    assert snapshot() == after


@pytest.mark.parametrize("opening", [True, False])
def test_preview_expires_when_budget_day_changes_without_revision(owner, monkeypatch, opening):
    row = add(owner)
    if opening:
        prepare, confirm, fields = preview_opening_correction, correct_opening, CORRECTION
    else:
        prepare, confirm, fields = preview_account_edit, edit_account, {"include_in_total": False}
    before = snapshot()
    monkeypatch.setattr(Budget, "local_date", lambda self: date(2026, 12, 31))
    preview = prepare(owner, row.pk, revision=1, **fields)
    monkeypatch.setattr(Budget, "local_date", lambda self: date(2027, 1, 1))
    with pytest.raises(ValidationError) as error:
        confirm(owner, row.pk, revision=1, confirmation=preview.token, **fields)
    assert "confirmation" in error.value.message_dict
    assert snapshot() == before


def test_no_change_leaves_revision_and_audit_fields_untouched(owner):
    row = add(owner)
    before = snapshot()
    edit_account(owner, row.pk, revision=1, name="  Моя   карта ", is_default=True)
    args = {"revision": 1, "opening_amount": "50000.00", "opening_date": ORIGINAL}
    preview = preview_opening_correction(owner, row.pk, **args)
    correct_opening(owner, row.pk, confirmation=preview.token, **args)
    assert snapshot() == before


@pytest.mark.parametrize("damage", ["missing", "drift", "changed"])
def test_correction_rechecks_opening_and_totals_after_preview(owner, damage):
    row = add(owner)
    preview = preview_opening_correction(owner, row.pk, revision=1, **CORRECTION)
    if damage == "missing":
        row.movements.all().delete()
    else:
        Account.objects.filter(pk=row.pk).update(current_balance=1)
        if damage == "changed":
            row.movements.all().update(amount=1)
    before = snapshot()
    with pytest.raises(ValidationError):
        correct_opening(owner, row.pk, revision=1, confirmation=preview.token, **CORRECTION)
    assert snapshot() == before


def test_correction_failure_after_writes_rolls_back_every_row(owner):
    row = add(owner)
    preview = preview_opening_correction(owner, row.pk, revision=1, **CORRECTION)
    before = snapshot()

    def interrupt(execute, sql, params, many, context):
        result = execute(sql, params, many, context)
        if sql.startswith('UPDATE "budgets_budget"'):
            raise RuntimeError("interrupted")
        return result

    with connection.execute_wrapper(interrupt), pytest.raises(RuntimeError, match="interrupted"):
        correct_opening(owner, row.pk, revision=1, confirmation=preview.token, **CORRECTION)
    assert snapshot() == before


@pytest.mark.parametrize("action", ["default", "opening"])
def test_competing_edits_cannot_overwrite_the_winner(owner, action):
    first = add(owner)
    second = add(owner, "Вторая")
    third = add(owner, "Третья")
    barrier = Barrier(2)

    def write(target):
        try:
            if action == "opening":
                change = CORRECTION | {"opening_amount": target.pk, "revision": 3}
                preview = preview_opening_correction(owner, first.pk, **change)
            barrier.wait(timeout=10)
            if action == "opening":
                correct_opening(owner, first.pk, confirmation=preview.token, **change)
            else:
                edit_account(owner, target.pk, revision=3, is_default=True)
            return target.pk
        except ValidationError as error:
            assert "revision" in error.message_dict
            return None
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, (second, third), timeout=20))
    assert results.count(None) == 1
    winner = next(pk for pk in results if pk is not None)
    assert Budget.objects.get(owner=owner).revision == 4
    if action == "opening":
        first.refresh_from_db()
        assert first.movements.get().amount == first.current_balance == winner
    else:
        assert Account.objects.get(is_default=True).pk == winner
