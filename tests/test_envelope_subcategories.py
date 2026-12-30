import json
from datetime import date, time
from decimal import Decimal
from uuid import uuid4

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse

from access.services import create_user
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.models import LegacyCategoryMap
from envelopes.lifecycle import confirm_lifecycle, preview_lifecycle
from envelopes.models import Envelope, EnvelopeSubcategory, EnvelopeVersion
from envelopes.selectors import envelope_overview
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.services import post_expense

pytestmark = pytest.mark.django_db

BASE = dict(name="Продукты", envelope_type="everyday", icon_id="food-cart", color_id="17")
MARKET = dict(name="Рынки", icon_id="food-basket", archived=False)


@pytest.fixture
def owner(client):
    user = create_user("groceries_example")
    client.force_login(user)
    return user


@pytest.fixture
def envelope(owner):
    return create_envelope(
        owner,
        revision=0,
        draft=EnvelopeDraft(**BASE, subcategories=[MARKET]),
    )


def url(envelope, action="edit"):
    return reverse(f"envelope_{action}", args=[envelope.pk])


def test_add_child_from_details_preserves_siblings_and_rejects_retries(client, envelope):
    endpoint = url(envelope, "add_child")
    old = envelope.subcategories.get()
    payload = dict(name="  Большие   магазины ", icon_id="food-cart", revision=1)
    assert client.get(endpoint).status_code == 405
    response = client.post(endpoint, payload)
    assert response.status_code == 201
    result = response.json()
    assert result["revision"] == "2"
    assert {row["name"] for row in result["envelope"]["subcategories"]} == {
        "Большие магазины",
        old.name,
    }
    assert client.post(endpoint, payload).status_code == 409
    assert envelope.subcategories.filter(pk=old.pk, name=old.name).exists()
    assert envelope.subcategories.count() == 2
    assert Budget.objects.get(pk=envelope.budget_id).revision == 2
    assert EnvelopeVersion.objects.count() == 1
    assert not envelope.entries.exists()


@pytest.mark.parametrize(
    "invalid",
    [dict(name="  рЫНКИ "), dict(name=" "), dict(icon_id="invalid"), dict(archived=True)],
)
def test_invalid_child_does_not_change_revision(client, envelope, invalid):
    data = dict(name="Магазины", icon_id="food-cart", revision=1) | invalid
    response = client.post(url(envelope, "add_child"), data)
    assert response.status_code == 400
    assert response.json()["errors"]
    assert envelope.subcategories.get().name == MARKET["name"]
    assert Budget.objects.get(pk=envelope.budget_id).revision == 1


def test_add_child_requires_active_owned_envelope(client, envelope, owner):
    endpoint = url(envelope, "add_child")
    payload = dict(name="Магазины", icon_id="food-cart", revision=1)
    client.force_login(create_user("other_envelope_owner"))
    assert client.post(endpoint, payload).status_code == 404
    assert client.post(endpoint, {}).status_code == 404
    client.force_login(owner)
    preview = preview_lifecycle(owner, envelope.pk, revision=1, action="archive")
    confirm_lifecycle(
        owner, envelope.pk, revision=1, action="archive", confirmation=preview.confirmation
    )
    assert client.post(endpoint, payload | dict(revision=2)).status_code == 404
    assert envelope.subcategories.get().name == MARKET["name"]


def post(client, envelope, children, revision=1, **extra):
    return client.post(
        url(envelope),
        BASE | dict(revision=revision, subcategories=json.dumps(children)) | extra,
    )


def test_full_editor_draft_is_atomic_and_omission_preserves_children(owner, client):
    data = BASE | dict(revision=0, subcategories=json.dumps([MARKET]))
    response = client.post(reverse("envelope_create"), data)
    assert response.status_code == 201
    (child,) = response.json()["envelope"]["subcategories"]
    assert child["id"].isdigit() and child["can_delete"] and not child["used"]
    assert child["icon_path"]
    envelope = owner.budget.envelopes.get()
    assert client.post(url(envelope), BASE | dict(revision=1)).status_code == 200
    assert envelope.subcategories.count() == 1
    row = MARKET | dict(id=child["id"])
    assert post(client, envelope, [row]).json()["revision"] == "1"
    response = post(client, envelope, [row, MARKET | dict(name="  рЫНКИ ")], name="Ошибка")
    assert response.status_code == 400
    assert "subcategories" in response.json()["errors"]
    envelope.refresh_from_db()
    assert envelope.name == BASE["name"]
    assert Budget.objects.get(owner=owner).revision == 1
    assert post(client, envelope, [row | dict(archived=True), MARKET]).json()["revision"] == "2"
    assert post(client, envelope, []).status_code == 409
    assert envelope.subcategories.count() == 2
    assert EnvelopeVersion.objects.count() == 1
    assert envelope_overview(envelope.budget).groups[1].cards[0].subcategory_count == 1
    assert post(client, envelope, [row], revision=2).json()["revision"] == "3"
    assert envelope.subcategories.get().archived_at is None
    assert post(client, envelope, [], revision=3).status_code == 200
    assert not envelope.subcategories.exists()


def test_parent_and_owner_scope_for_edits_and_monthly_filter(owner, envelope, client):
    for who, revision in [(owner, 1), (create_user("foreign_child_owner"), 0)]:
        other = create_envelope(
            who,
            revision=revision,
            draft=EnvelopeDraft(**(BASE | dict(name="Другой")), subcategories=[MARKET]),
        )
        child_id = other.subcategories.get().pk
        assert post(client, envelope, [MARKET | dict(id=child_id)], revision=2).status_code == 404
        response = client.get(url(envelope, "history"), {"subcategory": child_id})
        assert response.status_code == 404
    assert envelope.subcategories.count() == 1
    assert Budget.objects.get(owner=owner).revision == 2


@pytest.mark.parametrize(
    "data",
    [
        "null",
        "{}",
        "bad",
        "[null]",
        '[{"id":true}]',
        json.dumps([MARKET | dict(icon_id="unknown")]),
        json.dumps([MARKET | dict(name="\n")]),
        json.dumps([MARKET | dict(name="\ud800")]),
        json.dumps([MARKET | dict(archived="false")]),
        json.dumps([MARKET | dict(envelope_id=1)]),
        json.dumps([MARKET | dict(id="01")]),
    ],
)
def test_invalid_children_never_erase_existing_rows(envelope, client, data):
    result = client.post(url(envelope), BASE | dict(revision=1, subcategories=data))
    assert result.status_code == 400
    assert envelope.subcategories.count() == 1


def test_type_change_confirmation_covers_child_choices(envelope, client):
    row = MARKET | dict(id=str(envelope.subcategories.get().pk))
    data = BASE | dict(envelope_type="required", revision=1, subcategories=json.dumps([row]))
    token = client.post(url(envelope, "type_preview"), data).json()["token"]
    response = client.post(url(envelope), data | dict(confirmation=token, subcategories="[]"))
    assert response.status_code == 409
    assert client.post(url(envelope), data | dict(confirmation=token)).status_code == 200
    assert envelope.subcategories.count() == 1


def test_database_unique_active_child_per_envelope(envelope):
    with pytest.raises(IntegrityError), transaction.atomic():
        EnvelopeSubcategory.objects.create(envelope=envelope, name="рЫНКИ", icon_id="food-cart")


@pytest.mark.parametrize("legacy", [False, True])
def test_used_child_archives_and_restores_but_never_deletes(owner, envelope, client, legacy):
    child = envelope.subcategories.get()
    account = create_account(
        owner,
        revision=1,
        name="Кошелёк",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount=100,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
    )
    if legacy:
        category = owner.budget.expense_categories.create(
            name="Базар", icon_id="food-cart", color_id="01", spending_type="everyday"
        )
        selection = dict(category_id=category.pk)
    else:
        selection = dict(envelope_id=envelope.pk, subcategory_id=child.pk, use_free=True)
    post_expense(
        owner,
        account_id=account.pk,
        amount="12.01",
        effective_date=date(2025, 2, 1),
        effective_time=time(10),
        submission_key=uuid4(),
        revision=2,
        **selection,
    )
    if legacy:
        LegacyCategoryMap.objects.create(
            category=category, envelope=envelope, subcategory=child, reviewed_revision=2
        )
    assert post(client, envelope, [], revision=3).status_code == 400
    row = MARKET | dict(id=child.pk)
    result = post(client, envelope, [row | dict(archived=True)], revision=3)
    info = result.json()["envelope"]
    assert not info["can_delete"]
    assert info["subcategories"][0]["used"]
    assert post(client, envelope, [], revision=4).status_code == 400
    history = client.get(
        url(envelope, "history"), {"month": "2025-02", "subcategory": child.pk}
    ).json()
    if legacy:
        assert not history["movements"] and not history["subcategories"]
    else:
        assert Decimal(history["subcategories"][0]["spent"]) == Decimal("12.01")
        assert history["subcategories"][0]["archived"]
    assert post(client, envelope, [row], revision=4).status_code == 200
    assert Envelope.objects.get(pk=envelope.pk).subcategories.get().pk == child.pk


def test_unused_legacy_map_keeps_root_when_unused_child_is_removed(owner, envelope, client):
    category = owner.budget.expense_categories.create(
        name="Доставка", icon_id="food-cart", color_id="01", spending_type="everyday"
    )
    mapping = LegacyCategoryMap.objects.create(
        category=category,
        envelope=envelope,
        subcategory=envelope.subcategories.get(),
        reviewed_revision=1,
    )
    assert post(client, envelope, []).status_code == 200
    mapping.refresh_from_db()
    assert mapping.subcategory_id is None and mapping.envelope_id == envelope.pk
    assert (
        client.post(url(envelope, "lifecycle"), dict(revision=2, action="delete")).status_code
        == 400
    )
