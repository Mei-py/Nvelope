from uuid import uuid4

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.services import create_user
from budgets.models import Budget
from categories.models import ExpenseCategory, SpendingType

pytestmark = pytest.mark.django_db(transaction=True)


def revision(owner):
    return Budget.objects.get(owner=owner).revision


def make_category(owner, name, parent=None, archived=False):
    return ExpenseCategory.objects.create(
        budget=owner.budget,
        name=name,
        icon_id="home-house" if parent is None else "finance-card",
        color_id="18" if parent is None else None,
        spending_type=SpendingType.EVERYDAY if parent is None else None,
        parent=parent,
        archived_at=timezone.now() if archived else None,
        archive_batch=uuid4() if archived else None,
    )


def root_draft(owner, **overrides):
    return {
        "kind": "root",
        "revision": str(revision(owner)),
        "name": "Питание",
        "icon_id": "home-house",
        "color_id": "18",
        "spending_type": SpendingType.EVERYDAY,
    } | overrides


def child_draft(owner, **overrides):
    return {
        "kind": "child",
        "revision": str(revision(owner)),
        "name": "Продукты",
        "icon_id": "finance-card",
    } | overrides


def snapshot(owner):
    return (
        revision(owner),
        list(ExpenseCategory.objects.filter(budget__owner=owner).order_by("pk").values()),
    )


@pytest.fixture
def owner(client):
    user = create_user("category_form_example")
    client.force_login(user)
    return user


def test_open_and_save_root_and_child_forms(client, owner):
    # Settings D247–D249: opening a draft is read-only, branch style is inherited.
    url = reverse("category_create")
    opened = client.get(url)
    assert opened.status_code == 200 and "no-store" in opened["Cache-Control"]
    assert opened.json() == {
        "revision": "0",
        "parents": [],
        "category": None,
        "envelope_groups": [],
    }
    assert revision(owner) == 0
    assert ExpenseCategory.objects.count() == 0
    result = client.post(url, root_draft(owner, name="  МоЯ    Ёлка "))
    assert result.status_code == 201
    parent = ExpenseCategory.objects.get(pk=result.json()["category_id"])
    assert (parent.name, parent.budget_id, parent.parent_id) == ("МоЯ Ёлка", owner.budget.pk, None)
    assert parent.color_id == "18" and parent.spending_type == SpendingType.EVERYDAY

    opened = client.get(url).json()
    assert opened["revision"] == "1"
    assert opened["parents"] == [
        {
            "id": str(parent.pk),
            "name": parent.name,
            "color_id": "18",
            "spending_type": SpendingType.EVERYDAY,
            "spending_type_label": SpendingType.EVERYDAY.label,
            "envelope_id": None,
        }
    ]
    created = client.post(url, child_draft(owner, name="Елка", parent_id=str(parent.pk)))
    assert created.status_code == 201
    leaf = ExpenseCategory.objects.get(pk=created.json()["category_id"])
    assert leaf.parent_id == parent.pk
    assert leaf.color_id is None and leaf.spending_type is None
    assert revision(owner) == 2

    edit_url = reverse("category_edit", args=[parent.pk])
    data = client.get(edit_url).json()
    assert data["category"] == {
        "id": str(parent.pk),
        "name": parent.name,
        "icon_id": "home-house",
        "color_id": "18",
        "spending_type": SpendingType.EVERYDAY,
        "parent_id": None,
        "envelope_choice": "",
    }
    assert data["revision"] == "2"
    assert (
        client.post(
            edit_url,
            root_draft(owner, name="Дом", color_id="01", spending_type=SpendingType.REQUIRED),
        ).status_code
        == 200
    )
    leaf.refresh_from_db()
    assert leaf.icon_id == "finance-card"
    assert leaf.effective_color_id == "01"
    assert leaf.effective_spending_type == SpendingType.REQUIRED

    leaf_url = reverse("category_edit", args=[leaf.pk])
    data = client.get(leaf_url).json()
    assert data["category"] == {
        "id": str(leaf.pk),
        "name": "Елка",
        "icon_id": "finance-card",
        "color_id": None,
        "spending_type": None,
        "parent_id": str(parent.pk),
        "envelope_choice": "inherit",
    }
    assert data["parents"][0]["color_id"] == "01"
    response = client.post(
        leaf_url, child_draft(owner, name="  Ремонт  ", icon_id="finance-wallet")
    )
    assert response.status_code == 200
    leaf.refresh_from_db()
    assert (leaf.name, leaf.icon_id, leaf.parent_id) == ("Ремонт", "finance-wallet", parent.pk)
    assert leaf.color_id is None and leaf.spending_type is None

    no_op = snapshot(owner)
    assert no_op[0] == 4
    response = client.post(leaf_url, child_draft(owner, name="Ремонт", icon_id="finance-wallet"))
    assert response.status_code == 200
    assert snapshot(owner) == no_op


def test_owned_drafts_and_parent_choices_exclude_foreign_archived_and_nested(client, owner):
    foreign = create_user("foreign_category_form_example")
    other_root = make_category(foreign, "Чужая")
    parent = make_category(owner, "Моя")
    leaf = make_category(owner, "Подкатегория", parent=parent)
    archived = make_category(owner, "Архив", archived=True)
    # Cross-budget parent ownership is a service/model invariant. A malformed
    # historical row must still be inaccessible through the edit endpoint.
    malformed = make_category(owner, "Повреждённая", parent=parent)
    ExpenseCategory.objects.filter(pk=malformed.pk).update(parent=other_root)
    before = snapshot(owner)
    foreign_before = snapshot(foreign)

    get = client.get(reverse("category_create"), {"budget_id": foreign.budget.pk})
    assert get.status_code == 200
    assert [choice["id"] for choice in get.json()["parents"]] == [str(parent.pk)]
    assert "Чужая" not in get.content.decode()

    for excluded in (archived, other_root, malformed):
        url = reverse("category_edit", args=[excluded.pk])
        assert client.get(url).status_code == 404
        assert client.post(url, root_draft(owner)).status_code == 404
    for excluded in (archived, other_root):
        rejected = client.post(
            reverse("category_create"), child_draft(owner, parent_id=str(excluded.pk))
        )
        assert rejected.status_code == 404

    response = client.post(reverse("category_create"), child_draft(owner, parent_id=str(leaf.pk)))
    assert response.status_code == 422
    assert "parent_id" in response.json()["errors"]
    assert snapshot(owner) == before
    assert snapshot(foreign) == foreign_before


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"name": " "}, "name"),
        ({"name": "a" * 101}, "name"),
        ({"name": "Новая\nкатегория"}, "name"),
        ({"icon_id": ""}, "icon_id"),
        ({"icon_id": "invented-icon"}, "icon_id"),
        ({"color_id": ""}, "color_id"),
        ({"color_id": "#FFAA00"}, "color_id"),
        ({"spending_type": ""}, "spending_type"),
        ({"spending_type": "another"}, "spending_type"),
        ({"kind": "another"}, "kind"),
        ({"revision": "NaN"}, "revision"),
    ],
)
def test_create_rejects_bad_fields_without_mutation(client, owner, overrides, error):
    before = snapshot(owner)
    response = client.post(reverse("category_create"), root_draft(owner, **overrides))
    assert response.status_code == 422
    assert error in response.json()["errors"]
    assert snapshot(owner) == before


def test_child_requires_owned_root_and_forbids_inherited_style_and_parent_changes(client, owner):
    parent = make_category(owner, "Дом")
    other = make_category(owner, "Покупки")
    leaf = make_category(owner, "Ремонт", parent=parent)
    before = snapshot(owner)
    create = reverse("category_create")
    edit = reverse("category_edit", args=[leaf.pk])
    for url, data, field in (
        (create, child_draft(owner), "parent_id"),
        (create, child_draft(owner, parent_id="oops"), "parent_id"),
        (create, child_draft(owner, parent_id=str(parent.pk), color_id="18"), "color_id"),
        (
            create,
            child_draft(owner, parent_id=str(parent.pk), spending_type=SpendingType.EVERYDAY),
            "spending_type",
        ),
        (edit, child_draft(owner, parent_id=str(other.pk)), "parent_id"),
        (edit, child_draft(owner, color_id="18"), "color_id"),
        (edit, child_draft(owner, spending_type=SpendingType.EVERYDAY), "spending_type"),
        (edit, root_draft(owner), "kind"),
        (create, root_draft(owner, parent_id=str(parent.pk)), "parent_id"),
    ):
        result = client.post(url, data)
        assert result.status_code == 422, (url, field)
        assert field in result.json()["errors"]
    assert snapshot(owner) == before


def test_duplicate_names_checked_across_levels_on_create_and_edit(client, owner):
    parent = make_category(owner, "Дом")
    leaf = make_category(owner, "Для ремонта", parent=parent)
    another = make_category(owner, "Обучение")
    foreign = create_user("duplicate_category_form_example")
    make_category(foreign, "Совпадение")
    archived = make_category(owner, "Совпадение", archived=True)
    before = snapshot(owner)
    create = reverse("category_create")
    for url, data in (
        (create, root_draft(owner, name="  ДЛЯ   ремонта  ")),
        (create, child_draft(owner, name="  ДОМ  ", parent_id=parent.pk)),
        (reverse("category_edit", args=[another.pk]), root_draft(owner, name="Для ремонта")),
        (reverse("category_edit", args=[leaf.pk]), child_draft(owner, name="  ДОМ  ")),
    ):
        response = client.post(url, data)
        assert response.status_code == 422
        assert "name" in response.json()["errors"]
    assert snapshot(owner) == before
    assert client.post(create, root_draft(owner, name="Совпадение")).status_code == 201
    archived.refresh_from_db()
    assert archived.archived_at is not None


def test_stale_create_and_edit_replays_cannot_repeat_writes(client, owner):
    create = reverse("category_create")
    data = root_draft(owner)
    created = client.post(create, data)
    assert created.status_code == 201
    parent = ExpenseCategory.objects.get(pk=created.json()["category_id"])
    before = snapshot(owner)
    # A user whose response was lost keeps the original revision.
    assert client.post(create, data).status_code == 409
    assert client.post(create, data | {"name": "Другая категория"}).status_code == 409
    assert snapshot(owner) == before

    edit = reverse("category_edit", args=[parent.pk])
    draft = root_draft(owner, name="Ремонт")
    assert client.post(edit, draft).status_code == 200
    after = snapshot(owner)
    assert client.post(edit, draft).status_code == 409
    assert client.post(edit, draft | {"name": "Обновление"}).status_code == 409
    assert snapshot(owner) == after


def test_mutation_routes_require_login_csrf_and_http_methods(client, owner):
    parent = make_category(owner, "Дом")
    strict = Client(enforce_csrf_checks=True)
    for url in (reverse("category_create"), reverse("category_edit", args=[parent.pk])):
        assert strict.get(url).url == f"{reverse('login')}?next={url}"
    strict.force_login(owner)
    before = snapshot(owner)
    for url in (reverse("category_create"), reverse("category_edit", args=[parent.pk])):
        assert strict.get(url).status_code == 200
        assert strict.post(url, root_draft(owner)).status_code == 403
        assert client.put(url, root_draft(owner)).status_code == 405
    assert snapshot(owner) == before
