from datetime import date, datetime, time
from decimal import Decimal
from io import StringIO
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement, MovementType, Reconciliation
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from transactions.home import home_summary
from transactions.models import ExpenseLine, Submission, SubmissionAction
from transactions.services import post_expense

pytestmark = pytest.mark.django_db

DAY = date(2024, 4, 10)
STAMP = {"effective_date": DAY, "effective_time": time(0, 5)}
CONFIRMED = datetime(2024, 4, 10, 0, 10, 37, tzinfo=ZoneInfo("Europe/Moscow"))


def create_card(owner, name="Основной", revision=0, amount=45000):
    return create_account(
        owner,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="01",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=revision,
    )


@pytest.fixture
def card():
    return create_card(create_user("reconciliation_example"))


def adjustment(card, amount=-500):
    return card.movements.create(
        movement_type=MovementType.ADJUSTMENT, amount=amount, comment="Сверка", **STAMP
    )


def confirm(card, observed=44500, movement=None):
    return Reconciliation.objects.create(
        account=card,
        confirmed_at=CONFIRMED,
        recorded_balance=45000,
        observed_balance=observed,
        adjustment=movement,
    )


def verify():
    return call_command("verify_balances", stdout=StringIO())


def test_missing_purchase_then_matching_balance_never_debits_twice(card):
    category = card.budget.expense_categories.create(
        name="Продукты", icon_id="home-house", color_id="01", spending_type=SpendingType.EVERYDAY
    )
    post_expense(
        card.budget.owner,
        account_id=card.pk,
        amount=500,
        category_id=category.pk,
        submission_key=uuid4(),
        revision=1,
        **STAMP,
    )
    card.refresh_from_db()
    assert card.current_balance == 44500
    match = card.reconciliations.create(recorded_balance=44500, observed_balance=44500)
    match.refresh_from_db()
    assert match.adjustment_id is None
    assert timezone.is_aware(match.confirmed_at)
    card.refresh_from_db()
    assert card.current_balance == 44500
    assert list(card.movements.order_by("pk").values_list("amount", flat=True)) == [45000, -500]
    assert ExpenseLine.objects.get().amount == 500
    assert verify() == "checked=1 mismatches=0"


@pytest.mark.parametrize("delta", [Decimal("-500.01"), Decimal("0.01")])
def test_adjustment_changes_journal_but_not_income_or_spending(card, delta):
    row = adjustment(card, delta)
    observed = 45000 + delta
    check = confirm(card, observed, row)
    # Model tests prepare the balance snapshot that the posting service will persist.
    Account.objects.filter(pk=card.pk).update(current_balance=observed)
    check.refresh_from_db()
    assert check.adjustment.amount == check.observed_balance - check.recorded_balance
    assert check.adjustment.comment == "Сверка"
    assert check.confirmed_at == CONFIRMED
    assert verify() == "checked=1 mismatches=0"
    summary = home_summary(card.budget, DAY.replace(day=1), DAY)
    assert summary["total"] == observed
    assert summary["income"] == summary["spending"] == 0
    assert not ExpenseLine.objects.exists()
    with pytest.raises(ProtectedError):
        row.delete()


def test_confirmation_has_its_own_result_and_shares_the_submission_key_space(card):
    match = confirm(card, 45000)
    saved = Submission.objects.create(
        budget=card.budget,
        action=SubmissionAction.RECONCILIATION,
        key=uuid4(),
        digest="a" * 64,
        result_id=match.pk,
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        Submission.objects.create(
            budget=card.budget, action="expense", key=saved.key, digest="b" * 64, result_id=1
        )
    assert Submission.objects.get(action="reconciliation").result_id == match.pk


@pytest.mark.parametrize("changes", [{"amount": 0}, {"effective_time": None}, {"source": True}])
def test_adjustment_requires_nonzero_amount_time_and_no_source(card, changes):
    if "source" in changes:
        changes = {
            "income_source": card.budget.income_sources.create(
                name="Премия", icon_id="finance-card", color_id="01"
            )
        }
    row = adjustment(card)
    for field, value in changes.items():
        setattr(row, field, value)
    with pytest.raises(ValidationError):
        row.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        AccountMovement.objects.filter(pk=row.pk).update(**changes)


def test_adjustment_cannot_have_a_purchase_line(card):
    category = card.budget.expense_categories.create(
        name="Продукты", icon_id="home-house", color_id="01", spending_type=SpendingType.EVERYDAY
    )
    with pytest.raises(ValidationError):
        ExpenseLine.objects.create(movement=adjustment(card), category=category, amount=500)


def test_adjustment_required_exactly_for_discrepancies_and_cannot_be_reused(card):
    row = adjustment(card)
    with pytest.raises(ValidationError):
        confirm(card, 45000, row)
    with pytest.raises(ValidationError):
        confirm(card)
    match = confirm(card, 45000)
    check = confirm(card, 44500, row)
    for obj, changes in (
        (match, {"observed_balance": 44500}),
        (check, {"observed_balance": 45000}),
        (match, {"observed_balance": 44500, "adjustment": row}),
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            Reconciliation.objects.filter(pk=obj.pk).update(**changes)


@pytest.mark.parametrize("foreign", [False, True])
def test_adjustment_must_belong_to_reviewed_account(card, foreign):
    other = (
        create_card(create_user("foreign_reconciliation_example"))
        if foreign
        else create_card(card.budget.owner, "Запасной", revision=1)
    )
    with pytest.raises(ValidationError):
        confirm(card, movement=adjustment(other))


def test_archived_account_cannot_be_reconciled():
    card = create_card(create_user("archived_example"), amount=0)
    Account.objects.filter(pk=card.pk).update(archived_at=timezone.now(), is_default=False)
    with pytest.raises(ValidationError):
        Reconciliation.objects.create(
            account=card, confirmed_at=CONFIRMED, recorded_balance=0, observed_balance=0
        )


def test_cannot_save_half_of_a_replacement(card):
    check = confirm(card, movement=adjustment(card))
    check.observed_balance = 44800
    check.adjustment = adjustment(card, -200)
    with pytest.raises(ValidationError):
        check.save(update_fields=["observed_balance"])
    check.refresh_from_db()
    assert check.observed_balance == 44500
    assert check.adjustment.amount == -500


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": 500},
        {"amount": -499},
        {"movement_type": "income", "amount": 500},
        {"effective_date": date(2024, 4, 9)},
    ],
)
def test_reconciliation_checks_persisted_adjustment_not_cached_values(card, changes):
    row = adjustment(card)
    AccountMovement.objects.filter(pk=row.pk).update(**changes)
    with pytest.raises(ValidationError):
        confirm(card, observed=45500 if "movement_type" in changes else 44500, movement=row)


@pytest.mark.parametrize("corruption", ["orphan", "amount", "account", "kind"])
def test_verify_balances_detects_broken_links_even_when_journal_totals_match(card, corruption):
    row = adjustment(card, 500)
    Account.objects.filter(pk=card.pk).update(current_balance=45500)
    check = confirm(card, 45500, row)
    assert verify() == "checked=1 mismatches=0"
    query = Reconciliation.objects.filter(pk=check.pk)
    if corruption == "orphan":
        check.delete()
    elif corruption == "amount":
        query.update(observed_balance=45501)
    elif corruption == "account":
        query.update(account=create_card(card.budget.owner, "Запасной", revision=1))
    else:
        AccountMovement.objects.filter(pk=row.pk).update(movement_type="income")
    with pytest.raises(CommandError, match=r"mismatches=[1-9]"):
        verify()
