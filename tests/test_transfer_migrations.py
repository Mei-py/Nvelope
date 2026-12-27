from datetime import date, time
from uuid import uuid4

import pytest
from django.db import connection
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor

from access.services import create_user
from accounts.models import AccountMovement
from accounts.services import create_account, new_creation_key
from transactions.models import Submission, Transfer
from transactions.services import post_income


@pytest.mark.django_db(transaction=True)
def test_transfer_upgrade_preserves_cash_history_and_blocks_unsafe_reversal():
    owner = create_user("transfer_upgrade_example")
    sender, recipient = [
        create_account(
            owner,
            name=name,
            account_type="debit",
            icon_id="finance-card",
            color_id="01",
            opening_amount=amount,
            opening_date=date(2020, 1, 1),
            creation_key=new_creation_key(),
            revision=index,
        )
        for index, (name, amount) in enumerate([("Основной", 45000), ("Для покупок", 8000)])
    ]
    stamp = {"effective_date": date(2024, 4, 10), "effective_time": time(14, 30)}
    post_income(owner, account_id=sender.pk, amount=50, revision=2, submission_key=uuid4(), **stamp)
    history = list(AccountMovement.objects.order_by("pk").values())
    receipt = Submission.objects.values().get()
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    previous = [("accounts", "0002_cash_movements"), ("transactions", "0001_initial")]
    try:
        MigrationExecutor(connection).migrate(previous)
        assert "transactions_transfer" not in connection.introspection.table_names()
        MigrationExecutor(connection).migrate(latest)
        assert not Transfer.objects.exists()
        assert list(AccountMovement.objects.order_by("pk").values()) == history
        assert Submission.objects.values().get() == receipt

        outgoing = sender.movements.create(movement_type="transfer_out", amount=-100, **stamp)
        incoming = recipient.movements.create(movement_type="transfer_in", amount=100, **stamp)
        transfer = Transfer.objects.create(outgoing=outgoing, incoming=incoming)
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        transfer.refresh_from_db()
        saved = Submission.objects.create(
            budget=owner.budget,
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
