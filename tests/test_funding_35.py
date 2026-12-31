"""US-03 and US-08. One budget, dated availability and explicit purchase coverage."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from threading import Barrier
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ValidationError
from django.db import connections
from django.urls import reverse

from access.services import create_user
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from envelopes import funding
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.services import post_expense, post_income, preview_expense
from transactions.transfers import post_transfer

pytestmark = pytest.mark.django_db(transaction=True)
DAY = date(2024, 4, 10)


@pytest.fixture
def owner():
    return create_user("assignment_example")


def revision(user):
    user.budget.refresh_from_db()
    return user.budget.revision


def account(user, amount, kind="debit"):
    return create_account(
        user,
        name="Карта" if kind == "debit" else "Накопительный",
        account_type=kind,
        icon_id="finance-card",
        color_id="18",
        opening_amount=amount,
        opening_date=DAY,
        creation_key=new_creation_key(),
        revision=revision(user),
    )


def envelope(user, name="Продукты"):
    return create_envelope(
        user,
        revision=revision(user),
        draft=EnvelopeDraft(
            name=name, envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )


def draft(user, amount, hour):
    return dict(
        amount=amount,
        effective_date=DAY,
        effective_time=time(hour),
        submission_key=uuid4(),
        revision=revision(user),
    )


def reporting_start(budget, hour):
    instant = datetime.combine(DAY, time(hour), ZoneInfo(budget.timezone))
    budget.refresh_from_db()
    budget.created_at = instant - timedelta(days=1)
    budget.free_funds_start_date = DAY
    budget.free_funds_started_at = instant
    budget.free_funds_start_revision = budget.revision
    budget.save()
    return instant.astimezone(UTC)


def test_midday_boundary_and_correction_before_activation(owner, client, allocate):
    card = account(owner, 21500)
    budget = owner.budget
    category = budget.expense_categories.create(
        name="Продукты", color_id="18", icon_id="home-house", spending_type=SpendingType.EVERYDAY
    )
    expense = post_expense(
        owner, account_id=card.pk, category_id=category.pk, **draft(owner, 1500, 9)
    )
    vacation = envelope(owner, "Отпуск")
    allocate(vacation, 20000, day=DAY, at=time(10))
    start = reporting_start(budget, 12)
    before = start - timedelta(microseconds=1)
    later = start + timedelta(hours=1)
    post_income(owner, account_id=card.pk, **draft(owner, 500, 13))
    assert funding.free_funds_at(budget, before) is None
    assert funding.free_funds_at(budget, start) == 0
    assert funding.free_funds_at(budget, later) == 500
    with pytest.raises(ValueError):
        funding.free_funds_at(budget, start.replace(tzinfo=None))

    client.force_login(owner)
    url = reverse("transaction_detail", args=[expense.pk])
    data = dict(
        action="edit",
        revision=revision(owner),
        account_id=card.pk,
        category_id=category.pk,
        amount="1200",
        effective_date=DAY.isoformat(),
        effective_time="09:00",
    )
    data["confirmation"] = client.post(url, data).json()["confirmation"]
    assert client.post(url, data).json()["saved"]
    budget.refresh_from_db()
    assert budget.free_funds_started_at == start
    assert funding.free_funds_at(budget, before) is None
    assert funding.free_funds_at(budget, start) == 300
    assert funding.free_funds_at(budget, later) == funding.free_funds(budget) == 800
    assert funding.balance(vacation) == 20000
    assert card.movements.count() == 3 and budget.funding_events.count() == 1


def test_order_by_financial_time_then_revision_and_tied_purchase_entries(owner, allocate):
    card = account(owner, 1000)
    groceries = envelope(owner)
    midnight = reporting_start(owner.budget, 0)
    # The 11:00 assignment was recorded first. The linked top-up and debit share a revision.
    allocate(groceries, 200, day=DAY, at=time(11))
    post_expense(
        owner, account_id=card.pk, envelope_id=groceries.pk, use_free=True, **draft(owner, 500, 10)
    )
    allocate(groceries, 50, day=DAY, at=time(10))
    month = funding.read_month(groceries, DAY.replace(day=1))
    assert [row.amount for row in month.movements] == [200, 50, -500, 300]
    assert month.spent == 500
    assert funding.free_funds_at(owner.budget, midnight) == 1000
    # At 10:00 the negative envelope does not create free money.
    assert funding.free_funds_at(owner.budget, midnight + timedelta(hours=10)) == 500
    assert funding.free_funds_at(owner.budget, midnight + timedelta(hours=11)) == 450
    assert funding.free_funds(owner.budget) == 450


def test_overdraft_and_gap_block_new_allocations_independently(owner):
    card = account(owner, 0)
    groceries = envelope(owner)
    budget = owner.budget
    purchase = dict(account_id=card.pk, envelope_id=groceries.pk, defer_coverage=True)
    first = purchase | draft(owner, 100, 10)
    token = preview_expense(owner, **first).confirmation
    post_expense(owner, **first, confirmation=token)
    state = funding.position(budget)
    assert (state.cash, state.assigned, state.free, state.gap) == (-100, 0, 0, 100)
    assert state.blocked and state.overdraft == card
    savings = account(owner, 5100, "savings")
    state = funding.position(budget)
    assert (state.cash, state.assigned, state.free, state.gap) == (5000, 0, 5000, 0)
    assert state.blocked and state.overdraft == card
    second = dict(account_id=savings.pk, envelope_id=groceries.pk, **draft(owner, 50, 11))
    preview = preview_expense(owner, **second, use_free=True)
    assert preview.funding["blocked"] and not preview.funding["can_save"]
    with pytest.raises(ValidationError):
        post_expense(owner, **second, use_free=True)
    post_expense(owner, **second, defer_coverage=True)
    assert funding.balance(groceries) == -150
    post_transfer(owner, source_id=savings.pk, destination_id=card.pk, **draft(owner, 100, 12))
    state = funding.position(budget)
    assert not state.blocked and state.free == 4950
    assert funding.balance(groceries) == -150


@pytest.mark.parametrize("same_choice", [True, False])
def test_concurrent_purchase_retries_post_one_debit_and_one_coverage_choice(owner, same_choice):
    card = account(owner, 2000)
    groceries = envelope(owner)
    purchase = dict(account_id=card.pk, envelope_id=groceries.pk, **draft(owner, 1500, 12))
    barrier = Barrier(2, timeout=10)

    def submit(later):
        try:
            barrier.wait()
            return post_expense(owner, **purchase, defer_coverage=later, use_free=not later).pk
        except ValidationError as error:
            assert "submission_key" in error.message_dict
            return None
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, [True, same_choice]))
    expense = card.movements.get(movement_type="expense")
    line = expense.expense_lines.get()
    assert results.count(expense.pk) == (2 if same_choice else 1)
    assert owner.budget.submissions.count() == 1
    assert owner.budget.transaction_revisions.filter(operation_kind="expense").count() == 1
    assert line.funding_events.count() == (1 if line.deferred else 2)
    assert funding.balance(groceries) == (-1500 if line.deferred else 0)
    assert funding.position(owner.budget).cash == 500
