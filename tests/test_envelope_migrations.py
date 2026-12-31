from datetime import date, time
from decimal import Decimal
from uuid import uuid4

import pytest
from django.db import connection
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.utils.timezone import now
from migration_helpers import legacy_accounts


def cash_history(apps):
    models = (
        "budgets.Budget",
        "accounts.Account",
        "accounts.AccountMovement",
        "categories.ExpenseCategory",
        "transactions.ExpenseLine",
        "transactions.Submission",
    )
    return {name: list(apps.get_model(name).objects.order_by("pk").values()) for name in models}


def populate_cash_history(apps):
    budget, (account,) = legacy_accounts(apps, (800,))
    category = budget.expense_categories.create(
        name="Продукты", icon_id="home-house", color_id="01", spending_type="everyday"
    )
    stamp = {"account_id": account.pk, "effective_date": date(2024, 4, 10)}
    for kind, amount, hour in (("income", "250.01", 10), ("expense", "-125.02", 11)):
        movement = apps.get_model("accounts.AccountMovement").objects.create(
            movement_type=kind, amount=Decimal(amount), effective_time=time(hour), **stamp
        )
        if kind == "expense":
            apps.get_model("transactions.ExpenseLine").objects.create(
                movement=movement, category=category, amount=-movement.amount
            )
        budget.submissions.create(action=kind, key=uuid4(), digest="a" * 64, result_id=movement.pk)
        account.current_balance += movement.amount
        budget.revision += 1
    account.save(update_fields=["current_balance"])
    budget.save(update_fields=["revision"])
    assert account.current_balance == Decimal("924.99")
    assert budget.revision == 3
    return budget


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
    previous = [
        ("envelopes", None),
        ("accounts", "0006_reconciliation_voided_at"),
        ("budgets", "0002_backfill_budgets"),
    ]
    try:
        # Exercise the initial migration with both an empty and a populated 0.2.0 schema.
        MigrationExecutor(connection).migrate(previous)
        upgrade()
        historical = MigrationExecutor(connection).migrate(previous).apps
        budget = populate_cash_history(historical)
        before = cash_history(historical)
        envelope, version = upgrade()
        MigrationExecutor(connection).migrate(latest)
        assert cash_history(historical) == before

        fields = {"name": "Здоровье", "envelope_type": "everyday"}
        item = envelope.objects.create(
            budget_id=budget.pk, icon_id="health-cross", color_id="01", **fields
        )
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate([("envelopes", None)])
        item.refresh_from_db()
        at = now()
        saved = version.objects.create(
            envelope_id=item.pk,
            budget_revision=budget.revision,
            effective_date=at.date(),
            created_at=at,
            **fields,
        )
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate([("envelopes", None)])
        item.refresh_from_db()
        saved.refresh_from_db()
        # A failed envelope reversal can still remove the dependent category migration.
        MigrationExecutor(connection).migrate(latest)
        assert cash_history(historical) == before
    finally:
        MigrationExecutor(connection).migrate(latest)
