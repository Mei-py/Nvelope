from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from envelopes.models import Envelope, EnvelopeVersion
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = pytest.mark.django_db

DRAFT = {
    "name": "Продукты",
    "envelope_type": "everyday",
    "icon_id": "food-cart",
    "color_id": "44",
}
GOAL = {**DRAFT, "envelope_type": "savings", "target_amount": "12 000,01", "deadline": "2032-05-01"}


@pytest.fixture
def owner(client):
    user = create_user("envelope_editor_owner")
    client.force_login(user)
    return user


@pytest.fixture
def card(owner):
    return create_envelope(owner, revision=0, draft=EnvelopeDraft(**DRAFT))


def url(action, card):
    return reverse(f"envelope_{action}", args=[card.pk])


def test_create_read_edit_and_star_do_not_touch_account_cash(client, owner):
    create_account(
        owner,
        revision=0,
        name="Кошелёк",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount="90210.99",
        opening_date=owner.budget.local_date(),
        creation_key=new_creation_key(),
    )
    cash = list(Account.objects.values()), list(AccountMovement.objects.values())
    description = "Я" * 998 + "\r\nЯ"
    data = {**DRAFT, "revision": 1, "name": "  Продукты   дома ", "description": description}
    created = client.post(reverse("envelope_create"), data)
    assert created.status_code == 201
    card = Envelope.objects.get()
    assert card.name == "Продукты дома"
    assert card.description == description.replace("\r\n", "\n")
    details = client.get(url("details", card))
    assert details.status_code == 200 and "no-store" in details["Cache-Control"]
    assert details.json() == created.json()
    record = details.json()["envelope"]
    assert record["balance"] == record["spent"] == "0.00"
    assert record["description"] == card.description
    assert "budget" not in record and "favorite_slot" not in record
    assert client.post(reverse("envelope_create"), data).status_code == 409
    star = client.post(url("favorite", card), {"revision": 2, "is_favorite": "true"})
    assert star.json()["revision"] == "3" and star.json()["envelope"]["is_favorite"]
    retry = client.post(url("favorite", card), {"revision": 3, "is_favorite": "true"})
    assert retry.json() == star.json()
    assert EnvelopeVersion.objects.count() == 1
    edited = client.post(url("edit", card), {**DRAFT, "revision": 3, "is_favorite": "false"})
    assert edited.json()["revision"] == "4" and not edited.json()["envelope"]["is_favorite"]
    assert list(EnvelopeVersion.objects.order_by("pk").values_list("name", flat=True)) == [
        "Продукты дома",
        "Продукты",
    ]
    assert cash == (list(Account.objects.values()), list(AccountMovement.objects.values()))


def test_targeted_favorites_preserve_gaps_and_reject_stale_requests(client, card):
    endpoint = url("favorite", card)
    pin = {"revision": 1, "is_favorite": "true", "target_slot": "4"}
    response = client.post(endpoint, pin)
    assert response.status_code == 200 and response.json()["envelope"]["home_slot"] == 4
    assert client.post(endpoint, pin).status_code == 409
    retry = client.post(endpoint, {**pin, "revision": 2})
    assert retry.json() == response.json()
    assert client.post(endpoint, {**pin, "revision": 2, "target_slot": "2"}).status_code == 409

    create = reverse("envelope_create")
    draft = {**DRAFT, **pin, "name": "Отпуск", "revision": 2}
    assert client.post(create, draft).status_code == 409
    assert Envelope.objects.count() == 1 and Budget.objects.get().revision == 2
    created = client.post(create, {**draft, "target_slot": "6"})
    assert created.status_code == 201 and created.json()["envelope"]["home_slot"] == 6
    ordinary = {**DRAFT, "name": "Досуг", "is_favorite": "true", "revision": 3}
    assert client.post(create, ordinary).json()["envelope"]["home_slot"] == 1
    assert dict(Envelope.objects.values_list("name", "favorite_slot")) == {
        "Продукты": 4,
        "Отпуск": 6,
        "Досуг": 1,
    }


@pytest.mark.parametrize("target", ["0", "7", "-1", "1.5", "bad"])
def test_invalid_target_cannot_pin_or_create(client, card, target):
    pin = {"revision": 1, "is_favorite": "true", "target_slot": target}
    assert client.post(url("favorite", card), pin).status_code == 400
    data = {**DRAFT, **pin, "name": "Отпуск"}
    assert client.post(reverse("envelope_create"), data).status_code == 400
    assert Envelope.objects.get().favorite_slot is None and Budget.objects.get().revision == 1


def test_change_type_requires_exact_preview_and_preserves_versions(client, card):
    data = {**GOAL, "revision": 1}
    edit = url("edit", card)
    assert client.post(edit, data).status_code == 409
    preview = client.post(url("type_preview", card), data)
    assert preview.status_code == 200 and "no-store" in preview["Cache-Control"]
    change = preview.json()
    assert change["previous_type"] == "everyday" and change["proposed_type"] == "savings"
    assert change["target_amount"] == "12000.01" and change["balance"] == "0.00"
    assert change["progress"] == 0
    data["confirmation"] = change["token"]
    assert client.post(edit, {**data, "description": "Исправлено"}).status_code == 409
    assert EnvelopeVersion.objects.count() == Budget.objects.get().revision == 1
    saved = client.post(edit, data)
    assert saved.status_code == 200 and saved.json()["revision"] == "2"
    assert saved.json()["envelope"]["deadline"] == GOAL["deadline"]
    assert client.post(edit, data).status_code == 409
    assert list(EnvelopeVersion.objects.order_by("pk").values_list("envelope_type", flat=True)) == [
        "everyday",
        "savings",
    ]
    card.refresh_from_db()
    assert card.target_amount == Decimal("12000.01")


@pytest.mark.parametrize("action", ["create", "edit", "favorite", "type_preview", "details"])
def test_endpoint_scope_methods_and_csrf(client, owner, card, action):
    endpoint = reverse("envelope_create") if action == "create" else url(action, card)
    assert Client().get(endpoint).url == f"/login/?next={endpoint}"
    if action == "details":
        assert client.post(endpoint).status_code == 405
    else:
        assert client.get(endpoint).status_code == 405
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(owner)
        assert protected.post(endpoint, {**GOAL, "revision": 1}).status_code == 403
    if action == "create":
        return
    other = create_user("envelope_editor_other")
    client.force_login(other)
    method = client.get if action == "details" else client.post
    valid = {"is_favorite": "true", "target_slot": 4} if action == "favorite" else GOAL
    assert method(endpoint, {**valid, "revision": 0}).status_code == 404
    assert method(endpoint).status_code == 404
    client.force_login(owner)
    Envelope._base_manager.filter(pk=card.pk).update(archived_at=timezone.now())
    assert method(endpoint, {**valid, "revision": 1}).status_code == 404
    assert EnvelopeVersion.objects.count() == 1


@pytest.mark.parametrize(
    ("updates", "field"),
    [
        ({"name": "  пРОДУКТЫ   "}, "name"),
        ({"name": "Я" * 101}, "name"),
        ({"description": "Я" * 1001}, "description"),
        ({"icon_id": "missing"}, "icon_id"),
        ({"color_id": "00"}, "color_id"),
        ({"target_amount": "1.999"}, "target_amount"),
        ({"target_amount": ""}, "target_amount"),
        ({"deadline": "2031-02-29"}, "deadline"),
        ({"envelope_type": "reserve"}, "deadline"),
        ({"is_favorite": "on"}, "is_favorite"),
        ({"balance": "500"}, "__all__"),
        ({"favorite_slot": "1"}, "__all__"),
        ({"budget_id": "1"}, "__all__"),
    ],
)
def test_invalid_create_does_not_change_budget(client, card, updates, field):
    data = {**GOAL, "name": "Отпуск", "revision": 1, **updates}
    response = client.post(reverse("envelope_create"), data)
    assert response.status_code == 400
    assert response.json()["errors"][field]
    assert Budget.objects.get().revision == Envelope.objects.count() == 1


def test_star_requires_explicit_state_and_rejects_a_seventh(client, owner, card):
    for revision in range(1, 7):
        create_envelope(
            owner,
            revision=revision,
            draft=EnvelopeDraft(**{**DRAFT, "name": f"Цель {revision}", "is_favorite": True}),
        )
    for extra in ({}, {"is_favorite": "maybe"}, {"is_favorite": "true"}):
        response = client.post(url("favorite", card), {"revision": 7, **extra})
        assert response.status_code == 400
        assert response.json()["errors"]["is_favorite"]
    assert "Сначала сними одну звёздочку" in response.json()["errors"]["is_favorite"][0]
    assert Envelope.objects.filter(favorite_slot__isnull=False).count() == 6
    assert Budget.objects.get().revision == 7
