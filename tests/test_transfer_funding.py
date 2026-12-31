"""US-09. Transfers preserve assignments except for explicit funding instructions."""

from datetime import date
from decimal import Decimal
from io import StringIO

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.http import Http404
from test_standalone_funding import envelope
from test_transaction_corrections import DAY, apply_change, delete, edit, entry, preview, revision

from access.services import create_user
from accounts.models import AccountType
from accounts.services import create_account, new_creation_key
from envelopes.funding import balances, position, spent
from envelopes.models import FundingEvent
from transactions.history import transaction_history
from transactions.models import TransactionRevision, Transfer
from transactions.transfers import post_transfer, preview_transfer

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner(client):
    user = create_user("transfer_funding_example")
    client.force_login(user)
    return user


def account(user, name, amount, kind="debit"):
    return create_account(
        user,
        name=name,
        account_type=kind,
        icon_id="finance-card",
        color_id="18",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=revision(user),
        include_in_total=kind != "savings",
    )


def assign(user, allocate, name, kind, amount):
    pk = envelope(user, name, kind)
    allocate(user.budget.envelopes.get(pk=pk), amount, day=DAY)
    return pk


def figures(rows):
    return {row["name"]: (Decimal(row["before"]), Decimal(row["after"])) for row in rows}


@pytest.mark.parametrize("kind", AccountType.values)
@pytest.mark.parametrize("other", AccountType.values)
def test_principal_round_trip_and_fee_have_independent_effects(
    owner, client, allocate, kind, other
):
    card = account(owner, "Карта", 50000, kind)
    deposit = account(owner, "Вклад", 0, other)
    vacation = assign(owner, allocate, "Отпуск", "savings", 20000)
    original = FundingEvent.objects.get().pk
    for source, target in [(card, deposit), (deposit, card)]:
        draft = dict(source_id=source.pk, destination_id=target.pk, **entry(owner, 20000))
        projection = preview_transfer(owner, **draft)
        assert projection.confirmation is None
        assert figures(projection.funding) == {
            "Средства в бюджете": (50000, 50000),
            "Не распределено": (30000, 30000),
        }
        transfer = post_transfer(owner, **draft)
        assert transfer.pk == post_transfer(owner, **draft).pk
        target.refresh_from_db()
        assert target.current_balance == (20000 if target.pk == deposit.pk else 50000)
        assert position(owner.budget).free == 30000
        assert balances(owner.budget) == {vacation: 20000}
    draft = dict(source_id=card.pk, destination_id=deposit.pk, fee=100, **entry(owner, 20000))
    assert figures(preview_transfer(owner, **draft).funding)["Не распределено"] == (30000, 29900)
    row = post_transfer(owner, **draft).outgoing
    assert position(owner.budget).free == 29900
    totals = transaction_history(owner, DAY, DAY).totals
    assert totals.income == 0 and totals.spending == 100
    assert figures(preview(client, row, delete(owner))["balances"])["Не распределено"] == (
        29900,
        30000,
    )
    apply_change(client, row, delete(owner))
    assert position(owner.budget).free == 30000
    assert FundingEvent.objects.get().pk == original
    assert transaction_history(owner, DAY, DAY).totals.spending == 0


def test_gap_respects_only_fee_changes(client, owner, allocate):
    card = account(owner, "Карта", 10000)
    deposit = account(owner, "Вклад", 0, "savings")
    vacation = assign(owner, allocate, "Отпуск", "savings", 30000)
    draft = dict(source_id=card.pk, destination_id=deposit.pk, **entry(owner, 2000))
    assert figures(preview_transfer(owner, **draft).funding)["Не хватает в бюджете"] == (
        20000,
        20000,
    )
    row = post_transfer(owner, **draft).outgoing
    data = edit(owner, card, 1000, destination_id=deposit.pk, fee="50")
    assert figures(preview(client, row, data)["balances"])["Не хватает в бюджете"] == (20000, 20050)
    apply_change(client, row, data)
    assert position(owner.budget).gap == 20050
    apply_change(client, row, delete(owner))
    assert position(owner.budget).gap == 20000 and balances(owner.budget) == {vacation: 30000}


def test_explicit_partial_move_and_fee_reversed_atomically(owner, client, allocate):
    card = account(owner, "Карта", 50000)
    deposit = account(owner, "Вклад", 0, "savings")
    rent = assign(owner, allocate, "Аренда", "required", 10000)
    vacation = envelope(owner, "Отпуск", "savings")
    draft = dict(
        source_id=card.pk,
        destination_id=deposit.pk,
        fee=50,
        fee_envelope_id=rent,
        source_envelope_id=rent,
        destination_envelope_id=vacation,
        envelope_amount=6000,
        **entry(owner, 10000),
    )
    token = preview_transfer(owner, **draft).confirmation
    assert token
    with pytest.raises(ValidationError):
        post_transfer(owner, **draft)
    with pytest.raises(ValidationError):
        post_transfer(owner, **(draft | {"envelope_amount": 5900}), confirmation=token)
    transfer = post_transfer(owner, **draft, confirmation=token)
    assert post_transfer(owner, **draft, confirmation=token).pk == transfer.pk
    with pytest.raises(ValidationError):
        post_transfer(owner, **(draft | {"fee_envelope_id": None}), confirmation=token)
    row = transfer.outgoing
    assert balances(owner.budget) == {rent: 3950, vacation: 6000}
    assert position(owner.budget).free == 40000
    assert spent(owner.budget, DAY.replace(day=1)) == {rent: 50}
    assert transaction_history(owner, DAY, DAY).totals.spending == 50
    assert call_command("verify_balances", stdout=StringIO()) == "checked=2 mismatches=0"
    data = edit(owner, card, 12000, destination_id=deposit.pk, fee=100)
    apply_change(client, row, data)
    assert balances(owner.budget) == {rent: 3900, vacation: 6000}
    assert position(owner.budget).free == 40000
    assert transaction_history(owner, DAY, DAY).totals.spending == 100
    assert call_command("verify_balances", stdout=StringIO()) == "checked=2 mismatches=0"
    apply_change(client, row, delete(owner))
    assert not Transfer.objects.exists()
    assert balances(owner.budget) == {rent: 10000}
    assert transaction_history(owner, DAY, DAY).totals.spending == 0
    card.refresh_from_db()
    deposit.refresh_from_db()
    assert card.current_balance == 50000 and deposit.current_balance == 0
    revisions = TransactionRevision.objects.filter(transaction_uuid=row.transaction_uuid)
    assert revisions.count() == 3
    assert len(revisions.get(action="delete").before["funding"]) == 2


def test_destination_cannot_pay_increased_fee_with_transfer_itself(owner, client, allocate):
    from test_transaction_corrections import url

    card = account(owner, "Карта", 5000)
    deposit = account(owner, "Вклад", 0, "savings")
    food = assign(owner, allocate, "Продукты", "everyday", 1000)
    reserve = assign(owner, allocate, "Резерв", "everyday", 100)
    draft = dict(
        source_id=card.pk,
        destination_id=deposit.pk,
        source_envelope_id=food,
        destination_envelope_id=reserve,
        envelope_amount=1000,
        fee_envelope_id=reserve,
        **entry(owner, 1000),
    )
    with pytest.raises(ValidationError):
        preview_transfer(owner, **draft, fee=500)
    row = post_transfer(owner, **draft, fee=100).outgoing
    data = edit(owner, card, 1000, destination_id=deposit.pk, fee=500)
    assert client.post(url(row), data).status_code == 400
    assert balances(owner.budget)[reserve] == 1000
    apply_change(client, row, data | {"fee": 50})
    assert balances(owner.budget)[reserve] == 1050


def test_instruction_validates_combined_funds_and_ownership(owner, allocate):
    source = account(owner, "Основной", 30000)
    dest = account(owner, "Второй", 0)
    food = assign(owner, allocate, "Продукты", "everyday", 6000)
    foreign = envelope(create_user("other_transfer_example"), "Чужой")
    draft = dict(
        source_id=source.pk,
        destination_id=dest.pk,
        source_envelope_id=food,
        envelope_amount=6000,
        **entry(owner, 10000),
    )
    for patch in (
        {"fee": 1, "fee_envelope_id": food},
        {"destination_envelope_id": foreign},
        {"source_envelope_id": foreign},
        {"destination_envelope_id": food},
        {"envelope_amount": 6001},
        {"amount": 5999},
    ):
        with pytest.raises((ValidationError, Http404)):
            post_transfer(owner, **(draft | patch))
    assert not Transfer.objects.exists()
    assert balances(owner.budget) == {food: 6000}
    post_transfer(owner, **draft)
    assert position(owner.budget).free == 30000
    assert balances(owner.budget) == {food: 0}
