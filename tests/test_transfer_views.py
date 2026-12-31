from datetime import date, time
from decimal import Decimal
from uuid import UUID

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.services import create_user
from accounts.services import create_account, new_creation_key
from transactions.models import Transfer

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("transfer_form_example")
    client.force_login(user)
    return user


def account(user, name, amount, revision):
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
def payment(owner, client):
    sender = account(owner, "Основной", 45000, 0)
    recipient = account(owner, "Для покупок", 8000, 1)
    draft = client.get(reverse("transfer")).json()
    return {
        "source_id": str(sender.pk),
        "destination_id": str(recipient.pk),
        "amount": "10 000,00",
        "effective_date": draft["effective_date"],
        "effective_time": "23:59",
        "submission_key": draft["submission_key"],
        "revision": draft["revision"],
        "comment": "На покупки",
    }


@pytest.mark.parametrize("route", ["transfer", "transfer_preview"])
def test_transfer_form_rejects_hidden_funding_instructions(client, payment, route):
    for field in (
        "fee_envelope_id",
        "source_envelope_id",
        "destination_envelope_id",
        "envelope_amount",
    ):
        response = client.post(reverse(route), payment | {field: "1"})
        assert response.status_code == 422
    assert not Transfer.objects.exists()


@pytest.mark.parametrize("route", ["transfer", "transfer_preview"])
def test_transfer_requires_authentication_and_csrf(client, owner, route):
    url = reverse(route)
    assert Client().post(url).url == f"{reverse('login')}?next={url}"
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(owner)
    assert strict.post(url).status_code == 403
    assert client.put(url).status_code == 405
    if route == "transfer_preview":
        assert client.get(url).status_code == 405
    else:
        assert Client().get(url).url == f"{reverse('login')}?next={url}"
    assert not owner.budget.submissions.exists()


def test_transfer_draft_and_writes_only_use_owned_active_accounts(owner, client, payment):
    stranger = account(create_user("foreign_transfer_example"), "Чужой", 100, 0)
    archived = account(owner, "Архив", 0, 2)
    archived.archived_at = timezone.now()
    archived.save(update_fields=["archived_at"])
    response = client.get(reverse("transfer"), {"user_id": stranger.budget.owner_id})
    assert "no-store" in response["Cache-Control"]
    draft = response.json()
    assert [row["id"] for row in draft["accounts"]] == [
        payment["source_id"],
        payment["destination_id"],
    ]
    assert draft["effective_date"] == owner.budget.local_date().isoformat()
    time.fromisoformat(draft["effective_time"])
    assert UUID(draft["submission_key"]).version == 4
    assert draft["submission_key"] != payment["submission_key"]
    for route in ("transfer_preview", "transfer"):
        for field in ("source_id", "destination_id"):
            for unavailable in (stranger, archived):
                data = payment | {field: unavailable.pk, "revision": draft["revision"]}
                assert client.post(reverse(route), data).status_code == 404
    assert not Transfer.objects.exists()
    assert not owner.budget.submissions.exists()


@pytest.mark.parametrize("with_fee", [False, True])
def test_preview_then_commit_transfer_once(client, owner, payment, with_fee):
    # A previously filled amount must not be charged if the switch is off.
    payment["fee"] = "100,00"
    if with_fee:
        payment["has_fee"] = "on"
    debit = 10100 if with_fee else 10000
    response = client.post(reverse("transfer_preview"), payment)
    assert response.status_code == 200 and "no-store" in response["Cache-Control"]
    preview = response.json()
    assert Decimal(preview["source"]["current_balance"]) == 45000
    assert Decimal(preview["source"]["projected_balance"]) == 45000 - debit
    assert Decimal(preview["destination"]["current_balance"]) == 8000
    assert Decimal(preview["destination"]["projected_balance"]) == 18000
    assert Decimal(preview["total_debit"]) == debit
    assert {row["name"]: Decimal(row["after"]) for row in preview["funding"]} == {
        "Средства в бюджете": 53000 - (100 if with_fee else 0),
        "Не распределено": 53000 - (100 if with_fee else 0),
    }
    assert not Transfer.objects.exists()
    assert not owner.budget.submissions.exists()

    url = reverse("transfer")
    saved = client.post(url, payment)
    assert saved.status_code == 201
    assert client.post(url, payment).json()["id"] == saved.json()["id"]
    assert client.post(url, payment | {"amount": "1"}).status_code == 422
    transfer = Transfer.objects.get()
    assert str(transfer.pk) == saved.json()["id"]
    assert transfer.outgoing.effective_time == time(23, 59)
    assert transfer.outgoing.comment == "На покупки"
    assert transfer.outgoing.account.current_balance == 45000 - debit
    assert transfer.incoming.account.current_balance == 18000
    assert bool(transfer.fee_id) == with_fee
    assert owner.budget.submissions.count() == 1


def test_fee_overdraft_requires_confirmation_for_the_current_draft(client, payment):
    url = reverse("transfer")
    data = payment | {"amount": "45000", "has_fee": "on", "fee": "0,01"}
    warning = client.post(url, data)
    assert warning.status_code == 409
    assert Decimal(warning.json()["source"]["projected_balance"]) == Decimal("-0.01")
    confirmed = data | {"confirmation": warning.json()["confirmation"]}
    assert client.post(url, confirmed | {"fee": "1"}).status_code == 422
    assert not Transfer.objects.exists()
    saved = client.post(url, confirmed)
    assert saved.status_code == 201
    assert saved.json()["reconcile_accounts"][0]["id"] == str(data["source_id"])
    assert Transfer.objects.get().outgoing.account.current_balance == Decimal("-0.01")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("fee", ""),
        ("fee", "0"),
        ("fee", "-1"),
        ("amount", "0,001"),
        ("effective_date", "2019-12-31"),
        ("effective_time", "26:30"),
        ("comment", "я" * 1001),
        ("destination_id", ""),
        ("submission_key", "invalid"),
    ],
)
def test_invalid_transfer_does_not_write(client, owner, payment, field, value):
    data = payment | {"has_fee": "on", "fee": "100", field: value}
    for route in ("transfer_preview", "transfer"):
        response = client.post(reverse(route), data)
        assert response.status_code == 422 and field in response.json()["errors"]
    assert not Transfer.objects.exists()
    assert not owner.budget.submissions.exists()


def test_stale_transfer_refreshes_choices_instead_of_posting(client, owner, payment):
    third = account(owner, "Новый", 0, 2)
    for route in ("transfer_preview", "transfer"):
        response = client.post(reverse(route), payment)
        assert response.status_code == 409
        data = response.json()
        assert "revision" in data["errors"]
        assert str(third.pk) in {item["id"] for item in data["draft"]["accounts"]}
        assert data["draft"]["revision"] != payment["revision"]
    assert not Transfer.objects.exists()
