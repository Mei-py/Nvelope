"""Rehearse the full D412 command sequence on populated historical schemas."""

import json
from datetime import time
from decimal import Decimal
from io import StringIO
from uuid import uuid4

import pytest
from django.apps import apps
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from migration_helpers import PR19, STAMP, legacy_funded_budget
from test_envelope_migrations import populate_cash_history

from budgets.models import Budget
from categories.models import LegacyCategoryMap
from envelopes.funding import free_funds_at
from envelopes.models import FundingEvent
from transactions.models import ExpenseLine, TransactionRevision

pytestmark = pytest.mark.django_db(transaction=True)
V020 = [
    ("envelopes", None),
    ("accounts", "0006_reconciliation_voided_at"),
    ("budgets", "0002_backfill_budgets"),
]


def snapshot(registry):
    """Use the source registry to compare every original column after an upgrade."""
    rows = {
        model._meta.db_table: list(model.objects.order_by("pk").values())
        for model in registry.get_models()
        if model._meta.app_label
        in {"accounts", "budgets", "categories", "transactions", "envelopes"}
    }
    # last_value stays NULL for an unused sequence. Reading it never consumes an ID.
    names = [f"{table}_id_seq" for table in rows]
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT sequencename, last_value FROM pg_catalog.pg_sequences "
            "WHERE schemaname = current_schema() AND sequencename = ANY(%s)",
            [names],
        )
        sequences = dict(cursor.fetchall())
    assert set(sequences) == set(names)
    return rows, sequences


def map_categories(budget, **options):
    output = StringIO()
    call_command("map_expense_categories", budget=budget.pk, stdout=output, **options)
    return output.getvalue().strip()


def activate_and_repeat(budget_id, expected_revision, expected_free):
    budget = Budget.objects.get(pk=budget_id)
    assert budget.revision == expected_revision
    assert budget.free_funds_started_at is None
    assert map_categories(budget) == "Already mapped: 2"
    before, sequences = snapshot(apps)
    options = dict(budget=budget.pk, stdout=StringIO())
    assert (
        call_command("activate_funding", **options)
        == f"Ready revision={expected_revision} comparison=ok"
    )
    assert snapshot(apps) == (before, sequences)
    call_command("activate_funding", apply=expected_revision, **options)
    active = Budget.objects.get(pk=budget.pk)
    assert active.revision == active.free_funds_start_revision == expected_revision + 1
    assert free_funds_at(active, active.free_funds_started_at) == expected_free
    assert not TransactionRevision.objects.exists()
    # No amount, link or sequence may change during the switch.
    before["budgets_budget"][0].update(
        revision=active.revision,
        free_funds_started_at=active.free_funds_started_at,
        free_funds_start_date=active.free_funds_start_date,
        free_funds_start_revision=active.free_funds_start_revision,
    )
    assert snapshot(apps) == (before, sequences)
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())
    assert map_categories(budget) == "Already mapped: 2"
    call_command("activate_funding", apply=expected_revision, **options)
    assert snapshot(apps) == (before, sequences)


def test_populated_020_preserves_old_purchase_and_only_creates_reviewed_catalogue():
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    try:
        # Rebuild the registry from the applied graph after reversing independent branches.
        MigrationExecutor(connection).migrate(V020)
        old = MigrationExecutor(connection).migrate(V020).apps
        budget = populate_cash_history(old)
        root = budget.expense_categories.get()
        child = budget.expense_categories.create(parent=root, name="Рынки", icon_id="food-basket")
        old.get_model("transactions.ExpenseLine").objects.update(category=child)
        baseline = snapshot(old)
    finally:
        MigrationExecutor(connection).migrate(latest)
    assert snapshot(old) == baseline
    assert not LegacyCategoryMap.objects.exists()
    report, digest = map_categories(budget).splitlines()
    owner, revision, rows = json.loads(report)
    assert (owner, revision) == (budget.pk, 3)
    assert [(row["category"], row["action"]) for row in rows] == [
        (root.pk, "create"),
        (child.pk, "child"),
    ]
    assert map_categories(budget, apply=digest) == "Mapped: 2"
    link = LegacyCategoryMap.objects.get(category_id=child.pk)
    assert link.subcategory.envelope_id == link.envelope_id
    assert link.envelope.versions.get().budget_revision == 4
    line = ExpenseLine.objects.get()
    assert (
        line.category_id == child.pk
        and line.envelope_id is None
        and line.envelope_version_id is None
    )
    assert not FundingEvent.objects.exists()
    activate_and_repeat(budget.pk, 4, Decimal("924.99"))
    baseline[0]["budgets_budget"][0]["revision"] = 5
    assert snapshot(old) == baseline


def test_populated_pr19_reuses_reviewed_links_and_preserves_transfers_and_reconciliation():
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    try:
        old = MigrationExecutor(connection).migrate(PR19).apps
        budget, card, deposit, line, _ = legacy_funded_budget(old)
        root = budget.expense_categories.create(
            name="Еда", icon_id="food-cart", color_id="17", spending_type="everyday"
        )
        child = budget.expense_categories.create(parent=root, name="Рынки", icon_id="food-basket")
        detail = line.envelope.subcategories.create(name=child.name, icon_id=child.icon_id)
        for category, target in [(root, None), (child, detail)]:
            old.get_model("categories.LegacyCategoryMap").objects.create(
                category=category,
                envelope=line.envelope,
                subcategory=target,
                reviewed_revision=budget.revision,
            )
        stamp = dict(STAMP, effective_time=time(13))
        transfer = old.get_model("transactions.Transfer").objects.create(
            outgoing=card.movements.create(movement_type="transfer_out", amount=-100, **stamp),
            incoming=deposit.movements.create(movement_type="transfer_in", amount=100, **stamp),
        )
        card.current_balance -= 100
        deposit.current_balance += 100
        for account in (card, deposit):
            account.save(update_fields=["current_balance"])
        match = card.reconciliations.create(recorded_balance=9900, observed_balance=9900)
        for action, posting in [("transfer", transfer), ("reconciliation", match)]:
            budget.submissions.create(
                action=action, key=uuid4(), digest="a" * 64, result_id=posting.pk
            )
        budget.revision += 3
        budget.save(update_fields=["revision"])
        baseline = snapshot(old)
    finally:
        MigrationExecutor(connection).migrate(latest)
    assert snapshot(old) == baseline
    activate_and_repeat(budget.pk, 9, 40000)
    baseline[0]["budgets_budget"][0]["revision"] = 10
    assert snapshot(old) == baseline
