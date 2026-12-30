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
from envelopes.funding import read_month
from envelopes.models import EnvelopeEntry, FundingEvent
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.models import ExpenseLine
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
        use_free=included,
    )
    return movement.expense_lines.get()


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


def test_purchase_always_requires_line():
    purchase()
    with pytest.raises(IntegrityError), transaction.atomic():
        FundingEvent.objects.filter(kind="expense").update(line=None)


@pytest.mark.django_db(transaction=True)
def test_cannot_downgrade_standalone_allocations(allocate):
    allocate(purchase().envelope, 10)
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
