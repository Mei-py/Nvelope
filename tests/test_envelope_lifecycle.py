"""Lifecycle previews, ownership, irreversible writes and rollback (stage 2.7)."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from django.db import connections
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.services import create_user
from budgets.models import Budget
from categories.models import ExpenseCategory, SpendingType
from envelopes.models import Envelope, EnvelopeVersion
from envelopes.services import EnvelopeDraft, create_envelope, edit_envelope

pytestmark = pytest.mark.django_db
DRAFT = EnvelopeDraft(
    name="Продукты",
    envelope_type="everyday",
    icon_id="food-cart",
    color_id="17",
    description="На неделю",
    is_favorite=True,
)


@pytest.fixture
def owner(client):
    user = create_user("archive_envelopes_example")
    client.force_login(user)
    return user


@pytest.fixture
def card(owner):
    return create_envelope(owner, revision=0, draft=DRAFT)


def endpoint(card, route="lifecycle"):
    return reverse("envelope_" + route, args=[card.pk])


def revision(card):
    return Budget.objects.get(pk=card.budget_id).revision


def preview(client, card, action):
    draft = {"revision": revision(card), "action": action}
    response = client.post(endpoint(card), draft)
    assert response.status_code == 200, response.content
    assert "no-store" in response["Cache-Control"]
    assert revision(card) == draft["revision"]
    return draft | {"confirmation": response.json()["confirmation"]}


def apply_action(client, card, action):
    data = preview(client, card, action)
    response = client.post(endpoint(card), data)
    assert response.status_code == 200, response.content
    assert response.json()["success"]
    assert revision(card) == data["revision"] + 1


def test_archive_clears_defaults_and_restore_preserves_exceptions(owner, client, card):
    other = create_envelope(owner, revision=1, draft=replace(DRAFT, name="Досуг"))

    def root(name, envelope):
        return ExpenseCategory.objects.create(
            budget=card.budget,
            name=name,
            spending_type=SpendingType.EVERYDAY,
            icon_id="food-cart",
            color_id="17",
            default_envelope=envelope,
        )

    def child(name, parent, envelope=None, **extra):
        return ExpenseCategory.objects.create(
            budget=card.budget,
            name=name,
            parent=parent,
            icon_id="food-cart",
            default_envelope=envelope,
            **extra,
        )

    parent = root("Питание", card)
    inherited = child("Рынки", parent)
    keep = child("Кафе", parent, other)
    override = child("Обеды", root("Отдых", other), card)
    archived = child("Бывшая", parent, card, archived_at=timezone.now(), archive_batch=uuid4())
    versions = list(card.versions.values())
    assert not client.get(endpoint(card, "details")).json()["envelope"]["can_delete"]
    assert client.post(endpoint(card), {"action": "delete", "revision": 2}).status_code == 400
    apply_action(client, card, "archive")
    card.refresh_from_db()
    assert card.archived_at and card.favorite_slot is None
    assert not ExpenseCategory.objects.filter(default_envelope=card).exists()
    for item in (parent, inherited, keep, override, archived):
        item.refresh_from_db()
    assert parent.effective_envelope_id is None and inherited.effective_envelope_id is None
    assert keep.effective_envelope_id == other.pk
    assert override.exclude_from_parent and override.effective_envelope_id is None
    assert archived.archived_at and archived.archive_batch
    assert client.get(endpoint(card, "details")).status_code == 404
    assert (
        client.get(endpoint(card, "archived_history"), {"month": "2026-02"}).json()["month"]
        == "2026-02"
    )
    assert client.get(endpoint(card, "archived_details")).json()["envelope"]["name"] == card.name
    apply_action(client, card, "restore")
    card.refresh_from_db()
    assert card.archived_at is None and card.favorite_slot is None
    assert card.description == DRAFT.description and card.color_id == DRAFT.color_id
    assert list(card.versions.values()) == versions
    assert not ExpenseCategory.objects.filter(default_envelope=card).exists()
    assert client.get(endpoint(card, "archived_details")).status_code == 404
    assert client.get(endpoint(card, "archived_history")).status_code == 404


def test_restore_duplicate_requires_replacement_and_versions_it(client, owner, card):
    apply_action(client, card, "archive")
    active = create_envelope(owner, revision=2, draft=replace(DRAFT, name="продукты"))
    data = {"action": "restore", "revision": 3}
    initial = client.post(endpoint(card), data).json()
    assert initial["name_conflict"] and initial["confirmation"] is None
    for invalid in ("ПРОДУКТЫ", "я" * 101):
        response = client.post(endpoint(card), data | {"name": invalid})
        assert response.status_code == 400 and "name" in response.json()["errors"]
        assert revision(card) == 3
    data["name"] = "  Еда   дома "
    data["confirmation"] = client.post(endpoint(card), data).json()["confirmation"]
    assert data["confirmation"]
    assert client.post(endpoint(card), data | {"name": "Другое"}).status_code in (400, 409)
    saved = client.post(endpoint(card), data)
    assert saved.status_code == 200, saved.content
    card.refresh_from_db()
    active.refresh_from_db()
    assert card.name == "Еда дома" and card.archived_at is None
    assert active.name == "продукты" and active.is_favorite
    assert list(card.versions.order_by("pk").values_list("name", "budget_revision")) == [
        ("Продукты", 1),
        ("Еда дома", 4),
    ]


def test_unused_delete_removes_only_its_versions(client, owner, card):
    edit_envelope(owner, card.pk, revision=1, draft=replace(DRAFT, name="Покупки"))
    keep = create_envelope(owner, revision=2, draft=DRAFT)
    assert client.get(endpoint(card, "details")).json()["envelope"]["can_delete"]
    assert card.versions.count() == 2
    apply_action(client, card, "delete")
    assert list(Envelope.objects.values_list("pk", flat=True)) == [keep.pk]
    assert list(EnvelopeVersion.objects.values_list("envelope_id", flat=True)) == [keep.pk]


def test_preview_is_bound_to_owner_target_action_and_revision(client, owner, card):
    second = create_envelope(owner, revision=1, draft=replace(DRAFT, name="Книги"))
    data = preview(client, card, "archive")
    assert client.post(endpoint(second), data).status_code in (400, 409)
    assert client.post(endpoint(card), data | {"action": "delete"}).status_code in (400, 409)
    assert revision(card) == 2
    edit_envelope(owner, second.pk, revision=2, draft=replace(DRAFT, name="Истории"))
    assert client.post(endpoint(card), data).status_code == 409
    assert client.post(endpoint(card), data | {"revision": 3}).status_code in (400, 409)
    assert revision(card) == 3
    card.refresh_from_db()
    assert card.archived_at is None and card.is_favorite


def test_preview_expires_on_next_budget_day(client, card, monkeypatch):
    proposal = preview(client, card, "delete")
    tomorrow = timezone.now() + timedelta(days=1)
    monkeypatch.setattr(timezone, "now", lambda: tomorrow)
    assert client.post(endpoint(card), proposal).status_code == 409
    assert revision(card) == 1 and card.versions.count() == 1


def test_unexpected_and_ambiguous_submissions_do_not_mutate(client, card):
    data = {"action": "archive", "revision": 1}
    for fields in (
        {"action": ["archive", "delete"]},
        {"revision": [0, 1]},
        {"archived_at": "2026-03-01"},
        {"name": "Переименование"},
        {"confirmation": ""},
    ):
        assert client.post(endpoint(card), data | fields).status_code in (400, 409)
    card.refresh_from_db()
    assert card.archived_at is None and revision(card) == 1


def test_lifecycle_and_archive_owner_scope_methods_csrf(client, owner, card):
    archive = reverse("envelope_archive")
    assert Client().get(archive).status_code == 302
    assert client.get(endpoint(card)).status_code == 405
    assert client.post(archive).status_code == 405
    protected = Client(enforce_csrf_checks=True)
    protected.force_login(owner)
    assert protected.post(endpoint(card), {"revision": 1, "action": "archive"}).status_code == 403
    other = Client()
    other.force_login(create_user("other_envelope_archive"))
    assert other.post(endpoint(card), {"revision": 1, "action": "archive"}).status_code == 404
    apply_action(client, card, "archive")
    assert card.name in client.get(archive).content.decode()
    assert card.name not in other.get(archive).content.decode()
    for route in ("archived_details", "archived_history"):
        assert other.get(endpoint(card, route)).status_code == 404
    assert other.post(endpoint(card), {"revision": 2, "action": "restore"}).status_code == 404


@pytest.mark.parametrize("balance", ["-0.01", "0.01"])
def test_balance_rechecked_at_confirmation(client, card, monkeypatch, balance):
    data = preview(client, card, "archive")
    monkeypatch.setattr("envelopes.lifecycle.current_balance", lambda envelope: Decimal(balance))
    assert client.post(endpoint(card), data).status_code in (400, 409)
    assert client.post(endpoint(card), {"revision": 1, "action": "delete"}).status_code == 400
    card.refresh_from_db()
    assert card.archived_at is None and card.is_favorite and revision(card) == 1


def test_history_blocks_deletion_even_at_zero(client, card, monkeypatch):
    draft = preview(client, card, "delete")
    monkeypatch.setattr("envelopes.lifecycle.has_history", lambda envelope: True)
    assert client.post(endpoint(card), draft).status_code in (400, 409)
    assert not client.get(endpoint(card, "details")).json()["envelope"]["can_delete"]
    apply_action(client, card, "archive")


@pytest.mark.parametrize("action", ["archive", "delete"])
def test_failed_revision_write_rolls_back_every_change(client, card, action, monkeypatch):
    if action == "archive":
        ExpenseCategory.objects.create(
            budget=card.budget,
            name="Питание",
            icon_id="food-cart",
            color_id="17",
            spending_type=SpendingType.EVERYDAY,
            default_envelope=card,
        )
    data = preview(client, card, action)

    def snapshot():
        return [
            list(model.objects.order_by("pk").values())
            for model in (Budget, Envelope, EnvelopeVersion, ExpenseCategory)
        ]

    def fail(*args, **kwargs):
        raise RuntimeError("revision write failed")

    before = snapshot()
    monkeypatch.setattr(Budget, "save", fail)
    with pytest.raises(RuntimeError, match="revision write failed"):
        client.post(endpoint(card), data)
    assert snapshot() == before


@pytest.mark.django_db(transaction=True)
def test_concurrent_archive_and_delete_can_commit_only_once(owner, card, client):
    tabs = [Client(), Client()]
    for tab in tabs:
        tab.force_login(owner)
    drafts = [preview(client, card, action) for action in ("archive", "delete")]
    barrier = Barrier(2)

    def send(i):
        try:
            barrier.wait(timeout=10)
            return tabs[i].post(endpoint(card), drafts[i]).status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(send, range(2), timeout=30))
    assert statuses[0] == 200 and statuses[1] in (404, 409)
    assert revision(card) == 2
    assert not Envelope.objects.filter(archived_at__isnull=True).exists()
    assert EnvelopeVersion.objects.count() == Envelope.objects.count()
