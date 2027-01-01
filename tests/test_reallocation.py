"""Block 6. Exercise the signed preview and confirmation through the owner endpoints."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import reverse
from test_standalone_funding import account, envelope, revision
from test_transaction_corrections import entry

from access.models import UserPreferences
from access.services import create_user
from categories.models import SpendingType
from categories.services import create_category
from envelopes.funding import balances, position
from envelopes.models import Envelope, FundingEvent, PaymentSchedule
from envelopes.payments import create_payment
from transactions.models import ExpenseLine
from transactions.services import post_expense

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner(client):
    user = create_user("move_example")
    client.force_login(user)
    return user


def seed(owner, allocate, name, amount, kind="everyday"):
    pk = envelope(owner, name, kind)
    allocate(Envelope.objects.get(pk=pk), amount)
    return pk


def post(client, route, data=None, status=200):
    response = client.post(reverse("reallocation_" + route), data or {})
    assert response.status_code == status, response.content
    if status == 200:
        return response.json()


def draft(client, source, **values):
    start = post(client, "start")
    return dict(
        key=start["key"],
        revision=start["revision"],
        period=start["period"],
        source=source,
        **values,
    )


def confirm(client, preview, *, ack=False, status=200):
    data = {"token": preview["token"]}
    if ack:
        data["ack"] = "1"
    result = post(client, "confirm", data, status)
    if status == 200:
        assert result["ok"]


@pytest.mark.parametrize(
    ("amount", "after", "free"), [(500, -1000, 2500), (1500, 0, 3500), (3000, 1500, 3500)]
)
def test_negative_destination_counts_only_new_positive_funds(
    owner, client, allocate, amount, after, free
):
    card = account(owner, "Карта", 11500)
    source = seed(owner, allocate, "Отпуск", 5000, "savings")
    seed(owner, allocate, "Здоровье", 3000, "reserve")
    food = envelope(owner, "Продукты")
    post_expense(
        owner, account_id=card.pk, envelope_id=food, defer_coverage=True, **entry(owner, 1500)
    )
    assert position(owner.budget).free == 2000
    data = draft(client, source) | {f"amount_{food}": amount}
    preview = post(client, "preview", data)
    assert preview["deficit"] == max(0, -after) * 100
    assert preview["free"] == free * 100
    assert balances(owner.budget)[food] == -1500
    confirm(client, preview)
    assert balances(owner.budget)[food] == after
    assert position(owner.budget).cash == 10000
    assert position(owner.budget).free == free
    assert ExpenseLine.objects.count() == 1
    assert card.movements.count() == 2


@pytest.mark.parametrize(
    ("release", "gap", "free"), [(0, 3000, 0), (2000, 1000, 0), (3000, 0, 0), (4000, 0, 1000)]
)
def test_budget_gap_uses_positive_assignments(owner, client, allocate, release, gap, free):
    account(owner, "Карта", 10000)
    source = seed(owner, allocate, "Отпуск", 8000, "savings")
    health = seed(owner, allocate, "Здоровье", 5000, "reserve")
    data = draft(client, source)
    data.update({"release": release} if release else {f"amount_{health}": 2000})
    preview = post(client, "preview", data)
    assert (preview["gap"], preview["free"]) == (gap * 100, free * 100)
    confirm(client, preview)
    state = position(owner.budget)
    assert (state.cash, state.gap, state.free) == (10000, gap, free)


def test_split_retry_tampering_and_stale_submission(owner, client, allocate):
    card = account(owner, "Карта", 30000)
    source = seed(owner, allocate, "Отпуск", 30000, "savings")
    targets = [envelope(owner, name) for name in ("Продукты", "Здоровье", "Одежда")]
    amounts = dict(zip(targets, [5000, 3000, 2000], strict=True))
    data = draft(client, source, comment="На январь") | {
        f"amount_{pk}": v for pk, v in amounts.items()
    }
    preview = post(client, "preview", data)
    stale = post(client, "preview", draft(client, source, release=100))
    modified = post(client, "preview", data | {"comment": "На февраль"})
    post(client, "preview", data | {"unknown": "value"}, status=400)
    post(client, "preview", data | {"source": [source, source]}, status=400)
    post(client, "confirm", {"token": [preview["token"]] * 2}, status=400)
    post(client, "confirm", {"token": preview["token"], "ack": ["0", "1"]}, status=400)
    confirm(client, {"token": preview["token"] + "X"}, status=400)
    assert revision(owner) == int(data["revision"])
    confirm(client, preview)
    confirm(client, preview)
    confirm(client, modified, status=400)
    confirm(client, stale, status=409)
    post(client, "preview", data, status=409)
    event = FundingEvent.objects.get(kind="reallocation")
    assert event.comment == "На январь"
    assert dict(event.entries.values_list("envelope_id", "amount")) == {source: -10000, **amounts}
    assert card.movements.count() == 1
    assert revision(owner) == int(data["revision"]) + 1


def test_foreign_ids_and_token_are_not_usable(owner, client, allocate):
    other = create_user("move_other")
    outsider = Client()
    outsider.force_login(other)
    source = seed(owner, allocate, "Дом", 2500)
    foreign = seed(other, allocate, "Семья", 500)
    data = draft(client, source)
    post(client, "preview", data | {f"amount_{foreign}": 1}, 404)
    post(client, "preview", data | {"source": foreign, "release": 1}, 404)
    preview = post(client, "preview", data | {"release": 1})
    response = outsider.post(reverse("reallocation_confirm"), {"token": preview["token"]})
    assert response.status_code in (400, 404)
    assert not FundingEvent.objects.filter(kind="reallocation").exists()


def test_amount_boundaries_and_partial_archive_are_unconfirmable(owner, client, allocate):
    source = seed(owner, allocate, "Дом", 2500)
    target = envelope(owner, "Дача")
    data = draft(client, source, archive="1")
    for value in ("2499.99", "2500.01"):
        preview = post(client, "preview", data | {f"amount_{target}": value})
        assert not preview["complete"] and not preview["token"]
    assert balances(owner.budget)[source] == 2500
    assert Envelope.objects.get(pk=source).archived_at is None


def test_archive_full_split_only_changes_links_on_confirmation(owner, client, allocate):
    card = account(owner, "Карта", 5000)
    source = seed(owner, allocate, "Досуг", 2500)
    first = envelope(owner, "Кино")
    second = envelope(owner, "Кафе")
    category = create_category(
        owner,
        revision=revision(owner),
        name="Выходные",
        icon_id="food-basket",
        color_id="17",
        spending_type=SpendingType.EVERYDAY,
        envelope_choice=str(source),
    )
    initial = position(owner.budget)
    data = draft(client, source, archive="1") | {f"amount_{first}": 1500}
    partial = post(client, "preview", data)
    assert partial["remaining"] == 100000 and not partial["token"]
    data[f"amount_{second}"] = 1000
    abandoned = post(client, "preview", data)
    assert abandoned["complete"]
    category.refresh_from_db()
    assert category.default_envelope_id == source
    assert balances(owner.budget)[source] == 2500
    assert revision(owner) == int(data["revision"])

    data["key"] = post(client, "start")["key"]
    confirm(client, post(client, "preview", data))
    confirm(client, abandoned, status=409)
    category.refresh_from_db()
    assert category.default_envelope_id is None
    assert Envelope.objects.get(pk=source).archived_at
    assert balances(owner.budget) == {source: 0, first: 1500, second: 1000}
    assert position(owner.budget) == initial
    assert card.movements.count() == 1
    assert not ExpenseLine.objects.exists()
    assert FundingEvent.objects.filter(kind="reallocation").count() == 1


def test_bill_warning_tracks_period_and_requires_explicit_consent(owner, client, allocate):
    account(owner, "Карта", 10000)
    source = seed(owner, allocate, "ЖКХ", 10000, "required")
    target = envelope(owner, "Продукты")
    budget = owner.budget
    budget.refresh_from_db()
    today = budget.local_date()
    for days, name, amount in [(-1, "Квартплата", 7000), (1, "Интернет", 800), (29, "Свет", 1200)]:
        create_payment(budget, source, name, amount, today + timedelta(days=days))
    data = draft(client, source)
    field = f"amount_{target}"
    safe = post(client, "preview", data | {field: 1000})
    assert safe["safe"] == 100000 and not safe["needs_ack"]
    short = post(client, "preview", data | {field: 4000})
    assert short["needs_ack"]
    assert [row["amount"] for row in short["shortfalls"]] == [100000, 80000, 120000]
    limited = post(
        client, "preview", data | {field: 4000, "period": "custom", "end": today.isoformat()}
    )
    assert limited["safe"] == 300000
    assert UserPreferences.objects.get(user=owner).funding_period == "custom"
    confirm(client, limited, status=400)
    assert balances(budget)[source] == 10000
    confirm(client, limited, ack=True)
    assert balances(budget)[source] == 6000


def test_archive_relinks_unpaid_remainder_while_preserving_expense(owner, client, allocate):
    card = account(owner, "Карта", 12000)
    source = seed(owner, allocate, "ЖКХ", 12000, "required")
    home = envelope(owner, "Дом", "required")
    phone = envelope(owner, "Связь", "required")
    budget = owner.budget
    budget.refresh_from_db()
    today = budget.local_date()
    rent, net, light = [
        create_payment(budget, source, name, amount, today + timedelta(days=i), "monthly")
        for i, (name, amount) in enumerate(
            [("Квартплата", 7000), ("Интернет", 800), ("Свет", 1200)]
        )
    ]
    post_expense(
        owner,
        account_id=card.pk,
        envelope_id=source,
        occurrence_id=rent.pk,
        remainder="later",
        **entry(owner, 2000),
    )
    data = draft(client, source, archive="1", release=2000) | {
        f"amount_{home}": 7000,
        f"amount_{phone}": 1000,
    }
    incomplete = post(client, "preview", data)
    assert not incomplete["complete"] and not incomplete["token"]
    links = {
        f"link_{rent.schedule_id}": home,
        f"link_{net.schedule_id}": phone,
        f"link_{light.schedule_id}": "none",
    }
    preview = post(client, "preview", data | links)
    assert preview["needs_ack"]
    confirm(client, preview, status=400)
    assert PaymentSchedule.objects.filter(envelope_id=source).count() == 3
    assert balances(budget)[source] == 10000
    confirm(client, preview, ack=True)
    confirm(client, preview, ack=True)
    assert Envelope.objects.get(pk=source).archived_at
    assert PaymentSchedule.objects.get(pk=net.schedule_id).envelope_id == phone
    assert PaymentSchedule.objects.get(pk=light.schedule_id).envelope_id is None
    rent.refresh_from_db()
    assert (rent.envelope_id, rent.outstanding) == (home, 5000)
    assert ExpenseLine.objects.get(occurrence=rent).envelope_id == source
    assert balances(budget) == {source: 0, home: 7000, phone: 1000}
    assert position(budget).free == 2000
    assert card.movements.count() == 2
    history = client.get(reverse("envelope_archived_history", args=[source])).json()
    (move,) = [row for row in history["movements"] if row["type"] == "reallocation"]
    assert move["split"]["archive"]


def test_zero_balance_archive_relinks_without_creating_a_move(owner, client):
    source = envelope(owner, "ЖКХ", "required")
    home = envelope(owner, "Дом", "required")
    budget = owner.budget
    budget.refresh_from_db()
    bill = create_payment(budget, source, "Связь", Decimal("10.50"), budget.local_date())
    data = draft(client, source, archive="1") | {f"link_{bill.schedule_id}": home}
    preview = post(client, "preview", data)
    assert not preview["needs_ack"]
    confirm(client, preview)
    assert Envelope.objects.get(pk=source).archived_at
    assert PaymentSchedule.objects.get(pk=bill.schedule_id).envelope_id == home
    assert not FundingEvent.objects.exists()


def test_same_day_relink_compares_each_bill_by_identity(owner, client, allocate):
    account(owner, "Карта", 12000)
    source = seed(owner, allocate, "ЖКХ", 2000, "required")
    other = seed(owner, allocate, "Связь", 1000, "required")
    target = envelope(owner, "Дом", "required")
    budget = owner.budget
    budget.refresh_from_db()
    today = budget.local_date()
    a = create_payment(budget, source, "Вода", 1000, today)
    create_payment(budget, other, "Интернет", 1000, today)
    b = create_payment(budget, source, "Свет", 1000, today)
    data = draft(client, source, archive="1") | {
        f"amount_{target}": 2000,
        f"link_{a.schedule_id}": target,
        f"link_{b.schedule_id}": "none",
    }
    preview = post(client, "preview", data)
    assert [row["name"] for row in preview["shortfalls"]] == ["Свет"]
    assert preview["needs_ack"]


def test_bill_total_includes_unchanged_unfunded_bills(owner, client, allocate):
    account(owner, "Карта", 10000)
    source = seed(owner, allocate, "ЖКХ", 7500, "required")
    budget = owner.budget
    budget.refresh_from_db()
    today = budget.local_date()
    for offset, amount in enumerate((7000, 800, 1200)):
        create_payment(budget, source, f"Счёт {offset}", amount, today + timedelta(days=offset))
    data = draft(client, source)
    original = post(client, "preview", data)
    assert original["shortfall_total"] == 150000 and not original["needs_ack"]
    moved = post(client, "preview", data | {"release": 1000})
    assert moved["shortfall_total"] == 250000 and moved["needs_ack"]
    assert [row["amount"] for row in moved["shortfalls"]] == [50000, 80000, 120000]


def test_top_up_alone_does_not_require_ack_for_rounding(owner, client, allocate):
    account(owner, "Карта", 1000)
    source = seed(owner, allocate, "Отдых", 100)
    target = seed(owner, allocate, "ЖКХ", "350.03", "required")
    budget = owner.budget
    budget.refresh_from_db()
    for i, amount in enumerate((300, 300, 100)):
        create_payment(budget, target, f"Счёт {i}", amount, budget.local_date())
    data = draft(client, source) | {f"amount_{target}": "0.01"}
    preview = post(client, "preview", data)
    assert not preview["has_bills"] and not preview["needs_ack"]
    confirm(client, preview)


def test_archive_rolls_back_links_and_journal_on_final_failure(
    owner, client, allocate, monkeypatch
):
    account(owner, "Карта", 10000)
    source = seed(owner, allocate, "ЖКХ", 10000, "required")
    target = envelope(owner, "Дом", "required")
    budget = owner.budget
    budget.refresh_from_db()
    bill = create_payment(budget, source, "Вода", 500, budget.local_date())
    data = draft(client, source, archive="1") | {
        f"amount_{target}": 10000,
        f"link_{bill.schedule_id}": target,
    }
    preview = post(client, "preview", data)

    def fail_archive(*args):
        assert balances(budget)[source] == 0
        assert PaymentSchedule.objects.get(pk=bill.schedule_id).envelope_id == target
        raise ValidationError("Archive failed")

    with monkeypatch.context() as patch:
        patch.setattr("envelopes.reallocation.archive_after_split", fail_archive)
        confirm(client, preview, status=400)
    assert revision(owner) == int(data["revision"])
    assert balances(budget)[source] == 10000
    assert not FundingEvent.objects.filter(kind="reallocation").exists()
    assert PaymentSchedule.objects.get(pk=bill.schedule_id).envelope_id == source
    confirm(client, preview)
    assert Envelope.objects.get(pk=source).archived_at
