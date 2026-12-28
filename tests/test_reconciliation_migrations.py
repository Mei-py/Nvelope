from datetime import date, time
from uuid import uuid4

import pytest
from django.db import connection
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor

from access.services import create_user
from accounts.models import Account, AccountMovement, Reconciliation
from accounts.services import create_account, new_creation_key
from transactions.models import Submission, Transfer
from transactions.transfers import post_transfer


@pytest.mark.django_db(transaction=True)
def test_reconciliation_upgrade_preserves_transfer_history_and_guards_rollback():
    owner = create_user("reconciliation_upgrade_example")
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
    post_transfer(
        owner,
        source_id=sender.pk,
        destination_id=recipient.pk,
        amount=10000,
        fee=100,
        revision=2,
        submission_key=uuid4(),
        **stamp,
    )
    models = (Account, AccountMovement, Transfer, Submission)
    history = [list(model.objects.order_by("pk").values()) for model in models]
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    previous = [("accounts", "0003_transfer_movements"), ("transactions", "0002_transfers")]
    try:
        MigrationExecutor(connection).migrate(previous)
        assert "accounts_reconciliation" not in connection.introspection.table_names()
        MigrationExecutor(connection).migrate(latest)
        assert not Reconciliation.objects.exists()
        assert [list(model.objects.order_by("pk").values()) for model in models] == history

        match = Reconciliation.objects.create(
            account=sender, recorded_balance=34900, observed_balance=34900
        )
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate(previous)
        MigrationExecutor(connection).migrate(latest)
        match.refresh_from_db()
        receipt = Submission.objects.create(
            budget=owner.budget,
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
