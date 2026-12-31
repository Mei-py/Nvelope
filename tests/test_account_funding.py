"""US-08 and US-10. Opening corrections, deletion and retained account history."""

from datetime import time
from uuid import uuid4

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from test_account_lifecycle_views import url
from test_account_opening_view import ORIGINAL_DATE, add_account, draft, opening_url
from test_account_save import draft as create_draft
from test_standalone_funding import envelope, revision, submission

from access.services import create_user
from accounts import confirmations
from accounts.models import AccountMovement
from accounts.selectors import account_totals
from envelopes.allocations import allocate, opening_savings
from envelopes.funding import balances, position
from envelopes.models import EnvelopeEntry
from transactions.models import TransactionRevision
from transactions.reconciliation import post_reconciliation
from transactions.services import post_expense, post_income
from transactions.transfers import post_transfer

pytestmark = pytest.mark.django_db


def setup_savings(user):
    card = add_account(user, "Карта", 10000)
    deposit = add_account(user, "Вклад", 40000, account_type="savings", include_in_total=False)
    vacation = envelope(user, "Отпуск", "savings")
    opening_savings(user, destinations={vacation: 30000}, **submission(user))
    return card, deposit, vacation


@pytest.fixture
def savings(client):
    user = create_user("savings_example")
    client.force_login(user)
    return setup_savings(user)


def posting(user, amount):
    return dict(
        amount=amount,
        submission_key=uuid4(),
        revision=revision(user),
        effective_date=ORIGINAL_DATE,
        effective_time=time(10),
    )


def figures(cash, assigned, free, gap):
    return {
        k: f"{value:,} ₽".replace(",", " ")
        for k, value in dict(cash=cash, assigned=assigned, free=free, gap=gap).items()
    }


def check_projection(response, before, after):
    assert response.status_code == 200, response.content
    payload = response.json()["funding"]
    assert payload["has_gap"] is (after["gap"] != "0 ₽")
    for direction, expected in (("before", before), ("after", after)):
        assert {k: " ".join(v.split()) for k, v in payload[direction].items()} == expected


INITIAL = figures(50000, 30000, 20000, 0)


def test_creation_preview_discards_funding_if_revision_changes_during_read(
    client, savings, monkeypatch
):
    card, _, _ = savings
    data = create_draft(client)
    original = confirmations.position

    def concurrent_read(budget):
        state = original(budget)
        post_income(budget.owner, account_id=card.pk, **posting(budget.owner, 100))
        return state

    monkeypatch.setattr(confirmations, "position", concurrent_read)
    response = client.post(reverse("validate_account_create"), data)
    assert response.status_code == 409
    assert "funding" not in response.json()
    assert original(card.budget).cash == 50100


def test_opening_preview_counts_hidden_savings_and_never_assigns_them(client, savings):
    card, _, vacation = savings
    data = create_draft(
        client,
        name="Второй вклад",
        account_type="savings",
        opening_amount="40000",
        include_in_total="",
    )
    validation = reverse("validate_account_create")
    check_projection(client.post(validation, data), INITIAL, figures(90000, 30000, 60000, 0))
    assert "funding" not in client.post(validation, data | {"opening_amount": "-1"}).json()
    assert position(card.budget).cash == 50000
    for _ in range(2):
        assert client.post(reverse("account_create"), data).status_code == 200
    totals = account_totals(card.budget.accounts.all())
    assert (totals.total, totals.budget) == (10000, 90000)
    assert balances(card.budget) == {vacation: 30000}
    assert position(card.budget).free == 60000


@pytest.mark.parametrize(
    ("amount", "after"),
    [(15000, figures(25000, 30000, 0, 5000)), (25000, figures(35000, 30000, 5000, 0))],
)
def test_opening_correction_preserves_savings_and_updates_only_original_movement(
    client, savings, amount, after
):
    card, deposit, vacation = savings
    user = card.budget.owner
    opening = deposit.movements.get()
    original = list(EnvelopeEntry.objects.values())
    endpoint = opening_url(deposit)
    data = draft(
        client, deposit, opening_amount=str(amount), opening_date=ORIGINAL_DATE.isoformat()
    )
    proposal = client.post(endpoint, data)
    check_projection(proposal, INITIAL, after)
    assert proposal.json()["after"]["total"].split() == ["10", "000", "₽"]
    assert deposit.movements.get().amount == 40000
    confirmed = data | {"confirmation": proposal.json()["confirmation"]}
    assert client.post(endpoint, confirmed).status_code == 200
    assert client.post(endpoint, confirmed).status_code == 409
    opening.refresh_from_db()
    assert deposit.movements.get().pk == opening.pk and opening.amount == amount
    assert AccountMovement.objects.count() == 2
    assert list(EnvelopeEntry.objects.values()) == original
    assert (
        TransactionRevision.objects.filter(
            transaction_uuid=opening.transaction_uuid, action="edit"
        ).count()
        == 1
    )
    if amount == 15000:
        with pytest.raises(ValidationError):
            allocate(user, envelope_id=vacation, amount=1, **submission(user))
        data["opening_amount"] = "20000"
        data["edit_token"] = client.get(endpoint).json()["edit_token"]
        preview = client.post(endpoint, data)
        check_projection(preview, after, figures(30000, 30000, 0, 0))
        data["confirmation"] = preview.json()["confirmation"]
        assert client.post(endpoint, data).status_code == 200
        assert not position(card.budget).blocked


def deletion(client, deposit):
    state = client.get(url(deposit))
    data = dict(action="delete", revision=state.json()["revision"])
    proposal = client.post(url(deposit), data)
    assert state.json()["funding"] == proposal.json()["funding"]
    check_projection(proposal, INITIAL, figures(10000, 30000, 0, 20000))
    return data | {"confirmation": proposal.json()["confirmation"]}


def test_deletion_gap_persists_until_income_and_does_not_consume_assignments(client, savings):
    card, deposit, vacation = savings
    user = card.budget.owner
    original = list(EnvelopeEntry.objects.values())
    confirmed = deletion(client, deposit)
    assert position(card.budget).free == 20000
    assert client.post(url(deposit), confirmed).status_code == 200
    assert client.post(url(deposit), confirmed).status_code == 404
    assert AccountMovement.objects.get().account_id == card.pk
    assert list(EnvelopeEntry.objects.values()) == original
    current = position(card.budget)
    assert (current.free, current.gap) == (0, 20000) and current.blocked
    with pytest.raises(ValidationError):
        allocate(user, envelope_id=vacation, amount=1, **submission(user))
    for income, gap, free in [(5000, 15000, 0), (16000, 0, 1000)]:
        post_income(user, account_id=card.pk, **posting(user, income))
        current = position(card.budget)
        assert (current.gap, current.free, current.blocked) == (gap, free, bool(gap))
    assert balances(card.budget) == {vacation: 30000}


@pytest.mark.parametrize("activity", ["match", "transfer", "purchase"])
def test_account_activity_invalidates_old_confirmation_and_keeps_archive_history(
    client, savings, activity
):
    card, deposit, vacation = savings
    user = card.budget.owner
    removal = deletion(client, deposit)
    opening = draft(client, deposit, opening_amount="15000")
    opening["confirmation"] = client.post(opening_url(deposit), opening).json()["confirmation"]
    spent = 20000 if activity == "purchase" else 0
    if activity == "match":
        post_reconciliation(
            user,
            account_id=deposit.pk,
            observed_balance=40000,
            submission_key=uuid4(),
            revision=revision(user),
        )
    else:
        if spent:
            post_expense(user, account_id=deposit.pk, envelope_id=vacation, **posting(user, spent))
        post_transfer(
            user, source_id=deposit.pk, destination_id=card.pk, **posting(user, 40000 - spent)
        )
    endpoint = url(deposit)
    assert client.post(endpoint, removal).status_code == 409
    assert client.post(opening_url(deposit), opening).status_code == 409
    state = client.get(endpoint).json()
    assert state["action"] == "archive"
    if activity == "match":
        assert state["blocked"]
        return
    original = list(deposit.movements.order_by("pk").values())
    expected = figures(50000 - spent, 30000 - spent, 20000, 0)
    for action in ("archive", "restore"):
        data = dict(action=action, revision=revision(user))
        preview = client.post(endpoint, data)
        check_projection(preview, expected, expected)
        assert (
            client.post(
                endpoint, data | {"confirmation": preview.json()["confirmation"]}
            ).status_code
            == 200
        )
        assert list(deposit.movements.order_by("pk").values()) == original
        assert position(card.budget).free == 20000
        assert balances(card.budget) == {vacation: 30000 - spent}
