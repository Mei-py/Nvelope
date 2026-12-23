from uuid import uuid4

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.services import create_user
from budgets.models import Budget
from categories.models import ExpenseCategory, IncomeSource, SpendingType

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("archive_action_example")
    client.force_login(user)
    return user


def revision(owner):
    return str(Budget.objects.get(owner=owner).revision)


def category(owner, name, *, parent=None, batch=None):
    return ExpenseCategory.objects.create(
        budget=owner.budget,
        name=name,
        icon_id="home-house" if parent is None else "finance-card",
        color_id="18" if parent is None else None,
        spending_type=SpendingType.EVERYDAY if parent is None else None,
        parent=parent,
        archived_at=timezone.now() if batch else None,
        archive_batch=batch,
    )


def source(owner, name, *, archived=False):
    return IncomeSource.objects.create(
        budget=owner.budget,
        name=name,
        icon_id="finance-wallet",
        color_id="01",
        archived_at=timezone.now() if archived else None,
    )


def snapshot(owner):
    return (
        revision(owner),
        list(ExpenseCategory.objects.filter(budget__owner=owner).order_by("pk").values()),
        list(IncomeSource.objects.filter(budget__owner=owner).order_by("pk").values()),
    )


def action_url(action, record):
    return reverse(action, args=[record.pk])


def post(client, owner, action, record, **fields):
    return client.post(action_url(action, record), {"revision": revision(owner)} | fields)


def preview(client, owner, action, record, **fields):
    before = snapshot(owner)
    result = post(client, owner, action, record, **fields)
    assert result.status_code == 200, result.content
    assert "no-store" in result["Cache-Control"]
    assert snapshot(owner) == before
    data = result.json()
    assert data["revision"] == before[0]
    assert data["target_id"] == str(record.pk)
    assert data["count"] == len(data["entries"])
    assert data["confirmation"]
    return data


def confirm(client, owner, action, record, data, **fields):
    before = int(revision(owner))
    result = post(
        client,
        owner,
        action,
        record,
        revision=data["revision"],
        confirmation=data["confirmation"],
        **fields,
    )
    assert result.status_code == 200, result.content
    assert result.json()["message"]
    assert int(revision(owner)) == before + 1
    return result


def entries(data):
    return {entry["id"]: entry for entry in data["entries"]}


def test_archive_preview_and_selective_restore_with_replay(client, owner):
    # D250/D269: only the active children join this archive batch.
    root = category(owner, "Дом")
    child = category(owner, "Ремонт", parent=root)
    earlier = category(owner, "Мебель", parent=root, batch=uuid4())
    earlier_batch = earlier.archive_batch

    archived = preview(client, owner, "category_archive", root)
    assert set(entries(archived)) == {str(root.pk), str(child.pk)}
    assert archived["retained_names"] == [earlier.name]
    child_entry = entries(archived)[str(child.pk)]
    assert child_entry["parent_id"] == str(root.pk)
    assert child_entry["parent_name"] == root.name
    assert child_entry["color_id"] == root.color_id
    assert child_entry["icon_id"] == child.icon_id

    before = snapshot(owner)
    assert post(client, owner, "category_archive", root, confirmation="tampered").status_code == 409
    assert snapshot(owner) == before
    confirm(client, owner, "category_archive", root, archived)
    root.refresh_from_db()
    child.refresh_from_db()
    earlier.refresh_from_db()
    assert root.archived_at and child.archived_at
    assert root.archive_batch == child.archive_batch
    assert earlier.archive_batch == earlier_batch

    before = snapshot(owner)
    assert (
        post(
            client,
            owner,
            "category_archive",
            root,
            revision=archived["revision"],
            confirmation=archived["confirmation"],
        ).status_code
        == 409
    )
    blocked = post(client, owner, "category_restore", child)
    assert blocked.status_code == 422
    assert "parent" in blocked.json()["errors"]
    assert snapshot(owner) == before

    restored = preview(client, owner, "category_restore", root)
    assert set(entries(restored)) == {str(root.pk), str(child.pk)}
    assert restored["retained_names"] == [earlier.name]
    confirm(client, owner, "category_restore", root, restored)
    root.refresh_from_db()
    child.refresh_from_db()
    earlier.refresh_from_db()
    assert root.archived_at is None and root.archive_batch is None
    assert child.archived_at is None and child.archive_batch is None
    assert earlier.archived_at and earlier.archive_batch == earlier_batch
    confirm(
        client,
        owner,
        "category_restore",
        earlier,
        preview(client, owner, "category_restore", earlier),
    )
    earlier.refresh_from_db()
    assert earlier.archived_at is None


def test_restore_conflicting_branch_names_requires_fresh_confirmation(client, owner):
    batch = uuid4()
    root = category(owner, "Дом", batch=batch)
    child = category(owner, "Ремонт", parent=root, batch=batch)
    unchanged = category(owner, "Мебель", parent=root, batch=batch)
    earlier = category(owner, "Посуда", parent=root, batch=uuid4())
    category(owner, "дом")
    active = category(owner, "Досуг")
    category(owner, "ремонт", parent=active)

    action = "category_restore"
    before = snapshot(owner)
    conflict = post(client, owner, action, root)
    assert conflict.status_code == 422
    data = conflict.json()
    assert set(data["errors"]) == {f"names.{root.pk}", f"names.{child.pk}"}
    assert set(entries(data)) == {str(root.pk), str(child.pk), str(unchanged.pk)}
    assert data["retained_names"] == [earlier.name]
    assert not data.get("confirmation")
    assert snapshot(owner) == before

    duplicate_proposal = {
        f"names.{root.pk}": "Быт",
        f"names.{child.pk}": "быт",
    }
    duplicate = post(client, owner, action, root, **duplicate_proposal)
    assert duplicate.status_code == 422
    assert set(duplicate.json()["errors"]) == {f"names.{root.pk}", f"names.{child.pk}"}
    assert snapshot(owner) == before

    names = {f"names.{root.pk}": "  Новый   дом ", f"names.{child.pk}": "Мелкий ремонт"}
    fresh = preview(client, owner, action, root, **names)
    assert entries(fresh)[str(root.pk)]["proposed_name"] == "Новый дом"
    assert entries(fresh)[str(child.pk)]["proposed_name"] == "Мелкий ремонт"
    assert entries(fresh)[str(unchanged.pk)]["proposed_name"] == unchanged.name
    changed = names | {f"names.{child.pk}": "Другой ремонт"}
    tampered = post(client, owner, action, root, confirmation=fresh["confirmation"], **changed)
    assert tampered.status_code == 409
    assert snapshot(owner) == before
    confirm(client, owner, action, root, fresh, **names)
    root.refresh_from_db()
    child.refresh_from_db()
    unchanged.refresh_from_db()
    earlier.refresh_from_db()
    assert (root.name, child.name) == ("Новый дом", "Мелкий ремонт")
    assert root.archived_at is None and child.archived_at is None and unchanged.archived_at is None
    assert earlier.archived_at


@pytest.mark.parametrize("archived", [False, True])
def test_delete_single_unused_leaf_and_protect_parent(client, owner, archived):
    root = category(owner, "Дом")
    leaf = category(owner, "Ремонт", parent=root, batch=uuid4() if archived else None)
    other = category(owner, "Кафе")
    before = snapshot(owner)
    protected = post(client, owner, "category_delete", root)
    assert protected.status_code == 422
    assert snapshot(owner) == before

    signed = preview(client, owner, "category_delete", leaf)
    assert tuple(entries(signed)) == (str(leaf.pk),)
    confirm(client, owner, "category_delete", leaf, signed)
    assert not ExpenseCategory.objects.filter(pk=leaf.pk).exists()
    assert ExpenseCategory.objects.filter(pk=root.pk).exists()
    assert ExpenseCategory.objects.filter(pk=other.pk).exists()
    assert post(
        client,
        owner,
        "category_delete",
        leaf,
        revision=signed["revision"],
        confirmation=signed["confirmation"],
    ).status_code in (404, 409)
    confirm(client, owner, "category_delete", root, preview(client, owner, "category_delete", root))
    assert not ExpenseCategory.objects.filter(pk=root.pk).exists()
    assert ExpenseCategory.objects.filter(pk=other.pk).exists()


def test_delete_confirmation_rechecks_children_and_revision(client, owner):
    root = category(owner, "Дом")
    signed = preview(client, owner, "category_delete", root)
    # A dependency appearing after preview must be caught even without a revision change.
    category(owner, "Новое", parent=root)
    before = snapshot(owner)
    result = post(client, owner, "category_delete", root, confirmation=signed["confirmation"])
    assert result.status_code == 422
    assert snapshot(owner) == before


def test_source_archive_restore_conflict_preserves_style(client, owner):
    row = source(owner, "Премия")
    archived = preview(client, owner, "source_archive", row)
    assert tuple(entries(archived)) == (str(row.pk),)
    confirm(client, owner, "source_archive", row, archived)
    row.refresh_from_db()
    assert row.archived_at
    active = source(owner, "премия")
    before = snapshot(owner)
    conflict = post(client, owner, "source_restore", row)
    assert conflict.status_code == 422
    assert "name" in conflict.json()["errors"]
    assert entries(conflict.json())[str(row.pk)]["name"] == row.name
    assert not conflict.json().get("confirmation")
    assert snapshot(owner) == before
    reserved = post(client, owner, "source_restore", row, name="  бЕз   источника ")
    assert reserved.status_code == 422
    assert snapshot(owner) == before
    fresh = preview(client, owner, "source_restore", row, name="  Регулярная   премия")
    assert entries(fresh)[str(row.pk)]["proposed_name"] == "Регулярная премия"
    confirm(client, owner, "source_restore", row, fresh, name="  Регулярная   премия")
    row.refresh_from_db()
    assert row.archived_at is None
    assert (row.name, row.icon_id, row.color_id) == ("Регулярная премия", "finance-wallet", "01")
    assert IncomeSource.objects.filter(pk=active.pk, archived_at__isnull=True).exists()


def test_action_ownership_csrf_and_post_only(client, owner):
    stranger = create_user("foreign_archive_action_example")
    root = category(owner, "Дом")
    row = source(owner, "Премия")
    foreign_root = category(stranger, "Чужая")
    foreign_source = source(stranger, "Чужой")
    foreign_archived = category(stranger, "Чужой архив", batch=uuid4())
    other_archived = source(stranger, "Чужой доход", archived=True)
    before = snapshot(owner)
    foreign_before = snapshot(stranger)
    for action, record in (
        ("category_archive", foreign_root),
        ("category_restore", foreign_archived),
        ("category_delete", foreign_root),
        ("source_archive", foreign_source),
        ("source_restore", other_archived),
    ):
        result = post(client, owner, action, record)
        assert result.status_code == 404
        assert record.name not in result.content.decode()
    assert snapshot(owner) == before
    assert snapshot(stranger) == foreign_before

    strict = Client(enforce_csrf_checks=True)
    url = action_url("category_archive", root)
    strict.force_login(owner)
    assert strict.get(url).status_code == 405
    assert strict.post(url, {"revision": revision(owner)}).status_code == 403
    strict.get(reverse("settings"))
    token = strict.cookies["csrftoken"].value
    result = strict.post(url, {"revision": revision(owner)}, HTTP_X_CSRFTOKEN=token)
    assert result.status_code == 200
    assert (
        strict.post(
            url, {"revision": revision(owner), "confirmation": result.json()["confirmation"]}
        ).status_code
        == 403
    )
    assert snapshot(owner) == before

    anonymous = Client()
    assert anonymous.post(action_url("source_archive", row), {"revision": "0"}).status_code == 302


@pytest.mark.parametrize(
    "fields",
    [
        {"revision": "-1"},
        {"revision": "1.5"},
        {"revision": "9223372036854775808"},
        {"revision": ["0", "0"]},
        {"confirmation": ""},
        {"confirmation": ["one", "two"]},
        {"budget_id": "1"},
        {"names.1": "Недопустимо"},
    ],
)
def test_archive_rejects_malformed_or_extra_fields(client, owner, fields):
    root = category(owner, "Дом")
    before = snapshot(owner)
    result = post(client, owner, "category_archive", root, **fields)
    assert result.status_code in (409, 422)
    assert snapshot(owner) == before


def test_restore_rejects_malformed_and_non_affected_replacements(client, owner):
    root = category(owner, "Дом", batch=uuid4())
    other = category(owner, "Досуг")
    foreign = create_user("foreign_replacement_example")
    foreign_root = category(foreign, "Чужой")
    before = snapshot(owner)
    foreign_before = snapshot(foreign)
    action = "category_restore"
    for fields, status in (
        ({"names.bad": "Другое"}, 422),
        ({"names.0": "Другое"}, 422),
        ({"names.9223372036854775808": "Другое"}, 422),
        ({f"names.{root.pk}": ["А", "Б"]}, 422),
        ({f"names.{other.pk}": "Другое"}, 422),
        ({f"names.{foreign_root.pk}": "Чужой"}, 404),
        ({f"names.{root.pk}": "a" * 101}, 422),
    ):
        result = post(client, owner, action, root, **fields)
        assert result.status_code == status, (fields, result.content)
    assert snapshot(owner) == before
    assert snapshot(foreign) == foreign_before


def test_stale_action_preview_and_cross_action_signature_rejected(client, owner):
    root = category(owner, "Дом")
    other = source(owner, "Оклад")
    arch = preview(client, owner, "category_archive", root)
    before = snapshot(owner)
    assert (
        post(client, owner, "category_delete", root, confirmation=arch["confirmation"]).status_code
        == 409
    )
    assert snapshot(owner) == before
    confirm(client, owner, "source_archive", other, preview(client, owner, "source_archive", other))
    before = snapshot(owner)
    assert (
        post(client, owner, "category_archive", root, revision=arch["revision"]).status_code == 409
    )
    assert (
        post(
            client,
            owner,
            "category_archive",
            root,
            revision=arch["revision"],
            confirmation=arch["confirmation"],
        ).status_code
        == 409
    )
    assert snapshot(owner) == before
