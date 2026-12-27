from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connections
from django.http import Http404
from django.utils import timezone

from access.services import create_user
from accounts.models import Account
from accounts.services import create_account, new_creation_key
from categories.models import ExpenseCategory, IncomeSource, SpendingType
from transactions.models import ExpenseLine, Submission
from transactions.reconciliation import post_reconciliation
from transactions.services import new_submission_key, post_expense, post_income, preview_expense
from transactions.transfers import post_transfer, preview_transfer

pytestmark = pytest.mark.django_db(transaction=True)

OPENING = date(2020, 1, 1)


def open_account(owner, name="Карта", revision=0, amount=800):
    return create_account(
        owner,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="01",
        opening_amount=amount,
        opening_date=OPENING,
        creation_key=new_creation_key(),
        revision=revision,
    )


@pytest.fixture
def owner():
    return create_user("posting_example")


@pytest.fixture
def account(owner):
    return open_account(owner)


def groceries(budget):
    return ExpenseCategory.objects.create(
        budget=budget,
        name="Продукты",
        color_id="01",
        icon_id="home-house",
        spending_type=SpendingType.EVERYDAY,
    )


def salary(budget):
    return IncomeSource.objects.create(
        budget=budget, name="Зарплата", icon_id="finance-wallet", color_id="01"
    )


def draft(account, **changes):
    return (
        dict(
            account_id=account.pk,
            amount=500,
            effective_date=account.budget.local_date(),
            effective_time=time(18),
            submission_key=new_submission_key(),
            revision=1,
        )
        | changes
    )


@pytest.fixture
def purchase(account):
    return draft(account, category_id=groceries(account.budget).pk)


def assert_state(account, balance=800, *, incomes=0, expenses=0):
    account.refresh_from_db()
    budget = account.budget
    assert account.current_balance == Decimal(balance)
    assert budget.revision == 1 + incomes + expenses
    assert account.movements.count() == 1 + incomes + expenses
    assert account.movements.filter(movement_type="income").count() == incomes
    assert account.movements.filter(movement_type="expense").count() == expenses
    assert ExpenseLine.objects.filter(movement__account=account).count() == expenses
    assert budget.submissions.count() == incomes + expenses


def test_post_exact_receipt_and_single_line_purchase(owner, account, purchase):
    source = salary(account.budget)
    income = draft(account, amount="1 000,01", income_source_id=source.pk, effective_date=OPENING)
    credit = post_income(owner, **income)
    credit.refresh_from_db()
    assert credit.income_source == source
    assert credit.amount == Decimal("1000.01")
    assert not credit.expense_lines.exists()
    assert_state(account, "1800.01", incomes=1)

    purchase.update(amount="1 799,99", revision=2, comment="Яблоки")
    debit = post_expense(owner, **purchase)
    debit.refresh_from_db()
    assert debit.amount == Decimal("-1799.99")
    assert debit.comment == "Яблоки"
    assert debit.income_source_id is None
    line = debit.expense_lines.get()
    assert line.category_id == purchase["category_id"]
    assert line.amount == -debit.amount
    for data, row in ((income, credit), (purchase, debit)):
        record = account.budget.submissions.get(key=data["submission_key"])
        assert record.result_id == row.pk
        assert record.action == row.movement_type
    assert_state(account, "0.02", incomes=1, expenses=1)


def test_confirm_overdraft_once_for_exact_draft(owner, account, purchase):
    purchase.update(amount=1000)
    preview = preview_expense(owner, **purchase)
    assert (preview.current_balance, preview.projected_balance) == (800, -200)
    assert preview.confirmation
    for changes in (
        {},
        {"confirmation": "forged"},
        {"confirmation": preview.confirmation, "amount": 1001},
    ):
        with pytest.raises(ValidationError):
            post_expense(owner, **(purchase | changes))
    assert_state(account)
    debit = post_expense(owner, **purchase, confirmation=preview.confirmation)
    assert post_expense(owner, **purchase, confirmation=preview.confirmation).pk == debit.pk
    assert_state(account, -200, expenses=1)


@pytest.mark.parametrize("amount", [100, 300])
def test_missing_income_commits_independently_and_invalidates_old_confirmation(
    owner, account, purchase, amount
):
    purchase.update(amount=1000, effective_date=account.budget.local_date() - timedelta(days=1))
    old = preview_expense(owner, **purchase)
    credit = post_income(
        owner,
        **draft(
            account,
            amount=amount,
            effective_date=purchase["effective_date"],
            effective_time=time(15, 30),
        ),
    )
    assert credit.effective_time == time(15, 30)
    assert credit.income_source_id is None
    assert not IncomeSource.objects.exists()
    with pytest.raises(ValidationError):
        post_expense(owner, **purchase, confirmation=old.confirmation)
    assert_state(account, 800 + amount, incomes=1)
    purchase.update(revision=2)
    updated = preview_expense(owner, **purchase)
    assert updated.current_balance == 800 + amount
    assert updated.projected_balance == amount - 200
    if amount == 100:
        assert updated.confirmation
        for token in (None, old.confirmation):
            with pytest.raises(ValidationError):
                post_expense(owner, **purchase, confirmation=token)
    else:
        assert updated.confirmation is None
    post_expense(owner, **purchase, confirmation=updated.confirmation)
    assert_state(account, amount - 200, incomes=1, expenses=1)


def test_backdated_purchase_checks_current_balance_only(owner, account, purchase):
    post_income(owner, **draft(account, amount=5000))
    purchase.update(
        amount=1000, revision=2, effective_date=account.budget.local_date() - timedelta(days=1)
    )
    preview = preview_expense(owner, **purchase)
    assert (preview.current_balance, preview.projected_balance) == (5800, 4800)
    assert preview.confirmation is None
    post_expense(owner, **purchase)
    assert_state(account, 4800, incomes=1, expenses=1)


@pytest.mark.parametrize("post", [post_income, post_expense])
def test_later_today_counts_immediately_and_only_same_key_replays(
    owner, account, post, monkeypatch
):
    # Already tomorrow in the budget's default Moscow timezone.
    monkeypatch.setattr(timezone, "now", lambda: datetime(2026, 1, 1, 22, tzinfo=UTC))
    data = draft(account, effective_date=date(2026, 1, 2), amount=300)
    if post == post_expense:
        data["category_id"] = groceries(account.budget).pk
    first = post(owner, **data)
    first.refresh_from_db()
    assert first.effective_time == time(18)
    assert first.effective_date == data["effective_date"]
    account.refresh_from_db()
    assert account.current_balance == (1100 if post == post_income else 500)
    second_data = data | dict(revision=2, submission_key=new_submission_key())
    second = post(owner, **second_data)
    assert second.pk != first.pk
    assert post(owner, **data).pk == first.pk
    assert post(owner, **second_data).pk == second.pk
    with pytest.raises(ValidationError):
        post(owner, **(data | dict(revision=3, comment="Другая запись")))
    if post == post_income:
        assert_state(account, 1400, incomes=2)
    else:
        assert_state(account, 200, expenses=2)


def test_key_cannot_change_action_or_resurrect_deleted_result(owner, account, purchase):
    receipt = draft(account, submission_key=purchase["submission_key"])
    credit = post_income(owner, **receipt)
    with pytest.raises(ValidationError):
        post_expense(owner, **(purchase | {"revision": 2}))
    credit.delete()
    Account.objects.filter(pk=account.pk).update(current_balance=800)
    with pytest.raises(ValidationError) as error:
        post_income(owner, **(receipt | {"revision": 2}))
    assert "submission_key" in error.value.message_dict
    assert account.movements.count() == account.budget.submissions.count() == 1


@pytest.mark.parametrize("post", [post_income, post_expense])
@pytest.mark.parametrize(
    "changes",
    [
        {"amount": 0},
        {"amount": -1},
        {"amount": "0.001"},
        {"amount": 0.1},
        {"amount": "10000000000"},
        {"effective_date": OPENING - timedelta(days=1)},
        {"effective_time": None},
        {"comment": None},
        {"submission_key": "invalid"},
        {"revision": True},
        {"revision": 0},
    ],
)
def test_invalid_input_is_atomic(owner, account, purchase, post, changes):
    data = purchase if post == post_expense else draft(account)
    with pytest.raises(ValidationError):
        post(owner, **(data | changes))
    assert_state(account)


@pytest.mark.parametrize("post", [post_income, post_expense])
def test_tomorrow_is_rejected(owner, account, purchase, post):
    data = purchase if post == post_expense else draft(account)
    data["effective_date"] += timedelta(days=1)
    with pytest.raises(ValidationError):
        post(owner, **data)
    assert_state(account)


def test_balance_overflow_is_atomic(owner, account):
    with pytest.raises(ValidationError):
        post_income(owner, **draft(account, amount="9999999999.99"))
    assert_state(account)


def test_stale_balance_cache_blocks_posting(owner, account, purchase):
    Account.objects.filter(pk=account.pk).update(current_balance=900)
    with pytest.raises(ValidationError):
        post_expense(owner, **purchase)
    assert_state(account, 900)


def test_future_income_cannot_mask_overdraft(owner, account, purchase):
    account.movements.create(
        movement_type="income",
        effective_date=account.budget.local_date() + timedelta(days=1),
        effective_time=time(10),
        amount=100,
    )
    Account.objects.filter(pk=account.pk).update(current_balance=900)
    for operation in (preview_expense, post_expense):
        with pytest.raises(ValidationError, match="историю"):
            operation(owner, **{**purchase, "amount": 850})
    assert not account.budget.submissions.exists()


def test_category_is_required(owner, account):
    with pytest.raises(ValidationError) as error:
        post_expense(owner, **draft(account, category_id=None))
    assert "category_id" in error.value.message_dict
    assert_state(account)


def test_foreign_references_cannot_be_used_or_previewed(owner, account, purchase):
    other = open_account(create_user("another_example"))
    category = groceries(other.budget)
    for action in (preview_expense, post_expense, post_income):
        data = draft(account) if action == post_income else purchase
        with pytest.raises(Http404):
            action(owner, **(data | {"account_id": other.pk}))
        foreign = (
            {"income_source_id": salary(other.budget).pk}
            if action == post_income
            else {"category_id": category.pk}
        )
        with pytest.raises(Http404):
            action(owner, **(data | foreign))
    assert_state(account)
    assert_state(other)


def test_archived_references_are_unavailable(owner):
    account = open_account(owner, amount=0)
    purchase = draft(account, category_id=groceries(account.budget).pk)
    source = salary(account.budget)
    IncomeSource.objects.filter(pk=source.pk).update(archived_at=timezone.now())
    ExpenseCategory.objects.filter(pk=purchase["category_id"]).update(
        archived_at=timezone.now(), archive_batch=uuid4()
    )
    with pytest.raises(Http404):
        post_income(owner, **draft(account, income_source_id=source.pk))
    with pytest.raises(Http404):
        post_expense(owner, **purchase)
    Account.objects.filter(pk=account.pk).update(archived_at=timezone.now(), is_default=False)
    with pytest.raises(Http404):
        post_income(owner, **draft(account))
    assert_state(account, balance=0)


def test_anonymous_and_deactivated_users_cannot_post_or_preview(owner, account, purchase):
    User.objects.filter(pk=owner.pk).update(is_active=False)
    for user in (AnonymousUser(), owner):
        for action in (preview_expense, post_expense, post_income):
            with pytest.raises(PermissionDenied):
                action(user, **(draft(account) if action == post_income else purchase))
    assert_state(account)


def test_failure_after_submission_insert_rolls_back_everything(
    owner, account, purchase, monkeypatch
):
    save = Submission.save

    def fail_after_save(self, *args, **kwargs):
        save(self, *args, **kwargs)
        raise RuntimeError("simulated failure")

    with monkeypatch.context() as patch:
        patch.setattr(Submission, "save", fail_after_save)
        with pytest.raises(RuntimeError, match="simulated failure"):
            post_expense(owner, **purchase)
    assert_state(account)
    post_expense(owner, **purchase)
    assert_state(account, 300, expenses=1)


@pytest.mark.parametrize("same_key", [True, False])
def test_racing_purchases_serialize_at_budget_revision(owner, account, purchase, same_key):
    start = Barrier(2, timeout=10)

    def submit(data):
        try:
            start.wait()
            return post_expense(owner, **data).pk
        except ValidationError as error:
            assert "revision" in error.message_dict
            return None
        finally:
            connections.close_all()

    second = purchase if same_key else purchase | {"submission_key": new_submission_key()}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, [purchase, second]))
    movement = account.movements.get(movement_type="expense")
    assert results.count(movement.pk) == (2 if same_key else 1)
    assert_state(account, 300, expenses=1)


def test_same_submission_key_is_independent_across_budgets(owner):
    key = new_submission_key()
    transfers = []
    for user in (owner, create_user("posting_second")):
        source = open_account(user)
        destination = open_account(user, "Второй", revision=1)
        data = draft(source, revision=2, submission_key=key)
        data["source_id"] = data.pop("account_id")
        transfer = post_transfer(user, destination_id=destination.pk, **data)
        transfers.append(transfer.pk)
        assert transfer.outgoing.account_id == source.pk
        assert transfer.incoming.account_id == destination.pk
        assert source.budget.submissions.get(key=key).result_id == transfer.pk
    assert len(set(transfers)) == 2


def race_income(owner, income, other_action, other_draft):
    start = Barrier(2, timeout=10)

    def submit(action, data):
        try:
            start.wait()
            return action(owner, **data).pk
        except ValidationError as error:
            assert "submission_key" in error.message_dict
            return None
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        receipt = pool.submit(submit, post_income, income)
        other = pool.submit(submit, other_action, other_draft)
    return receipt.result(), other.result()


def test_income_and_reconciliation_racing_with_one_key_only_post_once(owner, account):
    income = draft(account)
    review = dict(
        account_id=account.pk,
        observed_balance=300,
        adjust=True,
        submission_key=income["submission_key"],
        revision=1,
    )
    results = race_income(owner, income, post_reconciliation, review)
    account.refresh_from_db()
    saved = account.budget.submissions.get()
    assert account.budget.revision == 2
    assert account.movements.count() == 2
    if saved.action == "income":
        assert results == (saved.result_id, None)
        assert account.current_balance == 1300
        assert not account.reconciliations.exists()
    else:
        assert saved.action == "reconciliation"
        assert results == (None, saved.result_id)
        assert account.current_balance == 300
        assert account.reconciliations.get().adjustment.amount == -500


def test_income_and_transfer_racing_with_one_key_only_post_once(owner, account):
    destination = open_account(owner, "Второй", revision=1)
    income = draft(account, revision=2)
    transfer = income.copy()
    transfer["source_id"] = transfer.pop("account_id")
    transfer["destination_id"] = destination.pk
    results = race_income(owner, income, post_transfer, transfer)
    account.refresh_from_db()
    destination.refresh_from_db()
    saved = account.budget.submissions.get()
    assert account.budget.revision == 3
    if saved.action == "income":
        assert results == (saved.result_id, None)
        assert (account.current_balance, destination.current_balance) == (1300, 800)
    else:
        assert saved.action == "transfer"
        assert results == (None, saved.result_id)
        assert (account.current_balance, destination.current_balance) == (300, 1300)


def test_backdated_transfer_uses_current_balances_after_income_and_expense(owner, account):
    recipient = open_account(owner, "Второй", revision=1)
    post_income(owner, **draft(account, revision=2))
    post_expense(owner, **draft(recipient, category_id=groceries(account.budget).pk, revision=3))
    data = dict(
        source_id=account.pk,
        destination_id=recipient.pk,
        amount=1000,
        fee=50,
        effective_date=OPENING,
        effective_time=time(10),
        revision=4,
        submission_key=new_submission_key(),
    )
    preview = preview_transfer(owner, **data)
    # The historical debit exceeds the opening balance, but today's balance covers it.
    assert preview.confirmation is None
    assert (preview.source.current_balance, preview.source.projected_balance) == (1300, 250)
    assert (preview.destination.current_balance, preview.destination.projected_balance) == (
        300,
        1300,
    )
    post_transfer(owner, **data)
    account.refresh_from_db()
    recipient.refresh_from_db()
    assert (account.current_balance, recipient.current_balance) == (250, 1300)
