import json
from datetime import date

import pytest
from django.urls import reverse

from access.services import create_user
from accounts.services import create_account, new_creation_key
from envelopes.models import EnvelopeSubcategory
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = pytest.mark.django_db

CHILD = {"name": "  Рынки  ", "icon_id": "food-basket"}
ROOT = dict(name="Продукты", color_id="18", icon_id="food-cart", envelope_type="everyday")


@pytest.fixture
def purchase(client):
    owner = create_user("child_purchase")
    client.force_login(owner)
    account = create_account(
        owner,
        name="Карта",
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=800,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=0,
    )
    parent = create_envelope(owner, revision=1, draft=EnvelopeDraft(**ROOT))
    draft = client.get(reverse("expense")).json()
    payload = dict(
        revision=draft["revision"],
        submission_key=draft["submission_key"],
        account_id=account.pk,
        amount="500",
        use_free="1",
        envelope_id=parent.pk,
        effective_date=draft["effective_date"],
        effective_time="12:30",
        new_subcategory=json.dumps(CHILD),
    )
    return account, parent, payload


@pytest.mark.parametrize("new_parent", [False, True])
def test_one_child_and_one_purchase_per_key(client, purchase, new_parent):
    account, parent, payload = purchase
    if new_parent:
        payload.pop("envelope_id")
        payload.pop("use_free")
        payload["new_envelope"] = json.dumps(ROOT | {"name": "Покупки"})
    preview = client.post(reverse("expense_preview"), payload)
    assert preview.status_code == 200
    assert preview.json()["funding"]["can_save"]
    assert not EnvelopeSubcategory.objects.exists()
    assert account.budget.envelopes.count() == 1
    url = reverse("expense")
    saved = client.post(url, payload)
    assert saved.status_code == 201, saved.content
    retry = client.post(url, payload)
    assert retry.status_code == 201 and retry.json()["id"] == saved.json()["id"]
    changed = payload | {"new_subcategory": json.dumps(CHILD | {"name": "Фрукты"})}
    assert "submission_key" in client.post(url, changed).json()["errors"]
    child = EnvelopeSubcategory.objects.get()
    assert child.name == "Рынки" and child.icon_id == CHILD["icon_id"]
    assert child.envelope.name == ("Покупки" if new_parent else parent.name)
    movement = account.movements.get(movement_type="expense")
    line = movement.expense_lines.get()
    assert line.subcategory_id == child.pk and line.envelope_id == child.envelope_id
    assert line.funding_events.count() == 2
    account.refresh_from_db()
    assert account.current_balance == 300
    assert account.budget.revision == int(payload["revision"]) + 1


@pytest.mark.parametrize(
    "change",
    [
        {"icon_id": "not-in-catalogue"},
        {"name": " "},
        {"id": "1"},
        {"name": None},
    ],
)
def test_bad_child_never_debits_account(client, purchase, change):
    account, parent, payload = purchase
    payload["new_subcategory"] = json.dumps(CHILD | change)
    for endpoint in ("expense_preview", "expense"):
        response = client.post(reverse(endpoint), payload)
        assert response.status_code == 422
        assert "new_subcategory" in response.json()["errors"]
    assert not parent.subcategories.exists()
    assert account.movements.count() == 1


def test_child_requires_one_owned_parent_without_duplicates(client, purchase):
    account, parent, payload = purchase
    other = create_envelope(create_user("other_child"), revision=0, draft=EnvelopeDraft(**ROOT))
    existing = parent.subcategories.create(name="рынки", icon_id="food-cart")
    for endpoint in ("expense_preview", "expense"):
        url = reverse(endpoint)
        assert client.post(url, payload | {"envelope_id": other.pk}).status_code == 404
        assert client.post(url, payload | {"envelope_id": ""}).status_code == 422
        assert client.post(url, payload | {"subcategory_id": existing.pk}).status_code == 422
        response = client.post(url, payload)
        assert response.status_code == 422 and "new_subcategory" in response.json()["errors"]
    assert not other.subcategories.exists()
    assert parent.subcategories.count() == 1
    assert account.movements.count() == 1


def test_failed_purchase_discards_child(client, purchase):
    account, parent, payload = purchase
    url = reverse("expense")
    assert client.post(url, payload | {"use_free": "0"}).status_code == 422
    assert client.post(url, payload | {"revision": "0"}).status_code == 409
    assert not parent.subcategories.exists()
    assert account.movements.count() == 1
    assert not account.budget.submissions.exists()
