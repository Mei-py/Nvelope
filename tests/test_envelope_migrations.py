from datetime import date, time
from decimal import Decimal
from uuid import uuid4

import pytest
from django.db import connection
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.utils.timezone import now

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.models import ExpenseCategory, SpendingType
from transactions.models import ExpenseLine, Submission
from transactions.services import post_expense, post_income


def cash_history():
    models = (Budget, Account, AccountMovement, ExpenseCategory, ExpenseLine, Submission)
    return {model: list(model.objects.order_by("pk").values()) for model in models}


def populate_cash_history():
    owner = create_user("envelope_upgrade_example")
    account = create_account(
        owner,
        name="Кошелёк",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount=800,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=0,
    )
    category = owner.budget.expense_categories.create(
        name="Продукты", icon_id="home-house", color_id="01", spending_type=SpendingType.EVERYDAY
    )
    stamp = {"account_id": account.pk, "effective_date": date(2024, 4, 10)}
    post_income(
        owner, amount="250,01", effective_time=time(10), submission_key=uuid4(), revision=1, **stamp
    )
    post_expense(
        owner,
        amount="125,02",
        category_id=category.pk,
        effective_time=time(11),
        submission_key=uuid4(),
        revision=2,
        **stamp,
    )
    account.refresh_from_db()
    assert account.current_balance == Decimal("924.99")
    assert account.budget.revision == 3
    return account.budget


def upgrade():
    tables = {"envelopes_envelope", "envelopes_envelopeversion"}
    assert tables.isdisjoint(connection.introspection.table_names())
    apps = MigrationExecutor(connection).migrate([("envelopes", "0001_initial")]).apps
    assert tables.issubset(connection.introspection.table_names())
    envelope = apps.get_model("envelopes", "Envelope")
    version = apps.get_model("envelopes", "EnvelopeVersion")
    assert not envelope.objects.exists()
    assert not version.objects.exists()
    return envelope, version


@pytest.mark.django_db(transaction=True)
def test_envelope_upgrade_preserves_cash_history_and_blocks_unsafe_reversal():
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    previous = [("envelopes", None)]
    try:
        # Exercise the initial migration with both an empty and a populated 0.2.0 schema.
        MigrationExecutor(connection).migrate(previous)
        upgrade()
        # Current services need the category FK. Seed before returning to 0.2.0.
        MigrationExecutor(connection).migrate(latest)
        budget = populate_cash_history()
        before = cash_history()
        MigrationExecutor(connection).migrate(previous)
        envelope, version = upgrade()
        MigrationExecutor(connection).migrate(latest)
        assert cash_history() == before

        fields = {"name": "Здоровье", "envelope_type": "everyday"}
        item = envelope.objects.create(
            budget_id=budget.pk, icon_id="health-cross", color_id="01", **fields
        )
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        item.refresh_from_db()
        at = now()
        saved = version.objects.create(
            envelope_id=item.pk,
            budget_revision=budget.revision,
            effective_date=budget.local_date(at),
            created_at=at,
            **fields,
        )
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        item.refresh_from_db()
        saved.refresh_from_db()
        # A failed envelope reversal can still remove the dependent category migration.
        MigrationExecutor(connection).migrate(latest)
        assert cash_history() == before
    finally:
        MigrationExecutor(connection).migrate(latest)
