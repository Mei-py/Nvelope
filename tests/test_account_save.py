from datetime import date
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from access.services import create_user
from accounts.models import Account, AccountMovement

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("owner_example")
    client.force_login(user)
    return user


def draft(client, **changes):
    return {
        "creation_token": client.get(reverse("accounts")).context["creation_token"],
        "name": "Моя карта",
        "account_type": "debit",
        "icon_id": "finance-card",
        "color_id": "18",
        "opening_amount": "1 234,50",
        "opening_date": "2020-04-10",
        "include_in_total": "on",
        "include_in_budget": "on",
    } | changes


def test_creation_requires_login_post_csrf_and_own_token(client, owner):
    url = reverse("account_create")
    data = draft(client)
    assert Client().post(url, data).url == f"{reverse('login')}?next={url}"
    assert client.get(url).status_code == 405
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(owner)
    assert strict.post(url, data).status_code == 403
    forged = data | {"creation_token": data["creation_token"] + "x"}
    assert client.post(url, forged).status_code == 409
    assert client.post(reverse("validate_account_create"), forged).status_code == 409
    client.force_login(create_user("other_example"))
    assert client.post(url, data | {"budget_id": owner.budget.pk}).status_code == 409
    assert not Account.objects.exists()


def test_creation_retry_precedes_duplicate_and_revision_checks(client, owner):
    url = reverse("account_create")
    data = draft(client)
    stale = draft(client, name="Вторая карта")
    assert stale["creation_token"] != data["creation_token"]
    invalid = client.post(url, data | {"opening_amount": "-1"})
    assert invalid.status_code == 422
    assert "opening_amount" in invalid.json()["errors"]
    assert client.post(url, data).status_code == 200
    assert client.post(url, data | {"opening_amount": "1234.50"}).status_code == 200
    assert client.post(url, data | {"opening_amount": "1234.51"}).status_code == 409
    assert client.post(url, stale).status_code == 409
    assert client.post(reverse("validate_account_create"), stale).status_code == 409
    duplicate = client.post(url, draft(client, name="  МОЯ  карта "))
    assert duplicate.status_code == 422
    assert "name" in duplicate.json()["errors"]

    owner.budget.refresh_from_db()
    assert owner.budget.revision == 1
    account = owner.budget.accounts.get()
    assert account.is_default
    opening = account.movements.get()
    assert opening.movement_type == "opening"
    assert opening.effective_date == date(2020, 4, 10)
    assert opening.amount == account.current_balance == Decimal("1234.50")


def test_default_replacement_requires_confirmation_of_exact_draft(client, owner):
    url = reverse("account_create")
    first = draft(client)
    assert client.post(url, first).status_code == 200
    data = draft(client, name="Запасная карта", is_default="on")
    preview = client.post(url, data)
    assert preview.status_code == 409
    confirmed = data | {"confirmation": preview.json()["confirmation"]}
    changed = client.post(url, confirmed | {"opening_amount": "0"})
    assert changed.status_code == 409
    assert "confirmation" in changed.json()
    assert owner.budget.accounts.get().is_default
    saved = client.post(url, confirmed)
    assert saved.status_code == 200
    retry = client.post(url, confirmed | {"opening_amount": "1234,5"})
    assert retry.status_code == 200
    assert retry.json()["account_id"] == saved.json()["account_id"]
    assert client.post(url, first).status_code == 200
    assert owner.budget.accounts.get(is_default=True).name == data["name"]
    owner.budget.refresh_from_db()
    assert owner.budget.revision == 2
    assert AccountMovement.objects.count() == 2


def test_failed_opening_rolls_back_and_allows_identical_retry(client, owner, monkeypatch):
    url = reverse("account_create")
    data = draft(client)

    def fail_opening(**kwargs):
        raise RuntimeError("opening failed")

    with monkeypatch.context() as patch:
        patch.setattr(AccountMovement.objects, "create", fail_opening)
        with pytest.raises(RuntimeError, match="opening failed"):
            client.post(url, data)
    owner.budget.refresh_from_db()
    assert owner.budget.revision == 0
    assert not owner.budget.accounts.exists()
    assert client.post(url, data).status_code == 200
    assert owner.budget.accounts.get().movements.count() == 1
