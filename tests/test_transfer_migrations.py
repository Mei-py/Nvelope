from datetime import date, time
from uuid import uuid4

import pytest
from django.db import connection
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from migration_helpers import legacy_accounts


@pytest.mark.django_db(transaction=True)
def test_transfer_upgrade_preserves_cash_history_and_blocks_unsafe_reversal():
    stamp = {"effective_date": date(2024, 4, 10), "effective_time": time(14, 30)}
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    previous = [("accounts", "0002_cash_movements"), ("transactions", "0001_initial")]
    try:
        old = MigrationExecutor(connection).migrate(previous).apps
        budget, (sender, recipient) = legacy_accounts(old)
        income = sender.movements.create(movement_type="income", amount=50, **stamp)
        sender.current_balance += 50
        sender.save(update_fields=["current_balance"])
        old.get_model("transactions", "Submission").objects.create(
            budget=budget, action="income", key=uuid4(), digest="a" * 64, result_id=income.pk
        )
        history = list(old.get_model("accounts", "AccountMovement").objects.order_by("pk").values())
        receipt = old.get_model("transactions", "Submission").objects.values().get()
        assert "transactions_transfer" not in connection.introspection.table_names()
        targets = [("accounts", "0003_transfer_movements"), ("transactions", "0002_transfers")]
        apps = MigrationExecutor(connection).migrate(targets).apps
        AccountMovement = apps.get_model("accounts", "AccountMovement")
        Submission = apps.get_model("transactions", "Submission")
        Transfer = apps.get_model("transactions", "Transfer")
        assert not Transfer.objects.exists()
        assert list(AccountMovement.objects.order_by("pk").values()) == history
        assert Submission.objects.values().get() == receipt

        outgoing = AccountMovement.objects.create(
            account_id=sender.pk, movement_type="transfer_out", amount=-100, **stamp
        )
        incoming = AccountMovement.objects.create(
            account_id=recipient.pk, movement_type="transfer_in", amount=100, **stamp
        )
        transfer = Transfer.objects.create(outgoing=outgoing, incoming=incoming)
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        transfer.refresh_from_db()
        saved = Submission.objects.create(
            budget_id=budget.pk,
            action="transfer",
            key=uuid4(),
            digest="a" * 64,
            result_id=transfer.pk,
        )
        transfer.delete()
        incoming.delete()
        outgoing.delete()
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        saved.refresh_from_db()
        saved.delete()

        fee = sender.movements.create(movement_type="transfer_fee", amount=-1, **stamp)
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate([("transactions", "0001_initial")])
        fee.delete()

        # A partial deployment can have new journal types without the link table.
        # Pin both apps so the historical model has no links from later migrations.
        targets = [("accounts", "0003_transfer_movements"), ("transactions", "0001_initial")]
        executor = MigrationExecutor(connection)
        executor.migrate(targets)
        partial = executor.loader.project_state(targets)
        movement = partial.apps.get_model("accounts", "AccountMovement")
        fee = movement.objects.create(
            account_id=sender.pk, movement_type="transfer_fee", amount=-1, **stamp
        )
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate([("accounts", "0002_cash_movements")])
        fee.refresh_from_db()
        fee.delete()
    finally:
        MigrationExecutor(connection).migrate(latest)
