from datetime import datetime, time, timedelta
from io import StringIO
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor
from migration_helpers import PR19, STAMP, legacy_funded_budget

from access.services import create_user
from accounts.models import Account, AccountMovement
from budgets.models import Budget
from budgets.selectors import get_budget
from budgets.transactions import budget_transaction
from categories.models import LegacyCategoryMap
from envelopes.funding import free_funds_at, position
from envelopes.models import Envelope, EnvelopeEntry, FundingEvent
from transactions.models import ExpenseLine, TransactionRevision
from transactions.services import post_income

pytestmark = pytest.mark.django_db


def activate(budget, revision=None):
    options = {} if revision is None else {"apply": revision}
    return call_command("activate_funding", budget=budget.pk, stdout=StringIO(), **options)


def financial_rows():
    return {
        model: list(model.objects.order_by("pk").values())
        for model in (
            Account,
            AccountMovement,
            ExpenseLine,
            FundingEvent,
            EnvelopeEntry,
            TransactionRevision,
        )
    }


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("excluded", [40000, 0, -100])
def test_activation_rehearsal_preserves_postings_and_sets_one_boundary(excluded, monkeypatch):
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    try:
        old = MigrationExecutor(connection).migrate(PR19).apps
        legacy, card, *_ = legacy_funded_budget(old, excluded)
    finally:
        MigrationExecutor(connection).migrate(latest)
    budget = Budget.objects.get(pk=legacy.pk)
    baseline = financial_rows()
    switch = datetime.combine(STAMP["effective_date"], time(13), tzinfo=ZoneInfo(budget.timezone))
    with pytest.raises(PermissionDenied):
        get_budget(budget.owner)
    with pytest.raises(PermissionDenied), budget_transaction(budget.owner, conflicts={}):
        pytest.fail("Inactive budget permitted writes.")
    assert activate(budget) == "Ready revision=6 comparison=ok"
    with pytest.raises(CommandError, match="Stale"):
        activate(budget, 5)
    budget.refresh_from_db()
    assert budget.revision == 6 and budget.free_funds_started_at is None
    with monkeypatch.context() as patch:
        patch.setattr("django.utils.timezone.now", lambda: switch)
        assert activate(budget, 6) == "Activated revision=7 comparison=ok"
    assert activate(budget, 6) == "Already active revision=7"
    budget = get_budget(budget.owner)
    assert budget.revision == budget.free_funds_start_revision == 7
    assert budget.free_funds_started_at == switch
    assert budget.free_funds_start_date == switch.date()
    assert financial_rows() == baseline
    current = position(budget)
    assert current.remainder == excluded
    assert current.gap == max(0, -excluded)
    assert free_funds_at(budget, switch - timedelta(microseconds=1)) is None
    assert free_funds_at(budget, switch) == max(0, excluded)
    post_income(
        budget.owner,
        account_id=card.pk,
        amount=500,
        effective_date=switch.date(),
        effective_time=time(14),
        submission_key=uuid4(),
        revision=budget.revision,
    )
    assert activate(budget, 6) == "Already active revision=7"
    budget.refresh_from_db()
    assert budget.free_funds_started_at == switch and budget.revision == 8
    assert free_funds_at(budget, switch) == max(0, excluded)
    assert free_funds_at(budget, switch + timedelta(hours=1)) == excluded + 500


@pytest.fixture
def pending():
    owner = create_user("switch_example")
    Budget.objects.filter(owner=owner).update(
        free_funds_started_at=None, free_funds_start_date=None, free_funds_start_revision=None
    )
    return Budget.objects.get(owner=owner)


def test_unmapped_partial_conflicting_and_stale_catalogue_cannot_activate(pending):
    root = pending.expense_categories.create(
        name="Продукты", icon_id="food-cart", color_id="17", spending_type="everyday"
    )
    child = pending.expense_categories.create(name="Рынки", icon_id="food-basket", parent=root)
    with pytest.raises(CommandError, match="Incomplete"):
        activate(pending, 0)
    report = StringIO()
    call_command("map_expense_categories", budget=pending.pk, stdout=report)
    digest = report.getvalue().splitlines()[-1]
    call_command("map_expense_categories", budget=pending.pk, apply=digest, stdout=StringIO())
    with pytest.raises(CommandError, match="Stale"):
        activate(pending, 0)
    child_link = LegacyCategoryMap.objects.get(category=child)
    links = LegacyCategoryMap.objects.filter(category=child)
    links.update(subcategory=None)
    with pytest.raises(CommandError, match="Conflicting"):
        activate(pending, 1)
    links.update(subcategory=child_link.subcategory, reviewed_revision=1)
    with pytest.raises(CommandError, match="Conflicting"):
        activate(pending)
    links.update(reviewed_revision=0)
    pending.refresh_from_db()
    assert pending.revision == 1 and pending.free_funds_started_at is None
    assert activate(pending) == "Ready revision=1 comparison=ok"
    links.delete()
    with pytest.raises(CommandError, match="Incomplete"):
        activate(pending, 1)


def test_foreign_catalogue_link_blocks_activation_on_both_sides(pending):
    other = create_user("other_switch_example").budget
    category = pending.expense_categories.create(
        name="Продукты", icon_id="food-cart", color_id="17", spending_type="everyday"
    )
    foreign = Envelope.objects.create(
        budget=other, name="Продукты", icon_id="food-cart", color_id="17", envelope_type="everyday"
    )
    LegacyCategoryMap.objects.create(category=category, envelope=foreign, reviewed_revision=0)
    Budget.objects.filter(pk__in=[pending.pk, other.pk]).update(
        revision=1,
        free_funds_started_at=None,
        free_funds_start_date=None,
        free_funds_start_revision=None,
    )
    for budget in (pending, other):
        with pytest.raises(CommandError, match="Conflicting"):
            activate(budget, 1)


def test_failed_verification_or_write_leaves_budget_inactive(pending, monkeypatch):
    account = pending.accounts.create(
        name="Карта",
        icon_id="finance-card",
        color_id="01",
        account_type="debit",
        current_balance=0,
        is_default=True,
        include_in_budget=False,
        include_in_total=False,
        creation_key=uuid4(),
        creation_digest="b" * 64,
    )
    with pytest.raises(CommandError, match="mismatches"):
        activate(pending, 0)
    account.movements.create(
        movement_type="opening", amount=0, effective_date=STAMP["effective_date"]
    )
    save = Budget.save

    def failed_save(self, **kwargs):
        save(self, **kwargs)
        raise DatabaseError("sensitive details")

    monkeypatch.setattr(Budget, "save", failed_save)
    with pytest.raises(CommandError, match="^Funding activation failed[.]$"):
        activate(pending, 0)
    pending.refresh_from_db()
    assert pending.revision == 0 and pending.free_funds_started_at is None


def test_activation_rejects_an_income_source_from_another_budget():
    from test_funding_35 import account

    user = create_user("cash_example")
    other = create_user("other_cash_example")
    foreign = other.budget.income_sources.create(
        name="Аванс", icon_id="finance-card", color_id="18"
    )
    card = account(user, 100)
    income = post_income(
        user, account_id=card.pk, amount=50, submission_key=uuid4(), revision=1, **STAMP
    )
    AccountMovement.objects.filter(pk=income.pk).update(income_source=foreign)
    Budget.objects.filter(owner=user).update(
        free_funds_started_at=None, free_funds_start_date=None, free_funds_start_revision=None
    )
    with pytest.raises(CommandError, match="mismatches=1"):
        activate(user.budget, 2)
    user.budget.refresh_from_db()
    assert user.budget.free_funds_started_at is None
