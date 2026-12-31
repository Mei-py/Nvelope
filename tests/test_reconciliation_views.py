import json
from datetime import UTC, date, datetime, time
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from test_standalone_funding import envelope, revision

from access.services import create_user
from accounts.models import Reconciliation
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from envelopes.funding import balances
from envelopes.models import Envelope
from transactions.services import post_expense

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("reconciliation_views_example")
    client.force_login(user)
    return user


def add_account(user, name, revision=0, amount=45000):
    return create_account(
        user,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=revision,
    )


@pytest.fixture
def card(owner):
    return add_account(owner, "Основной")


@pytest.fixture
def data(client, card):
    draft = client.get(reverse("reconciliation")).json()
    return {
        "account_id": str(card.pk),
        "observed_balance": "44 500,00",
        "adjust": "1",
        "revision": draft["revision"],
        "submission_key": draft["submission_key"],
    }


@pytest.mark.parametrize("route", ["reconciliation", "reconciliation_preview"])
def test_reconciliation_requires_login_and_csrf(client, owner, route):
    url = reverse(route)
    assert Client().post(url).url == f"{reverse('login')}?next={url}"
    if route == "reconciliation":
        assert Client().get(url).url == f"{reverse('login')}?next={url}"
    else:
        assert client.get(url).status_code == 405
    assert client.put(url).status_code == 405
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(owner)
    assert strict.post(url).status_code == 403
    assert not owner.budget.submissions.exists()


def test_only_active_owned_accounts_are_available(client, owner, card, data):
    foreign = add_account(create_user("other_review_example"), "Чужой")
    archived = add_account(owner, "Архив", revision=1, amount=0)
    archived.archived_at = timezone.now()
    archived.save(update_fields=["archived_at"])
    response = client.get(reverse("reconciliation"), {"user_id": foreign.budget.owner_id})
    assert "no-store" in response["Cache-Control"]
    draft = response.json()
    assert [row["id"] for row in draft["accounts"]] == [str(card.pk)]
    assert draft["accounts"][0]["last_reconciled_date"] is None
    assert UUID(draft["submission_key"]).version == 4
    assert draft["submission_key"] != data["submission_key"]
    for route in ("reconciliation_preview", "reconciliation"):
        for unavailable in (foreign, archived):
            payload = data | {"account_id": unavailable.pk, "revision": draft["revision"]}
            assert client.post(reverse(route), payload).status_code == 404
    assert not Reconciliation.objects.exists()
    assert not card.budget.submissions.exists()


def test_latest_check_date_is_local_and_per_account(client, owner, card):
    add_account(owner, "Запасной", 1)
    # The latest check in Moscow was after local midnight, despite the UTC date.
    for hour in (22, 16):
        card.reconciliations.create(
            recorded_balance=45000,
            observed_balance=45000,
            confirmed_at=datetime(2024, 4, 10, hour, tzinfo=UTC),
        )
    rows = client.get(reverse("reconciliation")).json()["accounts"]
    assert [row["last_reconciled_date"] for row in rows] == ["2024-04-11", None]


@pytest.mark.parametrize("observed", [45000, 44500, 45100, 0, -100])
def test_preview_then_confirm_once(client, card, data, observed):
    if observed < 0:
        add_account(card.budget.owner, "Запасной", revision=1, amount=100)
        data["revision"] = 2
    delta = observed - 45000
    data.update(observed_balance=str(observed), adjust="1" if delta else "0")
    if delta:
        data["comment"] = "Сверка с банком"
    response = client.post(reverse("reconciliation_preview"), data)
    assert response.status_code == 200 and "no-store" in response["Cache-Control"]
    preview = response.json()
    assert Decimal(preview["recorded_balance"]) == 45000
    assert Decimal(preview["observed_balance"]) == observed
    assert Decimal(preview["difference"]) == delta
    assert not Reconciliation.objects.exists()
    assert not card.budget.submissions.exists()

    url = reverse("reconciliation")
    if observed < 0:
        assert preview["overdraft"] is True
        assert client.post(url, data).status_code == 422
        assert not card.reconciliations.exists()
        data["confirm_overdraft"] = "1"
    saved = client.post(url, data)
    assert saved.status_code == 201 and "no-store" in saved["Cache-Control"]
    assert client.post(url, data).json() == saved.json()
    changed = data | {"observed_balance": "1", "adjust": "1"}
    assert client.post(url, changed).status_code == 422
    check = card.reconciliations.get()
    assert saved.json()["id"] == str(check.pk)
    if delta:
        assert check.adjustment.amount == delta
        assert check.adjustment.comment == data["comment"]
    else:
        assert check.adjustment_id is None
    card.refresh_from_db()
    assert card.current_balance == observed
    assert card.movements.count() == (2 if delta else 1)
    assert card.budget.submissions.count() == 1


@pytest.mark.parametrize("releases", ['{"1":"100","1":"200"}', '{"1":300}', "[]", '{"1":"0"}'])
def test_invalid_release_input(client, card, data, releases):
    for route in ("reconciliation_preview", "reconciliation"):
        response = client.post(reverse(route), data | {"releases": releases})
        assert response.status_code == 422
    assert not card.reconciliations.exists()


def test_release_preview_stale_payload_and_exact_retry(client, owner, card, data, allocate):
    pk = envelope(owner, "Продукты")
    allocate(Envelope.objects.get(pk=pk), 44800)
    save = reverse("reconciliation")
    preview = reverse("reconciliation_preview")
    assert client.post(save, data).status_code == 409
    data["revision"] = revision(owner)
    draft = client.post(preview, data).json()
    assert Decimal(draft["review"]["limit"]) == 300
    assert not draft["review"]["ready"]
    assert client.post(save, data).status_code == 422
    data["releases"] = json.dumps({pk: "300,00"})
    assert client.post(preview, data).json()["review"]["ready"]
    assert not card.reconciliations.exists()
    first = client.post(save, data)
    assert first.status_code == 201
    data["releases"] = json.dumps({pk: "300"})
    assert client.post(save, data).json() == first.json()
    data["releases"] = json.dumps({pk: "299,99"})
    assert client.post(save, data).status_code == 422
    assert balances(owner.budget) == {pk: 44500}
    assert card.reconciliations.count() == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("account_id", ""),
        ("observed_balance", "0,001"),
        ("observed_balance", ""),
        ("revision", "-1"),
        ("submission_key", "invalid"),
        ("adjust", "true"),
        ("adjust", ""),
        ("adjust", "0"),
        ("comment", "я" * 1001),
    ],
)
def test_invalid_reconciliation_is_rejected(client, card, data, field, value):
    data[field] = value
    routes = ["reconciliation"]
    if field in {"account_id", "observed_balance", "revision"}:
        routes.append("reconciliation_preview")
    for route in routes:
        response = client.post(reverse(route), data)
        assert response.status_code == 422 and field in response.json()["errors"]
    assert not card.reconciliations.exists()
    assert not card.budget.submissions.exists()
    assert card.movements.count() == 1


def test_stale_review_after_expense_refreshes_without_double_debit(client, owner, card, data):
    category = card.budget.expense_categories.create(
        name="Продукты", icon_id="home-house", color_id="01", spending_type=SpendingType.EVERYDAY
    )
    post_expense(
        owner,
        account_id=card.pk,
        amount=500,
        category_id=category.pk,
        effective_date=date(2024, 4, 10),
        effective_time=time(10, 30),
        revision=1,
        submission_key=uuid4(),
    )
    for route in ("reconciliation_preview", "reconciliation"):
        response = client.post(reverse(route), data)
        assert response.status_code == 409 and "no-store" in response["Cache-Control"]
        assert "revision" in response.json()["errors"]
        draft = response.json()["draft"]
        assert Decimal(draft["accounts"][0]["balance"]) == 44500
        assert draft["revision"] != data["revision"]
    assert not card.reconciliations.exists()
    data.update(revision=draft["revision"], submission_key=draft["submission_key"])
    assert client.post(reverse("reconciliation"), data).status_code == 422
    assert client.post(reverse("reconciliation"), data | {"adjust": "0"}).status_code == 201
    assert card.reconciliations.get().adjustment_id is None
    card.refresh_from_db()
    assert card.current_balance == 44500
    assert card.movements.count() == 2
