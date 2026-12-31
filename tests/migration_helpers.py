"""Seed historical schemas without invoking writers from a later release."""

from datetime import date, time
from uuid import uuid4

from django.utils.timezone import now

PR19 = [
    ("budgets", "0002_backfill_budgets"),
    ("accounts", "0006_reconciliation_voided_at"),
    ("envelopes", "0004_standalone_allocation"),
    ("transactions", "0005_expenseline_outside_budget"),
]
STAMP = {"effective_date": date(2025, 6, 5), "effective_time": time(12)}


def legacy_accounts(apps, amounts=(45000, 8000), *, budget_id=None):
    Budget = apps.get_model("budgets", "Budget")
    if budget_id is None:
        owner = apps.get_model("auth", "User").objects.create(username="journal_example")
        budget = Budget.objects.create(owner_id=owner.pk, revision=len(amounts))
    else:
        budget = Budget.objects.get(pk=budget_id)
    accounts = []
    for index, amount in enumerate(amounts):
        account = apps.get_model("accounts", "Account").objects.create(
            budget=budget,
            name=f"Карта {index + 1}",
            account_type="debit",
            icon_id="finance-card",
            color_id="01",
            is_default=index == 0,
            include_in_total=True,
            include_in_budget=True,
            current_balance=amount,
            creation_key=uuid4(),
            creation_digest="b" * 64,
        )
        account.movements.create(
            movement_type="opening", amount=amount, effective_date=date(2020, 1, 1)
        )
        accounts.append(account)
    return budget, accounts


def legacy_funded_budget(old, excluded_balance=40000):
    """The D412 comparison, before schema preparation or activation."""
    budget, (card, deposit) = legacy_accounts(old, (10000, excluded_balance + 1500))
    deposit.include_in_budget = False
    deposit.account_type = "savings"
    deposit.current_balance = excluded_balance
    deposit.save(update_fields=["include_in_budget", "account_type", "current_balance"])
    debit = deposit.movements.create(movement_type="expense", amount=-1500, **STAMP)
    Envelope = old.get_model("envelopes.Envelope")
    Version = old.get_model("envelopes.EnvelopeVersion")
    groceries, vacation = [
        Envelope.objects.create(
            budget=budget, name=name, icon_id="food-cart", color_id="17", envelope_type=kind
        )
        for name, kind in [("Продукты", "everyday"), ("Отпуск", "reserve")]
    ]
    for revision, envelope in enumerate([groceries, vacation], start=3):
        Version.objects.create(
            envelope=envelope,
            created_at=now(),
            effective_date=STAMP["effective_date"],
            budget_revision=revision,
            name=envelope.name,
            envelope_type=envelope.envelope_type,
        )
    line = old.get_model("transactions.ExpenseLine").objects.create(
        movement=debit, amount=1500, envelope=groceries, outside_budget=True
    )
    event = old.get_model("envelopes.FundingEvent").objects.create(
        budget=budget, kind="allocation", budget_revision=5, **STAMP
    )
    entry = event.entries.create(envelope=vacation, amount=10000)
    budget.revision = 6
    budget.save(update_fields=["revision"])
    return budget, card, deposit, line, entry
