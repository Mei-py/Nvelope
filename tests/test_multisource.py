"""US-03. Linked coverage, proportional proposals and editable source returns (D418)."""

import json
from decimal import Decimal
from io import StringIO

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.http import Http404
from django.urls import reverse
from test_standalone_funding import envelope
from test_transaction_corrections import (
    DAY,
    account,
    apply_change,
    delete,
    edit,
    entry,
    preview,
    revision,
    url,
)

from access.services import create_user
from envelopes.funding import balances, position, read_month, spent
from envelopes.lifecycle import confirm_lifecycle, preview_lifecycle
from envelopes.models import Envelope
from transactions.history import transaction_history
from transactions.models import TransactionRevision
from transactions.services import post_expense, post_income, preview_expense

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner(client):
    user = create_user("coverage_example")
    client.force_login(user)
    return user


def funded(owner, allocate, name, amount, kind="discretionary"):
    pk = envelope(owner, name, kind)
    allocate(owner.budget.envelopes.get(pk=pk), amount, day=DAY)
    return pk


def values(plan, key="amount"):
    return {int(i["id"]): Decimal(i[key]) for i in plan["items"] if Decimal(i[key])}


@pytest.fixture
def purchase(owner, allocate):
    card = account(owner, opening=4000)
    food = funded(owner, allocate, "Продукты", 1000, "everyday")
    fun = funded(owner, allocate, "Развлечения", 1500)
    clothes = funded(owner, allocate, "Одежда", 1000)
    data = dict(
        account_id=card.pk,
        envelope_id=food,
        **entry(owner, 3000),
        contributions={0: Decimal(500), fun: Decimal(1000), clothes: Decimal(500)},
    )
    return card, food, fun, clothes, data


@pytest.mark.parametrize(
    ("amount", "parts"),
    [
        ("3000", ("1500", "900", "600")),
        ("0.01", ("0.01", "0", "0")),
        ("0.02", ("0.01", "0.01", "0")),
        ("0.03", ("0.01", "0.01", "0.01")),
    ],
)
def test_suggest_proportional_kopecks_only_within_priority(owner, allocate, amount, parts):
    card = account(owner, opening=11500)
    food = envelope(owner, "Продукты")
    leisure = funded(owner, allocate, "Развлечения", 5000)
    clothes = funded(owner, allocate, "Одежда", 3000)
    cafe = funded(owner, allocate, "Кафе", 2000)
    funded(owner, allocate, "Транспорт", 1000, "everyday")
    data = dict(account_id=card.pk, envelope_id=food, **entry(owner, Decimal(amount) + 500))
    result = preview_expense(owner, **data).funding
    plan = result["sources"]
    proposed = values(plan, "suggested")
    assert proposed[0] == 500
    assert [proposed.get(pk, 0) for pk in (leisure, clothes, cafe)] == list(map(Decimal, parts))
    assert sum(proposed.values()) == data["amount"]
    assert not values(plan) and not result["can_save"]
    assert revision(owner) == data["revision"]
    assert card.movements.count() == 1


def test_equal_remainders_use_stable_id_before_next_priority(owner, allocate):
    card = account(owner, opening=300)
    food = envelope(owner, "Продукты")
    first = funded(owner, allocate, "Яхта", 100)
    second = funded(owner, allocate, "Аттракционы", 100)
    third = funded(owner, allocate, "Транспорт", 100, "everyday")
    for amount, expected in (
        ("0.01", {first: Decimal("0.01")}),
        ("201", {first: 100, second: 100, third: 1}),
    ):
        plan = preview_expense(owner, account_id=card.pk, envelope_id=food, **entry(owner, amount))
        assert values(plan.funding["sources"], "suggested") == expected


def test_partial_free_preview_matches_purchase_and_correction(owner, client):
    card = account(owner, opening=3000)
    food = envelope(owner, "Продукты")
    data = dict(
        account_id=card.pk,
        envelope_id=food,
        contributions={0: Decimal(500)},
        **entry(owner, 1000),
    )
    projection = preview_expense(owner, **data).funding
    row = post_expense(owner, **data)
    assert balances(owner.budget)[food] == -500
    assert values(projection["sources"], "after")[0] == position(owner.budget).free == 2000

    change = edit(owner, card, 1500, contributions=json.dumps({0: "200"}))
    plan = preview(client, row, change)["sources"]
    apply_change(client, row, change)
    assert balances(owner.budget)[food] == -800
    assert values(plan, "after")[0] == position(owner.budget).free == 1500


def test_journal_replay_and_default_return(owner, client, purchase):
    card, food, fun, clothes, data = purchase
    budget = owner.budget
    child = Envelope.objects.get(pk=food).subcategories.create(name="Фрукты", icon_id="home-house")
    data["subcategory_id"] = child.pk
    projection = preview_expense(owner, **data).funding
    assert projection["after"] == projection["gap_after"] == projection["free_after"] == 0
    row = post_expense(owner, **data)
    assert post_expense(owner, **data).pk == row.pk
    with pytest.raises(ValidationError):
        post_expense(owner, **(data | {"contributions": {fun: 1500, clothes: 500}}))
    assert card.movements.count() == 2 and row.expense_lines.count() == 1
    assert balances(budget) == {food: 0, fun: 500, clothes: 500}
    assert transaction_history(owner, DAY, DAY).totals.spending == 3000
    assert spent(budget, DAY.replace(day=1)) == {food: 3000}
    month = read_month(Envelope.objects.get(pk=fun), DAY.replace(day=1))
    assert month.spent == 0
    donor = next(m for m in month.movements if m.amount < 0)
    assert donor.type == "reallocation" and donor.subcategory_id is None
    assert call_command("verify_balances", stdout=StringIO()) == "checked=1 mismatches=0"
    change = edit(owner, card, 2000)
    plan = preview(client, row, change)["sources"]
    assert plan["mode"] == "return" and plan["ready"]
    assert values(plan) == {clothes: 500, fun: 500}
    apply_change(client, row, change)
    assert balances(budget) == {food: 0, fun: 1000, clothes: 1000}
    assert position(budget).free == 0
    apply_change(client, row, edit(owner, card, 1200))
    assert balances(budget) == {food: 0, fun: 1500, clothes: 1000}
    assert position(budget).free == 300
    assert transaction_history(owner, DAY, DAY).totals.spending == 1200
    apply_change(client, row, delete(owner))
    assert balances(budget) == {food: 1000, fun: 1500, clothes: 1000}
    assert position(budget).cash == 4000 and position(budget).free == 500
    assert TransactionRevision.objects.filter(transaction_uuid=row.transaction_uuid).count() == 4
    assert call_command("verify_balances", stdout=StringIO()) == "checked=1 mismatches=0"


def test_editable_return_is_signed_and_bounded(owner, client, purchase):
    card, food, fun, clothes, data = purchase
    row = post_expense(owner, **data)
    change = edit(owner, card, 2000)
    token = preview(client, row, change)["confirmation"]
    for split in ({fun: "999.99"}, {fun: "500", clothes: "500.01"}, {food: "1000"}):
        attempt = change | {"contributions": json.dumps(split)}
        response = client.post(url(row), attempt)
        if response.status_code == 200:
            proposal = response.json()
            assert not proposal["sources"]["ready"]
            response = client.post(url(row), attempt | {"confirmation": proposal["confirmation"]})
        assert response.status_code in (400, 404)
    custom = change | {"contributions": json.dumps({fun: "1000"})}
    assert client.post(url(row), custom | {"confirmation": token}).status_code == 400
    assert balances(owner.budget) == {food: 0, fun: 500, clothes: 500}
    apply_change(client, row, custom)
    assert balances(owner.budget) == {food: 0, fun: 1500, clothes: 500}
    change = edit(owner, card, 1700)
    assert values(preview(client, row, change)["sources"]) == {clothes: 300}
    apply_change(client, row, change)
    assert balances(owner.budget) == {food: 0, fun: 1500, clothes: 800}


def test_return_reverses_later_free_top_up_before_original_donor(owner, client, allocate):
    card = account(owner, opening=200)
    food = envelope(owner, "Продукты")
    fun = funded(owner, allocate, "Развлечения", 100)
    row = post_expense(
        owner,
        account_id=card.pk,
        envelope_id=food,
        contributions={fun: Decimal(100)},
        **entry(owner, 100),
    )
    apply_change(client, row, edit(owner, card, 200, coverage="free"))
    assert position(owner.budget).free == 0
    change = edit(owner, card, 100)
    assert values(preview(client, row, change)["sources"]) == {0: 100}
    apply_change(client, row, change)
    assert position(owner.budget).free == 100
    assert balances(owner.budget) == {food: 0, fun: 0}
    assert call_command("verify_balances", stdout=StringIO()) == "checked=1 mismatches=0"


def test_move_to_donor_restores_its_original_contribution_first(owner, client, purchase):
    card, food, fun, clothes, data = purchase
    row = post_expense(owner, **data)
    apply_change(client, row, edit(owner, card, 1500, purpose=f"envelope:{fun}"))
    assert balances(owner.budget) == {food: 1000, fun: 0, clothes: 1000}
    assert position(owner.budget).free == 500
    assert spent(owner.budget, DAY.replace(day=1)) == {fun: 1500}


def test_partial_coverage_survives_independent_settlement(owner, client, purchase, allocate):
    card, food, fun, clothes, data = purchase
    row = post_expense(owner, **(data | {"contributions": {fun: Decimal(1500)}}))
    assert row.expense_lines.get().deferred
    assert balances(owner.budget) == {food: -500, clothes: 1000, fun: 0}
    post_income(owner, account_id=card.pk, **entry(owner, 500))
    allocate(Envelope.objects.get(pk=food), 500, day=DAY)
    apply_change(client, row, delete(owner))
    assert balances(owner.budget) == {food: 1500, clothes: 1000, fun: 1500}
    assert position(owner.budget).free == 500


def test_required_source_needs_explicit_consent(owner, allocate):
    card = account(owner)
    food = envelope(owner, "Продукты")
    rent = funded(owner, allocate, "Аренда", 1000, "required")
    data = dict(
        account_id=card.pk,
        envelope_id=food,
        contributions={rent: Decimal(500)},
        **entry(owner, 500),
    )
    projection = preview_expense(owner, **data).funding
    assert not projection["sources"]["ready"] and not projection["can_save"]
    with pytest.raises(ValidationError):
        post_expense(owner, **data)
    assert card.movements.count() == 1
    post_expense(owner, **data, confirm_required=True)
    assert balances(owner.budget) == {rent: 500, food: 0}


def test_invalid_stale_and_foreign_sources_never_change_journal(owner, purchase, client):
    card, food, fun, clothes, data = purchase
    foreign = envelope(create_user("other_coverage_example"), "Чужой")
    for split in ({foreign: 1}, {food: 1}, {fun: 1501}, {0: 501}, {fun: 1500, clothes: 501}):
        with pytest.raises((Http404, ValidationError)):
            post_expense(owner, **(data | {"contributions": split}))
    for raw in ("[]", '{"0":"1","0":"2"}', '{"0":"100.001"}', '{"0":"-1"}'):
        body = data | {"contributions": raw, "effective_time": "10:00"}
        assert client.post(reverse("expense"), body).status_code == 422
    envelope(owner, "Новый")
    with pytest.raises(ValidationError):
        post_expense(owner, **data)
    assert card.movements.count() == 1
    assert balances(owner.budget) == {food: 1000, fun: 1500, clothes: 1000}


@pytest.fixture
def archived_donor(owner, purchase):
    card, food, fun, clothes, data = purchase
    row = post_expense(
        owner, **(data | {"contributions": {fun: Decimal(1000), clothes: Decimal(1000)}})
    )
    params = dict(action="archive", revision=revision(owner))
    token = preview_lifecycle(owner, clothes, **params).confirmation
    confirm_lifecycle(owner, clothes, confirmation=token, **params)
    return card, food, fun, clothes, row


def test_archived_source_is_unavailable_for_new_contributions(owner, archived_donor):
    card, food, fun, clothes, _ = archived_donor
    data = dict(
        account_id=card.pk,
        envelope_id=food,
        **entry(owner, 100),
        contributions={clothes: Decimal(100)},
    )
    with pytest.raises((Http404, ValidationError)):
        post_expense(owner, **data)
    assert balances(owner.budget) == {food: 0, fun: 500, clothes: 0}
    assert card.movements.count() == 2


def test_return_skips_archived_latest_donor(owner, client, archived_donor):
    card, food, fun, clothes, row = archived_donor
    change = edit(owner, card, 2500)
    plan = preview(client, row, change)["sources"]
    assert values(plan) == {fun: 500}
    assert plan["ready"]
    assert client.post(
        url(row), change | {"contributions": json.dumps({clothes: "500"})}
    ).status_code in (400, 404)
    apply_change(client, row, change)
    assert balances(owner.budget) == {food: 0, fun: 1000, clothes: 0}
    assert position(owner.budget).free == 500


def test_failed_revision_rolls_back_all_sources(owner, purchase, monkeypatch):
    card, food, fun, clothes, data = purchase

    def fail(*args, **kwargs):
        raise RuntimeError("revision insert")

    monkeypatch.setattr("transactions.services.record_revision", fail)
    with pytest.raises(RuntimeError, match="revision insert"):
        post_expense(owner, **data)
    assert revision(owner) == data["revision"]
    assert card.movements.count() == 1
    assert balances(owner.budget) == {food: 1000, fun: 1500, clothes: 1000}
    assert position(owner.budget).cash == 4000
