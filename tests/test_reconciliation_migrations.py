from datetime import date, time
from uuid import uuid4

import pytest
from django.db import connection
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from migration_helpers import legacy_accounts


@pytest.mark.django_db(transaction=True)
def test_reconciliation_upgrade_preserves_transfer_history_and_guards_rollback():
    stamp = {"effective_date": date(2024, 4, 10), "effective_time": time(14, 30)}
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    previous = [("accounts", "0003_transfer_movements"), ("transactions", "0002_transfers")]
    target = [("accounts", "0004_reconciliation"), ("transactions", "0003_reconciliation")]
    try:
        old = MigrationExecutor(connection).migrate(previous).apps
        budget, (sender, recipient) = legacy_accounts(old)
        Transfer = old.get_model("transactions", "Transfer")
        Submission = old.get_model("transactions", "Submission")
        transfer = Transfer.objects.create(
            outgoing=sender.movements.create(movement_type="transfer_out", amount=-10000, **stamp),
            incoming=recipient.movements.create(movement_type="transfer_in", amount=10000, **stamp),
            fee=sender.movements.create(movement_type="transfer_fee", amount=-100, **stamp),
        )
        sender.current_balance -= 10100
        recipient.current_balance += 10000
        for account in (sender, recipient):
            account.save(update_fields=["current_balance"])
        Submission.objects.create(
            budget=budget, action="transfer", key=uuid4(), digest="a" * 64, result_id=transfer.pk
        )
        models = (type(sender), type(transfer.outgoing), Transfer, Submission)
        history = [list(model.objects.order_by("pk").values()) for model in models]
        assert "accounts_reconciliation" not in connection.introspection.table_names()
        apps = MigrationExecutor(connection).migrate(target).apps
        Reconciliation = apps.get_model("accounts", "Reconciliation")
        assert not Reconciliation.objects.exists()
        assert [list(model.objects.order_by("pk").values()) for model in models] == history

        match = Reconciliation.objects.create(
            account_id=sender.pk, recorded_balance=34900, observed_balance=34900
        )
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        MigrationExecutor(connection).migrate(target)
        match.refresh_from_db()
        receipt = Submission.objects.create(
            budget=budget,
            action="reconciliation",
            key=uuid4(),
            digest="a" * 64,
            result_id=match.pk,
        )
        match.delete()
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        receipt.refresh_from_db()
        receipt.delete()

        adjustment = sender.movements.create(movement_type="adjustment", amount=-100, **stamp)
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        adjustment.refresh_from_db()
        adjustment.delete()

        # A partial upgrade can expose adjustments before retry support ships.
        partial = MigrationExecutor(connection).migrate(
            [("transactions", "0002_transfers"), ("accounts", "0004_reconciliation")]
        )
        movement = partial.apps.get_model("accounts", "AccountMovement")
        adjustment = movement.objects.create(
            account_id=sender.pk, movement_type="adjustment", amount=100, **stamp
        )
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate([("accounts", "0003_transfer_movements")])
        adjustment.refresh_from_db()
        adjustment.delete()
    finally:
        MigrationExecutor(connection).migrate(latest)
