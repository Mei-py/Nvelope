from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time
from decimal import Decimal
from io import StringIO
from threading import Barrier
from uuid import uuid4

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.db import connections
from django.http import Http404
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement, Reconciliation
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.models import SpendingType
from transactions.home import home_summary
from transactions.models import ExpenseLine, Submission
from transactions.reconciliation import post_reconciliation, preview_reconciliation
from transactions.services import post_expense, post_income

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner():
    return create_user("reconcile_service_example")


def create_card(user, amount=45000):
    return create_account(
        user,
        name="Основной",
        account_type="debit",
        icon_id="finance-card",
        color_id="01",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=0,
    )


@pytest.fixture
def card(owner):
    return create_card(owner)


@pytest.fixture
def draft(card):
    return dict(account_id=card.pk, observed_balance="44 500,00", revision=1)


def assert_unchanged(card, balance=45000):
    card.refresh_from_db()
    assert card.current_balance == balance
    assert card.budget.revision == 1
    assert not card.reconciliations.exists()
    assert not card.budget.submissions.exists()
    assert not card.movements.filter(movement_type="adjustment").exists()


def purchase(owner, card, amount):
    category = card.budget.expense_categories.create(
        name="Продукты", icon_id="home-house", color_id="01", spending_type=SpendingType.EVERYDAY
    )
    return post_expense(
        owner,
        account_id=card.pk,
        amount=amount,
        category_id=category.pk,
        submission_key=uuid4(),
        revision=1,
        effective_date=date(2024, 4, 10),
        effective_time=time(10, 30),
    )


@pytest.mark.parametrize("spent", [300, 500])
def test_missing_purchase_invalidates_stale_adjustment_and_only_remainder_is_posted(
    owner, card, draft, spent
):
    before = preview_reconciliation(owner, **draft)
    assert (before.recorded_balance, before.observed_balance, before.difference) == (
        45000,
        44500,
        -500,
    )
    assert_unchanged(card)
    purchase(owner, card, spent)
    key = uuid4()
    with pytest.raises(ValidationError) as error:
        post_reconciliation(owner, **draft, submission_key=key, adjust=True)
    assert "revision" in error.value.message_dict
    with pytest.raises(ValidationError) as error:
        preview_reconciliation(owner, **draft)
    assert "revision" in error.value.message_dict
    card.refresh_from_db()
    assert card.current_balance == 45000 - spent
    assert not card.reconciliations.exists()
    assert not Submission.objects.filter(key=key).exists()
    draft["revision"] = 2
    after = preview_reconciliation(owner, **draft)
    assert after.difference == spent - 500
    check = post_reconciliation(owner, **draft, submission_key=key, adjust=spent != 500)
    assert check.recorded_balance == 45000 - spent
    assert check.observed_balance == 44500
    assert (check.adjustment.amount if check.adjustment else None) == (
        -200 if spent == 300 else None
    )
    card.refresh_from_db()
    assert card.current_balance == 44500
    assert card.budget.revision == 3
    assert card.movements.count() == (3 if spent == 300 else 2)
    assert ExpenseLine.objects.get().amount == spent
    assert call_command("verify_balances", stdout=StringIO()) == "checked=1 mismatches=0"


@pytest.mark.parametrize("observed", [Decimal("45000.01"), Decimal("-0.01"), Decimal("0")])
def test_adjustment_uses_local_confirmation_day_and_only_changes_account_balance(
    owner, card, draft, observed, monkeypatch
):
    now = datetime(2025, 12, 31, 16, 5, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: now)
    Budget.objects.filter(owner=owner).update(timezone="Asia/Tokyo")
    draft["observed_balance"] = observed
    assert preview_reconciliation(owner, **draft).difference == observed - 45000
    assert_unchanged(card)
    check = post_reconciliation(
        owner, **draft, submission_key=uuid4(), adjust=True, comment="Сверка"
    )
    check.refresh_from_db()
    assert check.confirmed_at == now
    row = check.adjustment
    assert row.movement_type == "adjustment"
    assert row.account_id == card.pk
    assert row.amount == observed - 45000
    assert row.comment == "Сверка"
    assert row.effective_date == date(2026, 1, 1)
    assert row.effective_time == time(1, 5)
    assert not ExpenseLine.objects.exists()
    card.refresh_from_db()
    assert card.current_balance == observed
    assert card.budget.revision == 2
    summary = home_summary(card.budget, row.effective_date, row.effective_date)
    assert summary["total"] == observed
    assert summary["income"] == summary["spending"] == 0


def test_repeated_match_confirmation_and_lost_response_after_later_adjustment(owner, card, draft):
    match = draft | {"observed_balance": 45000, "submission_key": uuid4()}
    first = post_reconciliation(owner, **match)
    assert first.adjustment_id is None
    assert card.movements.count() == 1
    again = post_reconciliation(owner, **(match | {"revision": 2, "submission_key": uuid4()}))
    assert again.pk != first.pk
    adjustment = draft | {"revision": 3, "adjust": True, "submission_key": uuid4()}
    saved = post_reconciliation(owner, **adjustment)
    assert post_reconciliation(owner, **match).pk == first.pk
    assert post_reconciliation(owner, **(adjustment | {"observed_balance": 44500})).pk == saved.pk
    for changed in ({"observed_balance": 44600}, {"comment": "Другой комментарий"}):
        with pytest.raises(ValidationError) as error:
            post_reconciliation(owner, **(adjustment | changed))
        assert "submission_key" in error.value.message_dict
    card.refresh_from_db()
    assert card.current_balance == 44500
    assert card.budget.revision == 4
    assert card.movements.count() == 2
    assert card.reconciliations.count() == card.budget.submissions.count() == 3
    result = Submission.objects.get(key=adjustment["submission_key"])
    assert result.action == "reconciliation"
    assert result.result_id == saved.pk


@pytest.mark.parametrize("missing", [True, False])
def test_retry_cannot_recreate_missing_result_or_return_another_owners_check(
    owner, card, draft, missing
):
    key = uuid4()
    original = post_reconciliation(owner, **draft, submission_key=key, adjust=True)
    if missing:
        original.delete()
    else:
        other = create_user("other_reconcile_example")
        clone = draft | {"account_id": create_card(other).pk}
        foreign = post_reconciliation(other, **clone, submission_key=key, adjust=True)
        Submission.objects.filter(budget=card.budget, key=key).update(result_id=foreign.pk)
    with pytest.raises(ValidationError):
        post_reconciliation(owner, **draft, submission_key=key, adjust=True)
    card.refresh_from_db()
    assert card.budget.revision == 2
    assert card.movements.count() == 2
    assert card.current_balance == 44500


@pytest.mark.parametrize(
    "value", [None, True, 0.1, "0.001", Decimal("NaN"), "10000000000", "-9999999999.99"]
)
def test_invalid_observed_balance_or_unrepresentable_difference(owner, card, draft, value):
    draft["observed_balance"] = value
    with pytest.raises(ValidationError):
        preview_reconciliation(owner, **draft)
    with pytest.raises(ValidationError):
        post_reconciliation(owner, **draft, submission_key=uuid4(), adjust=True)
    assert_unchanged(card)


@pytest.mark.parametrize(
    "changes",
    [
        {"adjust": False},
        {"adjust": 1},
        {"adjust": "false"},
        {"observed_balance": 45000},
        {"observed_balance": 45000, "adjust": False, "comment": "Нет корректировки"},
        {"comment": "x" * 1001},
        {"comment": "\x00"},
        {"submission_key": "invalid"},
        {"revision": True},
    ],
)
def test_wrong_confirmation_or_invalid_request_does_not_write(owner, card, draft, changes):
    data = draft | {"adjust": True, "submission_key": uuid4()} | changes
    with pytest.raises(ValidationError):
        post_reconciliation(owner, **data)
    assert_unchanged(card)


def test_foreign_archived_and_inactive_access_blocked_for_preview_and_post(owner):
    card = create_card(owner, amount=0)
    draft = dict(account_id=card.pk, observed_balance="44 500,00", revision=1)
    foreign = create_card(create_user("outside_reconcile_example"))
    for action, extra in (
        (preview_reconciliation, {}),
        (post_reconciliation, {"adjust": True, "submission_key": uuid4()}),
    ):
        with pytest.raises(Http404):
            action(owner, **(draft | extra | {"account_id": foreign.pk}))
        with pytest.raises(PermissionDenied):
            action(AnonymousUser(), **draft, **extra)
    Account.objects.filter(pk=card.pk).update(is_default=False, archived_at=timezone.now())
    with pytest.raises(Http404):
        preview_reconciliation(owner, **draft)
    with pytest.raises(Http404):
        post_reconciliation(owner, **draft, submission_key=uuid4(), adjust=True)
    User.objects.filter(pk=owner.pk).update(is_active=False)
    with pytest.raises(PermissionDenied):
        preview_reconciliation(owner, **draft)
    with pytest.raises(PermissionDenied):
        post_reconciliation(owner, **draft, submission_key=uuid4(), adjust=True)
    assert_unchanged(card, balance=0)
    assert_unchanged(foreign)


def test_preview_rejects_an_expense_saved_between_balance_and_journal_reads(
    owner, card, draft, monkeypatch
):
    from transactions import reconciliation

    original = reconciliation.project_balance

    def save_purchase_first(*args, **kwargs):
        monkeypatch.setattr(reconciliation, "project_balance", original)
        purchase(owner, card, 500)
        return original(*args, **kwargs)

    monkeypatch.setattr(reconciliation, "project_balance", save_purchase_first)
    with pytest.raises(ValidationError) as error:
        preview_reconciliation(owner, **draft)
    assert "revision" in error.value.message_dict
    card.refresh_from_db()
    assert card.current_balance == 44500
    assert not card.reconciliations.exists()


def test_retry_after_income_returns_original_adjustment_without_resetting_balance(
    owner, card, draft
):
    data = draft | {"submission_key": uuid4(), "adjust": True}
    original = post_reconciliation(owner, **data)
    post_income(
        owner,
        account_id=card.pk,
        amount=100,
        effective_date=card.budget.local_date(),
        effective_time=time(12),
        revision=2,
        submission_key=uuid4(),
    )
    retry = post_reconciliation(owner, **data)
    assert retry.pk == original.pk
    assert retry.observed_balance == 44500
    card.refresh_from_db()
    assert card.current_balance == 44600
    assert card.budget.revision == 3
    assert card.movements.count() == 3
    assert card.reconciliations.count() == 1


def test_signed_zero_retry_is_the_same_adjustment(owner, card, draft):
    data = draft | {"submission_key": uuid4(), "observed_balance": "-0,00", "adjust": True}
    original = post_reconciliation(owner, **data)
    assert post_reconciliation(owner, **(data | {"observed_balance": 0})).pk == original.pk
    assert card.movements.count() == 2


def test_damaged_journal_blocks_preview_and_post(owner, card, draft):
    AccountMovement.objects.filter(account=card).update(amount=10)
    with pytest.raises(ValidationError):
        preview_reconciliation(owner, **draft)
    with pytest.raises(ValidationError):
        post_reconciliation(owner, **draft, submission_key=uuid4(), adjust=True)
    assert_unchanged(card)


def test_submission_failure_rolls_back_check_movement_revision_and_balance(
    owner, card, draft, monkeypatch
):
    data = draft | {"adjust": True, "submission_key": uuid4()}
    save = Submission.save

    def interrupt(self, *args, **kwargs):
        save(self, *args, **kwargs)
        raise RuntimeError("interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(Submission, "save", interrupt)
        with pytest.raises(RuntimeError, match="interrupted"):
            post_reconciliation(owner, **data)
    assert_unchanged(card)
    post_reconciliation(owner, **data)
    assert card.movements.count() == 2


@pytest.mark.parametrize("same_key", [True, False])
def test_concurrent_adjustments_change_balance_once(owner, card, draft, same_key):
    start = Barrier(2, timeout=10)

    def submit(key):
        try:
            start.wait()
            return post_reconciliation(owner, **draft, adjust=True, submission_key=key).pk
        except ValidationError as error:
            assert "revision" in error.message_dict
            return None
        finally:
            connections.close_all()

    key = uuid4()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, [key, key if same_key else uuid4()]))
    assert results.count(Reconciliation.objects.get().pk) == (2 if same_key else 1)
    card.refresh_from_db()
    assert card.current_balance == 44500
    assert card.budget.revision == 2
    assert card.movements.count() == 2
    assert Submission.objects.count() == 1
