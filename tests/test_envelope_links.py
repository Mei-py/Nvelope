"""Cross-editor category defaults, revision and persistence checks."""

import json

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.http import Http404
from django.urls import reverse

from access.services import create_user
from budgets.models import Budget
from categories.deletion import preview_category_delete
from categories.models import ExpenseCategory, SpendingType
from categories.services import create_category, edit_category
from envelopes.models import Envelope, EnvelopeVersion
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = pytest.mark.django_db

DRAFT = dict(name="Продукты", envelope_type="everyday", icon_id="food-cart", color_id="17")


@pytest.fixture
def family(client):
    user = create_user("defaults_example")
    client.force_login(user)
    first = create_envelope(user, revision=0, draft=EnvelopeDraft(**DRAFT))
    second = create_envelope(user, revision=1, draft=EnvelopeDraft(**(DRAFT | {"name": "Досуг"})))
    parent = create_category(
        user,
        revision=2,
        name="Питание",
        icon_id="food-cart",
        color_id="17",
        spending_type=SpendingType.EVERYDAY,
        envelope_choice=str(first.pk),
    )

    def child(revision, name, **extra):
        return create_category(
            user, revision=revision, name=name, parent_id=parent.pk, icon_id="food-cart", **extra
        )

    inherited = child(3, "Рынки")
    skipped = child(4, "Доставка", envelope_choice="")
    assigned = child(5, "Кафе", envelope_choice=str(second.pk))
    return user, first, second, parent, inherited, skipped, assigned


def effective(*items):
    return [ExpenseCategory.objects.get(pk=item.pk).effective_envelope_id for item in items]


def test_inherited_and_explicit_exceptions_survive_parent_change(family, client):
    user, first, second, parent, inherited, skipped, assigned = family
    assert effective(inherited, skipped, assigned) == [first.pk, None, second.pk]
    assert inherited.default_envelope_id is None and skipped.exclude_from_parent
    for target in (assigned, inherited):
        with pytest.raises(ValidationError):
            preview_category_delete(user, target.pk, revision=6)
    url = reverse("category_edit", args=[parent.pk])
    data = dict(
        revision=6,
        kind="root",
        name=parent.name,
        icon_id=parent.icon_id,
        color_id=parent.color_id,
        spending_type=parent.spending_type,
        envelope_choice=str(second.pk),
    )
    preview = client.post(url, data).json()["reassignment"]
    assert preview["inherited"] == [inherited.name]
    assert effective(parent, inherited) == [first.pk, first.pk]
    response = client.post(url, data | {"confirmation": preview["confirmation"]})
    assert response.status_code == 200
    assert effective(parent, inherited, skipped, assigned) == [
        second.pk,
        second.pk,
        None,
        second.pk,
    ]
    assigned.refresh_from_db()
    assert assigned.default_envelope_id == second.pk
    assert client.post(url, data | {"confirmation": preview["confirmation"]}).status_code == 409
    assert Budget.objects.get(owner=user).revision == 7
    assert EnvelopeVersion.objects.count() == 2


def test_new_envelope_conflict_only_applied_after_confirmation(client, family):
    user, first, second, parent, inherited, skipped, assigned = family
    url = reverse("envelope_create")
    data = DRAFT | dict(name="Обеды", revision=6, category_ids=json.dumps([assigned.pk]))
    preview = client.post(url, data).json()
    assert preview["conflicts"]
    assert Envelope.objects.count() == 2
    assert Budget.objects.get(owner=user).revision == 6
    post = data | {"category_confirmation": preview["category_confirmation"]}
    assert client.post(url, post | {"category_ids": json.dumps([inherited.pk])}).status_code != 201
    assert effective(inherited, assigned) == [first.pk, second.pk]
    assert client.post(url, post).status_code == 201
    assert effective(inherited, skipped, assigned) == [
        first.pk,
        None,
        Envelope.objects.get(name="Обеды").pk,
    ]
    assert Budget.objects.get(owner=user).revision == 7


def test_foreign_envelope_or_category_cannot_modify_draft(client, family):
    user, first, second, parent, inherited, skipped, assigned = family
    other = create_user("another_defaults_owner")
    foreign = create_envelope(other, revision=0, draft=EnvelopeDraft(**DRAFT))
    category = create_category(
        other,
        revision=1,
        name="Жильё",
        icon_id="food-cart",
        color_id="17",
        spending_type=SpendingType.EVERYDAY,
    )
    with pytest.raises(Http404):
        edit_category(user, skipped.pk, revision=6, envelope_choice=str(foreign.pk))
    response = client.post(
        reverse("envelope_edit", args=[first.pk]),
        DRAFT | dict(name="Обеды", revision=6, category_ids=json.dumps([category.pk])),
    )
    assert response.status_code in (400, 404)
    first.refresh_from_db()
    assert first.name == DRAFT["name"]
    assert Budget.objects.get(owner=user).revision == 6
    assert effective(parent, inherited, skipped, assigned, category) == [
        first.pk,
        first.pk,
        None,
        second.pk,
        None,
    ]


def test_invalid_stored_link_cannot_leak_into_a_draft_or_preview(client, family):
    user, _, second, parent, _, _, assigned = family
    foreign = create_envelope(
        create_user("isolated_defaults_owner"), revision=0, draft=EnvelopeDraft(**DRAFT)
    )
    # Simulate a bad import bypassing model validation.
    ExpenseCategory.objects.filter(pk=assigned.pk).update(default_envelope=foreign)
    assert client.get(reverse("category_edit", args=[assigned.pk])).status_code == 404
    with pytest.raises(Http404):
        edit_category(user, parent.pk, revision=6, envelope_choice=str(second.pk))
    assert Budget.objects.get(owner=user).revision == 6


def test_database_rejects_contradictory_exclusions(family):
    _, _, _, parent, _, _, assigned = family
    for category in (parent, assigned):
        with pytest.raises(IntegrityError), transaction.atomic():
            ExpenseCategory.objects.filter(pk=category.pk).update(exclude_from_parent=True)


@pytest.mark.django_db(transaction=True)
def test_migration_protects_defaults_and_exclusions(family):
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    try:
        for clear_defaults in (False, True):
            if clear_defaults:
                ExpenseCategory.objects.update(default_envelope=None)
            with pytest.raises(IrreversibleError):
                MigrationExecutor(connection).migrate([("categories", "0001_initial")])
            assert ExpenseCategory.objects.filter(exclude_from_parent=True).count() == 1
    finally:
        MigrationExecutor(connection).migrate(latest)
