from uuid import uuid4

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.utils.timezone import now
from migration_helpers import PR19, STAMP, legacy_funded_budget

from access.services import create_user
from accounts.models import AccountMovement
from budgets.models import Budget
from envelopes.models import EnvelopeEntry, FundingEvent
from transactions.models import ExpenseLine, TransactionRevision


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("ambiguous", [False, True])
def test_post_refactor_upgrade_preserves_cash_assignments_and_historical_flags(ambiguous):
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    try:
        old = MigrationExecutor(connection).migrate(PR19).apps
        budget, card, deposit, line, entry = legacy_funded_budget(old)
        groceries = line.envelope
        expected_version = groceries.versions.get().pk
        if ambiguous:
            budget.revision += 1
            budget.save(update_fields=["revision"])
            groceries.versions.create(
                created_at=now(),
                effective_date=STAMP["effective_date"],
                budget_revision=budget.revision,
                name=groceries.name,
                envelope_type="reserve",
            )
            expected_version = None
        source = old.get_model("accounts.AccountMovement").objects.order_by("pk")
        before = list(source.values())
        MigrationExecutor(connection).migrate(latest)
        movements = AccountMovement.objects.order_by("pk")
        identifiers = list(movements.values_list("transaction_uuid", flat=True))
        assert None not in identifiers and len(set(identifiers)) == 3
        assert list(movements.values(*before[0])) == before
        upgraded = Budget.objects.get(pk=budget.pk)
        assert upgraded.revision == budget.revision and upgraded.free_funds_started_at is None
        assert upgraded.free_funds_start_date is None and upgraded.free_funds_start_revision is None
        assert list(upgraded.accounts.order_by("pk").values_list("pk", "current_balance")) == [
            (card.pk, 10000),
            (deposit.pk, 40000),
        ]
        upgraded_line = ExpenseLine.objects.get()
        assert upgraded_line.pk == line.pk and upgraded_line.outside_budget
        assert upgraded_line.envelope_version_id == expected_version
        assert FundingEvent.objects.get().pk == entry.event_id
        assert EnvelopeEntry.objects.get().pk == entry.pk
        assert EnvelopeEntry.objects.get().amount == 10000
        assert not TransactionRevision.objects.exists()
        MigrationExecutor(connection).migrate(latest)
        assert list(movements.values_list("transaction_uuid", flat=True)) == identifiers
        with pytest.raises(IntegrityError), transaction.atomic():
            ExpenseLine.objects.filter(pk=line.pk).update(
                envelope_version_id=entry.envelope.versions.get().pk
            )
            with connection.cursor() as cursor:
                cursor.execute("SET CONSTRAINTS transactions_version_parent_fk IMMEDIATE")
        with pytest.raises(IntegrityError), transaction.atomic():
            ExpenseLine.objects.filter(pk=line.pk).update(deferred=True)
        with pytest.raises(IntegrityError), transaction.atomic():
            movements.filter(pk=line.movement_id).update(transaction_uuid=identifiers[0])
        TransactionRevision.objects.create(
            budget=upgraded,
            actor_id=budget.owner_id,
            budget_revision=budget.revision + 1,
            transaction_uuid=identifiers[-1],
            operation_kind="expense",
            action="edit",
            before={"amount": "1500.00"},
            after={"amount": "1200.00"},
        )
        with pytest.raises(IrreversibleError, match="history"):
            MigrationExecutor(connection).migrate(PR19)
        assert TransactionRevision.objects.count() == 1
    finally:
        MigrationExecutor(connection).migrate(latest)


@pytest.mark.django_db
def test_new_budget_starts_reporting_at_creation_and_rejects_partial_boundaries():
    budget = create_user("start_example").budget
    assert budget.free_funds_started_at == budget.created_at
    assert budget.free_funds_start_date == budget.local_date(budget.created_at)
    assert budget.free_funds_start_revision == budget.revision == 0
    for fields in ({"free_funds_start_date": None}, {"free_funds_start_revision": 1}):
        with pytest.raises(IntegrityError), transaction.atomic():
            Budget.objects.filter(pk=budget.pk).update(**fields)


@pytest.mark.django_db
def test_database_checks_revision_action_shape_and_identity():
    owner = create_user("revision_example")
    values = dict(
        budget=owner.budget,
        actor_id=owner.pk,
        budget_revision=1,
        transaction_uuid=uuid4(),
        operation_kind="expense",
        action="create",
        after={"id": 1},
    )
    for invalid in (
        {"action": "create", "before": {"id": 1}},
        {"action": "edit"},
        {"action": "delete"},
        {"action": "other"},
        {"after": None},
        {"after": []},
        {"schema_version": 0},
        {"budget_revision": 0},
        {"actor_id": 0},
        {"operation_kind": "transfer_fee"},
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            TransactionRevision.objects.create(**(values | invalid))
    TransactionRevision.objects.create(**values)
    with pytest.raises(IntegrityError), transaction.atomic():
        TransactionRevision.objects.create(**values)


@pytest.mark.django_db
def test_database_checks_funding_sources_and_repeated_restorations():
    budget = create_user("sources_example").budget
    data = {"budget": budget, "budget_revision": 1, **STAMP}
    for invalid in (
        {"kind": "expense"},
        {"kind": "receipt_refill"},
        {"kind": "receipt_release"},
        {"kind": "transfer"},
        {"kind": "allocation", "receipt_uuid": uuid4()},
        {"kind": "opening_savings", "comment": "text"},
        {"kind": "unknown"},
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            FundingEvent.objects.create(**data, **invalid)
    release = FundingEvent.objects.create(**data, kind="receipt_release", receipt_uuid=uuid4())
    refill = dict(data, kind="receipt_refill", release_event=release, budget_revision=2)
    FundingEvent.objects.create(**refill)
    with pytest.raises(IntegrityError), transaction.atomic():
        FundingEvent.objects.create(**refill)
    FundingEvent.objects.create(**(refill | {"budget_revision": 3}))
