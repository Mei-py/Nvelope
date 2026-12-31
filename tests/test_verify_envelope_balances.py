from datetime import date, time
from io import StringIO
from uuid import uuid4

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor

from access.services import create_user
from accounts.models import Account
from accounts.services import create_account, new_creation_key
from envelopes.funding import balances, read_month
from envelopes.models import EnvelopeEntry, FundingEvent
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.history import _events
from transactions.models import ExpenseLine, TransactionRevision
from transactions.services import post_expense

pytestmark = pytest.mark.django_db


def purchase(*, included=True):
    user = create_user("verification_example")
    envelope = create_envelope(
        user,
        revision=0,
        draft=EnvelopeDraft(
            name="Продукты",
            envelope_type="everyday",
            icon_id="food-cart",
            color_id="17",
            subcategories=[{"name": "Рынки", "icon_id": "food-basket", "archived": False}],
        ),
    )
    account = create_account(
        user,
        revision=1,
        name="Кошелёк",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount=100,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        include_in_budget=included,
    )
    movement = post_expense(
        user,
        account_id=account.pk,
        amount="12.01",
        effective_date=date(2025, 2, 1),
        effective_time=time(10),
        submission_key=uuid4(),
        revision=2,
        envelope_id=envelope.pk,
        subcategory_id=envelope.subcategories.get().pk,
        use_free=True,
    )
    line = movement.expense_lines.get()
    if not included:
        # Reproduce a purchase imported from a formerly excluded account (D402).
        line.funding_events.all().delete()
        ExpenseLine.objects.filter(pk=line.pk).update(outside_budget=True)
        line.refresh_from_db()
    return line


def verify():
    return call_command("verify_balances", stdout=StringIO())


@pytest.mark.parametrize("problem", ["missing", "amount", "owner"])
def test_standalone_allocations_have_one_positive_entry_in_their_budget(allocate, problem):
    line = purchase()
    event = allocate(line.envelope, 10, day=date(2025, 2, 2))
    month = read_month(line.envelope, date(2025, 2, 1))
    assert month.movements[0].amount == 10
    assert month.movements[0].subcategory_id is None
    assert month.spent == line.amount
    assert verify() == "checked=1 mismatches=0"
    if problem == "missing":
        event.entries.all().delete()
    elif problem == "amount":
        event.entries.update(amount=-1)
    else:
        foreign = create_user("other_example").budget
        FundingEvent.objects.filter(pk=event.pk).update(budget=foreign, budget_revision=1)
    with pytest.raises(CommandError, match="invalid_allocations=1"):
        verify()


def standalone(line, kind, amount, **sources):
    budget = line.envelope.budget
    budget.refresh_from_db()
    budget.revision += 1
    budget.save(update_fields=["revision"])
    event = FundingEvent.objects.create(
        budget=budget,
        budget_revision=budget.revision,
        kind=kind,
        effective_date=line.movement.effective_date,
        effective_time=line.movement.effective_time,
        **sources,
    )
    event.entries.create(envelope=line.envelope, amount=amount)
    return event


def test_reallocation_cannot_create_a_second_deficit_even_if_entries_sum_to_zero():
    line = purchase()
    env = create_envelope(
        line.envelope.budget.owner,
        revision=3,
        draft=EnvelopeDraft(
            name="Резерв", envelope_type="reserve", icon_id="food-cart", color_id="17"
        ),
    )
    opening = standalone(line, "opening_savings", 1)
    opening.entries.create(envelope=env, amount=10)
    event = standalone(line, "reallocation", 10)
    event.entries.create(envelope=env, amount=-10)
    assert verify() == "checked=1 mismatches=0"
    event.entries.filter(envelope=env).update(amount=-15)
    event.entries.filter(envelope=line.envelope).update(amount=15)
    with pytest.raises(CommandError, match="invalid_allocations="):
        verify()


def test_refills_are_bounded_by_each_original_release_after_receipt_deletion():
    line = purchase()
    standalone(line, "opening_savings", 10)
    release = standalone(line, "receipt_release", -10, receipt_uuid=uuid4())
    standalone(line, "receipt_refill", 4, release_event=release)
    last = standalone(line, "receipt_refill", 6, release_event=release)
    assert verify() == "checked=1 mismatches=0"
    last.entries.update(amount=7)
    with pytest.raises(CommandError, match="invalid_allocations="):
        verify()


@pytest.mark.parametrize("kind", ["transfer", "transfer_fee", "adjustment"])
def test_cash_link_requires_matching_role_date_and_amount(kind):
    from test_transaction_corrections import account, entry, revision

    from transactions.reconciliation import post_reconciliation
    from transactions.transfers import post_transfer

    line = purchase()
    card = line.movement.account
    owner = card.budget.owner
    target = account(owner, name="Второй")
    standalone(line, "allocation", 20)
    if kind == "adjustment":
        check = post_reconciliation(
            owner,
            account_id=card.pk,
            observed_balance="77.99",
            adjust=True,
            submission_key=uuid4(),
            revision=revision(owner),
        )
        row = check.adjustment
    else:
        transfer = post_transfer(
            owner, source_id=card.pk, destination_id=target.pk, fee=5, **entry(owner, 10)
        )
        row = transfer.fee if kind == "transfer_fee" else transfer.outgoing
    event = standalone(line, kind, row.amount, movement=row)
    event.effective_date, event.effective_time = row.effective_date, row.effective_time
    event.save()
    assert verify() == "checked=2 mismatches=0"
    event.entries.update(amount=row.amount - 1)
    with pytest.raises(CommandError, match="invalid_allocations=1"):
        verify()
    event.entries.update(amount=row.amount)
    event.movement = line.movement
    event.save()
    with pytest.raises(CommandError, match="invalid_allocations=1"):
        verify()


@pytest.mark.parametrize("problem", ["credit_only", "unequal", "two_debits"])
def test_transfer_requires_one_debit_and_optional_equal_credit(problem):
    from test_transaction_corrections import account, entry

    from transactions.transfers import post_transfer

    line = purchase()
    card = line.movement.account
    owner = card.budget.owner
    other = create_envelope(
        owner,
        revision=3,
        draft=EnvelopeDraft(
            name="Резерв", envelope_type="reserve", icon_id="food-cart", color_id="17"
        ),
    )
    target = account(owner, name="Второй")
    opening = standalone(line, "opening_savings", 10)
    opening.entries.create(envelope=other, amount=10)
    transfer = post_transfer(owner, source_id=card.pk, destination_id=target.pk, **entry(owner, 10))
    row = transfer.outgoing
    event = standalone(line, "transfer", -5, movement=row)
    event.effective_date, event.effective_time = row.effective_date, row.effective_time
    event.save()
    credit = event.entries.create(envelope=other, amount=5)
    assert verify() == "checked=2 mismatches=0"
    if problem == "credit_only":
        event.entries.filter(envelope=line.envelope).delete()
    else:
        credit.amount = 6 if problem == "unequal" else -5
        credit.save()
    with pytest.raises(CommandError, match="invalid_allocations=1"):
        verify()


@pytest.mark.parametrize("field", ["subcategory", "envelope_version"])
def test_purchase_excludes_foreign_envelope_metadata(field):
    line = purchase()
    budget = line.envelope.budget
    day = line.movement.effective_date
    foreign = create_envelope(
        create_user("other_metadata_example"),
        revision=0,
        draft=EnvelopeDraft(
            name="Кафе",
            envelope_type="everyday",
            icon_id="food-cart",
            color_id="17",
            subcategories=[{"name": "Кофе", "icon_id": "food-basket", "archived": False}],
        ),
    )
    assert line.envelope_id in balances(budget)
    assert _events(budget, day, day).filter(pk=line.movement_id).exists()
    value = foreign.subcategories.get() if field == "subcategory" else foreign.versions.get()
    # Check readers while the composite foreign key is deferred, then force its validation.
    with (
        pytest.raises(IntegrityError, match="transactions_(child|version)_parent_fk"),
        transaction.atomic(),
    ):
        ExpenseLine.objects.filter(pk=line.pk).update(**{field: value})
        assert line.envelope_id not in balances(budget)
        assert not _events(budget, day, day).filter(pk=line.movement_id).exists()
        with pytest.raises(CommandError, match="checked=1 mismatches=1"):
            verify()
        connection.check_constraints()


def test_purchase_always_requires_line():
    purchase()
    with pytest.raises(IntegrityError), transaction.atomic():
        FundingEvent.objects.filter(kind="expense").update(line=None)


@pytest.mark.django_db(transaction=True)
def test_cannot_downgrade_standalone_allocations(allocate):
    allocate(purchase().envelope, 10)
    # Exercise the older standalone guard with data representable before 3.5.
    TransactionRevision.objects.all().delete()
    ExpenseLine.objects.update(envelope_version=None)
    with pytest.raises(IrreversibleError, match="standalone"), transaction.atomic():
        MigrationExecutor(connection).migrate(
            [("envelopes", "0003_fundingevent_envelopeentry_and_more")]
        )


@pytest.mark.parametrize("included", [True, False])
def test_funding_verification_uses_original_inclusion(included, django_assert_num_queries):
    line = purchase(included=included)
    Account.objects.update(include_in_budget=not included)
    with django_assert_num_queries(1):
        assert verify() == "checked=1 mismatches=0"
    ExpenseLine.objects.filter(pk=line.pk).update(outside_budget=included)
    with pytest.raises(CommandError, match="checked=1 mismatches=1"):
        verify()


@pytest.mark.parametrize(
    "kind,amount",
    [
        ("expense", 12),
        ("expense", -12),
        ("allocation", 12),
        ("allocation", -12),
        ("allocation", 13),
    ],
)
def test_envelope_entry_amount_and_sign(kind, amount):
    purchase()
    EnvelopeEntry.objects.filter(event__kind=kind).update(amount=amount)
    with pytest.raises(CommandError, match="checked=1 mismatches=1"):
        verify()


@pytest.mark.parametrize(
    "problem",
    [
        "no_debit",
        "no_topup",
        "no_entry",
        "extra_entry",
        "wrong_target",
        "owner",
        "time",
        "revision",
    ],
)
def test_broken_funding_links_even_when_cash_balances_match(problem):
    line = purchase()
    other = create_user("unrelated_example").budget
    foreign = create_envelope(
        other.owner,
        revision=0,
        draft=EnvelopeDraft(
            name="Кафе", envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )
    debit = line.funding_events.get(kind="expense")
    if problem == "no_debit":
        debit.delete()
    elif problem == "no_topup":
        line.funding_events.get(kind="allocation").delete()
    elif problem == "no_entry":
        line.funding_events.get(kind="allocation").entries.all().delete()
    elif problem == "extra_entry":
        debit.entries.create(envelope=foreign, amount=-1)
    elif problem == "wrong_target":
        debit.entries.update(envelope=foreign)
    elif problem == "owner":
        FundingEvent.objects.update(budget=other)
    elif problem == "time":
        FundingEvent.objects.update(effective_time=time(11))
    else:
        FundingEvent.objects.update(budget_revision=99)
    with pytest.raises(CommandError, match="checked=1 mismatches=1"):
        verify()
