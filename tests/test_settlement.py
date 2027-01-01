"""US-03. Settle a current deficit independently of the original expense (D407)."""

import json
from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse
from test_multisource import funded, values
from test_standalone_funding import envelope
from test_transaction_corrections import DAY, account, apply_change, delete, entry, revision

from access.services import create_user
from envelopes import settlement
from envelopes.funding import balances, position
from transactions.history import transaction_history
from transactions.services import post_expense

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner(client):
    user = create_user("settlement_example")
    client.force_login(user)
    return user


def deferred(owner, allocate, opening=2000):
    card = account(owner, opening=opening)
    food = envelope(owner, "Продукты")
    fun = funded(owner, allocate, "Досуг", 1200)
    clothes = funded(owner, allocate, "Одежда", 800)
    purchase = post_expense(
        owner, account_id=card.pk, envelope_id=food, defer_coverage=True, **entry(owner, 1000)
    )
    return card, purchase, food, fun, clothes


def draft(client, url, parts):
    result = client.get(url).json()
    return {
        "revision": result["revision"],
        "submission_key": result["submission_key"],
        "contributions": json.dumps(parts),
    }


def test_partial_settlement_retry_stale_draft_and_purchase_deletion(
    client, owner, allocate, monkeypatch
):
    card, purchase, food, fun, clothes = deferred(owner, allocate)
    url = reverse("settle_deficit", args=[food])
    assert position(owner.budget).gap == 1000
    data = draft(client, url, {fun: "300", clothes: "200"})
    stale = draft(client, url, {fun: "100"})
    with monkeypatch.context() as patch:
        patch.setattr(settlement, "lock_budget", lambda _: pytest.fail("Preview took a write lock"))
        assert client.post(url, data | {"preview": "1"}).status_code == 200
    assert revision(owner) == int(data["revision"])
    for _ in range(2):
        assert client.post(url, data).json()["ok"]
    assert client.post(url, stale).status_code == 409
    changed = data | {"contributions": json.dumps({fun: "200"})}
    assert client.post(url, changed).status_code == 400
    assert balances(owner.budget) == {food: -500, fun: 900, clothes: 600}
    assert position(owner.budget).gap == 500
    assert Decimal(client.get(url).json()["amount"]) == 500
    rest = draft(client, url, {fun: "500"})
    for _ in range(2):
        assert client.post(url, rest).json()["ok"]
    assert client.get(url).status_code == 400
    card.refresh_from_db()
    assert card.current_balance == 1000 and card.movements.count() == 2
    assert transaction_history(owner, DAY, DAY).totals.spending == 1000
    assert balances(owner.budget) == {food: 0, fun: 400, clothes: 600}
    assert call_command("verify_balances", stdout=StringIO()) == "checked=1 mismatches=0"
    apply_change(client, purchase, delete(owner))
    assert balances(owner.budget) == {food: 1000, fun: 400, clothes: 600}
    assert call_command("verify_balances", stdout=StringIO()) == "checked=1 mismatches=0"


@pytest.mark.parametrize("donation", [0, 500])
def test_free_preview_matches_saved_settlement(client, owner, allocate, donation):
    _, _, food, fun, _ = deferred(owner, allocate, opening=4000)
    assert position(owner.budget).free == 1000
    url = reverse("settle_deficit", args=[food])
    parts = {0: "500"}
    if donation:
        parts[fun] = str(donation)
    data = draft(client, url, parts)
    plan = client.post(url, data | {"preview": "1"}).json()["sources"]
    assert client.post(url, data).json()["ok"]
    assert balances(owner.budget)[food] == donation - 500
    assert values(plan, "after")[0] == position(owner.budget).free == 1000 + donation


def test_invalid_sources_ownership_and_csrf(client, owner, allocate):
    card, _, food, fun, clothes = deferred(owner, allocate)
    url = reverse("settle_deficit", args=[food])
    other = create_user("settlement_other")
    foreign = envelope(other, "Чужой")
    data = draft(client, url, {fun: "500"})
    before = revision(owner)
    guarded = Client(enforce_csrf_checks=True)
    guarded.force_login(owner)
    assert guarded.post(url, data).status_code == 403
    # The target is absent from the eligible donor list, just like a foreign source.
    self_transfer = json.dumps({food: "100"})
    assert client.post(url, data | {"contributions": self_transfer}).status_code == 404
    for parts in ({}, {0: "0.01"}, {clothes: "801"}, {fun: "1000.01"}):
        assert client.post(url, data | {"contributions": json.dumps(parts)}).status_code == 400
    mixed = json.dumps({fun: "500", foreign: "1"})
    assert client.post(url, data | {"contributions": mixed}).status_code in (400, 404)
    client.force_login(other)
    assert client.get(url).status_code == 404
    assert client.post(url, data).status_code == 404
    assert revision(owner) == before
    assert card.movements.count() == 2
    assert balances(owner.budget) == {food: -1000, fun: 1200, clothes: 800}


def test_required_source_needs_confirmation_even_when_mixed_with_free(client, owner, allocate):
    card, _, food, fun, clothes = deferred(owner, allocate, opening=4000)
    rent = funded(owner, allocate, "Аренда", 500, "required")
    url = reverse("settle_deficit", args=[food])
    data = draft(client, url, {0: "500", rent: "500"})
    assert client.post(url, data).status_code == 400
    assert balances(owner.budget)[food] == -1000
    assert client.post(url, data | {"confirm_required": "1"}).json()["ok"]
    assert balances(owner.budget) == {food: 0, fun: 1200, clothes: 800, rent: 0}
    assert card.movements.count() == 2


def test_second_assignment_failure_rolls_back_first_and_allows_retry(
    client, owner, allocate, monkeypatch
):
    _, _, food, fun, clothes = deferred(owner, allocate)
    url = reverse("settle_deficit", args=[food])
    data = draft(client, url, {fun: "300", clothes: "200"})
    original = settlement.record_assignment
    calls = 0

    def interrupt(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("interrupted assignment")
        return original(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(settlement, "record_assignment", interrupt)
        with pytest.raises(RuntimeError, match="interrupted assignment"):
            client.post(url, data)
    assert balances(owner.budget) == {food: -1000, fun: 1200, clothes: 800}
    assert revision(owner) == int(data["revision"])
    assert client.post(url, data).json()["ok"]
    assert balances(owner.budget) == {food: -500, fun: 900, clothes: 600}
