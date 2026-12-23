from datetime import date

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.archiving import (
    archive_category,
    preview_category_archive,
    preview_category_restore,
    restore_category,
)
from categories.models import ExpenseCategory, SpendingType
from categories.services import create_category, edit_category

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner():
    return create_user("category_example")


def revision(user):
    return Budget.objects.get(owner=user).revision


def root(user, name="Питание", **changes):
    return create_category(
        user,
        **(
            {
                "revision": revision(user),
                "name": name,
                "icon_id": "home-house",
                "color_id": "01",
                "spending_type": SpendingType.EVERYDAY,
            }
            | changes
        ),
    )


def child(user, parent, name="Продукты", **changes):
    return create_category(
        user,
        **(
            {
                "revision": revision(user),
                "parent_id": parent.pk,
                "name": name,
                "icon_id": "finance-card",
            }
            | changes
        ),
    )


def snapshot(user):
    return (
        revision(user),
        list(ExpenseCategory.objects.filter(budget__owner=user).order_by("pk").values()),
    )


def archive(user, category):
    version = revision(user)
    preview = preview_category_archive(user, category.pk, revision=version)
    archive_category(user, category.pk, revision=version, confirmation=preview.token)
    category.refresh_from_db()


def restore(user, category, **changes):
    version = revision(user)
    preview = preview_category_restore(user, category.pk, revision=version, **changes)
    restore_category(user, category.pk, revision=version, confirmation=preview.token, **changes)
    category.refresh_from_db()


def test_category_creation_edit_and_branch_inheritance(owner):
    # Settings / D247-D249: personal namespace, branch style and individual icons.
    parent = root(owner, name="  МоЯ   Ёлка ")
    leaf = child(owner, parent, name="Елка")
    sibling = child(owner, parent, name="Кафе")
    assert parent.name == "МоЯ Ёлка"
    assert leaf.parent_id == parent.pk
    assert leaf.color_id is None and leaf.spending_type is None
    assert leaf.effective_color_id == "01"
    assert leaf.effective_spending_type == SpendingType.EVERYDAY
    assert revision(owner) == 3

    edit_category(
        owner,
        parent.pk,
        revision=3,
        name="  Домашние   покупки  ",
        icon_id="finance-wallet",
        color_id="18",
        spending_type=SpendingType.REQUIRED,
    )
    assert revision(owner) == 4
    parent.refresh_from_db()
    leaf.refresh_from_db()
    sibling.refresh_from_db()
    assert parent.name == "Домашние покупки"
    for row in (leaf, sibling):
        assert row.effective_color_id == "18"
        assert row.effective_spending_type == SpendingType.REQUIRED
        assert row.icon_id == "finance-card"

    edit_category(owner, leaf.pk, revision=4, icon_id="home-house", name="Овощи")
    leaf.refresh_from_db()
    sibling.refresh_from_db()
    assert leaf.name == "Овощи" and leaf.icon_id == "home-house"
    assert sibling.icon_id == "finance-card"
    before = snapshot(owner)
    edit_category(owner, leaf.pk, revision=5, name="  Овощи ", icon_id="home-house")
    assert snapshot(owner) == before


def test_category_writes_reject_stale_invalid_and_foreign_input(owner):
    parent = root(owner)
    leaf = child(owner, parent)
    other_parent = root(owner, "Досуг")
    stranger = create_user("foreign_category_example")
    foreign = root(stranger, parent.name)
    before = snapshot(owner)
    foreign_before = snapshot(stranger)
    for action in (
        lambda: root(owner, "  пИТАНИЕ "),
        lambda: child(owner, other_parent, name="продукты"),
        lambda: child(owner, leaf),
        lambda: child(owner, parent, color_id="01"),
        lambda: child(owner, parent, spending_type=SpendingType.EVERYDAY),
        lambda: root(owner, "Без цвета", color_id=None),
        lambda: root(owner, "Без типа", spending_type=None),
        lambda: root(owner, "Неизвестный значок", icon_id="unknown-icon"),
        lambda: edit_category(owner, parent.pk, revision=3, name="Продукты"),
        lambda: edit_category(owner, leaf.pk, revision=3, color_id="18"),
        lambda: edit_category(owner, leaf.pk, revision=3, parent_id=other_parent.pk),
        lambda: root(owner, "Устаревшая категория", revision=2),
        lambda: edit_category(owner, parent.pk, revision=2, name="Старое изменение"),
    ):
        with pytest.raises(ValidationError):
            action()
        assert snapshot(owner) == before
    with pytest.raises(Http404):
        child(owner, foreign, name="Чужой ребёнок")
    with pytest.raises(Http404):
        edit_category(owner, foreign.pk, revision=3, name="Чужое имя")
    with pytest.raises(PermissionDenied):
        create_category(
            AnonymousUser(),
            revision=0,
            name="Скрытая категория",
            icon_id="home-house",
            color_id="01",
            spending_type=SpendingType.REQUIRED,
        )
    assert snapshot(owner) == before
    assert snapshot(stranger) == foreign_before


def test_branch_archive_and_selective_restoration_preserve_history(owner):
    account = create_account(
        owner,
        revision=0,
        name="Кошелёк",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount="125,50",
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
    )
    account_before = Account.objects.values().get(pk=account.pk)
    opening_before = AccountMovement.objects.values().get(account=account)
    parent = root(owner)
    first = child(owner, parent)
    second = child(owner, parent, name="Кафе")
    earlier = child(owner, parent, name="Доставка")
    archive(owner, earlier)
    earlier_batch = earlier.archive_batch
    earlier_date = earlier.archived_at
    assert earlier_batch.version == 4
    parent.refresh_from_db()
    first.refresh_from_db()
    second.refresh_from_db()
    assert parent.archived_at is first.archived_at is second.archived_at is None

    before = snapshot(owner)
    version = revision(owner)
    preview = preview_category_archive(owner, parent.pk, revision=version)
    assert {entry.id for entry in preview.entries} == {parent.pk, first.pk, second.pk}
    assert {entry.name for entry in preview.entries} == {parent.name, first.name, second.name}
    assert snapshot(owner) == before
    archive_category(owner, parent.pk, revision=version, confirmation=preview.token)
    assert revision(owner) == version + 1
    for row in (parent, first, second, earlier):
        row.refresh_from_db()
    assert parent.archive_batch.version == 4
    assert parent.archive_batch == first.archive_batch == second.archive_batch
    assert parent.archived_at == first.archived_at == second.archived_at
    assert parent.archive_batch != earlier_batch
    assert earlier.archive_batch == earlier_batch
    assert earlier.archived_at == earlier_date

    before = snapshot(owner)
    version = revision(owner)
    with pytest.raises(ValidationError):
        preview_category_restore(owner, first.pk, revision=version)
    assert snapshot(owner) == before
    preview = preview_category_restore(owner, parent.pk, revision=version)
    assert {entry.id for entry in preview.entries} == {parent.pk, first.pk, second.pk}
    assert snapshot(owner) == before
    restore_category(owner, parent.pk, revision=version, confirmation=preview.token)
    assert revision(owner) == version + 1
    for row in (parent, first, second, earlier):
        row.refresh_from_db()
    for row in (parent, first, second):
        assert row.archived_at is None and row.archive_batch is None
    assert earlier.archive_batch == earlier_batch
    assert earlier.archived_at == earlier_date
    restore(owner, earlier)
    assert earlier.archived_at is None and earlier.archive_batch is None
    assert revision(owner) == version + 2
    assert Account.objects.values().get(pk=account.pk) == account_before
    assert AccountMovement.objects.values().get(account=account) == opening_before


def test_restore_conflicts_and_replacement_names_are_atomic(owner):
    parent = root(owner, "Дом")
    leaf = child(owner, parent, "Продукты")
    archive(owner, parent)
    root(owner, "дом")
    active = root(owner, "ПРОДУКТЫ")
    version = revision(owner)
    before = snapshot(owner)

    for replacements in (
        {},
        {parent.pk: "Дом 2"},
        {parent.pk: "  Ёлка ", leaf.pk: "ёЛКА"},
        {active.pk: "Чужая замена"},
    ):
        with pytest.raises(ValidationError):
            preview_category_restore(
                owner, parent.pk, revision=version, replacement_names=replacements
            )
        assert snapshot(owner) == before

    replacements = {parent.pk: "  МоЯ   Ёлка ", leaf.pk: "моя елка"}
    preview = preview_category_restore(
        owner, parent.pk, revision=version, replacement_names=replacements
    )
    assert {entry.id: entry.proposed_name for entry in preview.entries} == {
        parent.pk: "МоЯ Ёлка",
        leaf.pk: "моя елка",
    }
    assert snapshot(owner) == before
    with pytest.raises(ValidationError):
        restore_category(
            owner,
            parent.pk,
            revision=version,
            replacement_names=replacements | {leaf.pk: "Другое имя"},
            confirmation=preview.token,
        )
    assert snapshot(owner) == before
    restore_category(
        owner,
        parent.pk,
        revision=version,
        replacement_names=replacements,
        confirmation=preview.token,
    )
    parent.refresh_from_db()
    leaf.refresh_from_db()
    assert parent.name == "МоЯ Ёлка" and leaf.name == "моя елка"
    assert parent.archived_at is leaf.archived_at is None
    assert revision(owner) == version + 1


def test_archive_rejects_stale_tampered_and_foreign_previews(owner):
    parent = root(owner)
    leaf = child(owner, parent)
    stranger = create_user("another_category_example")
    foreign = root(stranger)
    version = revision(owner)
    preview = preview_category_archive(owner, parent.pk, revision=version)
    before = snapshot(owner)
    foreign_before = snapshot(stranger)
    with pytest.raises(Http404):
        preview_category_archive(owner, foreign.pk, revision=version)
    with pytest.raises(Http404):
        archive_category(owner, foreign.pk, revision=version, confirmation=preview.token)
    with pytest.raises(ValidationError):
        archive_category(owner, leaf.pk, revision=version, confirmation=preview.token)
    with pytest.raises(ValidationError):
        archive_category(owner, parent.pk, revision=version, confirmation="tampered")
    assert snapshot(owner) == before
    assert snapshot(stranger) == foreign_before
    child(owner, parent, "Новый ребёнок")
    before = snapshot(owner)
    with pytest.raises(ValidationError):
        archive_category(owner, parent.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before
    archive(owner, parent)
    before = snapshot(owner)
    with pytest.raises(Http404):
        edit_category(owner, parent.pk, revision=revision(owner), name="Архивная")
    with pytest.raises(Http404):
        child(owner, parent, name="Архивная подкатегория")
    with pytest.raises(Http404):
        preview_category_restore(stranger, parent.pk, revision=revision(stranger))
    with pytest.raises(Http404):
        restore_category(
            stranger, parent.pk, revision=revision(stranger), confirmation=preview.token
        )
    assert snapshot(owner) == before


def test_restore_rejects_stale_preview_and_foreign_replacement(owner):
    parent = root(owner)
    child(owner, parent)
    archive(owner, parent)
    stranger = create_user("restore_foreign_example")
    foreign = root(stranger, "Чужая")
    version = revision(owner)
    before = snapshot(owner)
    foreign_before = snapshot(stranger)
    preview = preview_category_restore(owner, parent.pk, revision=version)
    with pytest.raises(Http404):
        preview_category_restore(
            owner,
            parent.pk,
            revision=version,
            replacement_names={foreign.pk: "Подмена"},
        )
    with pytest.raises(ValidationError):
        restore_category(owner, parent.pk, revision=version, confirmation="tampered")
    assert snapshot(owner) == before
    root(owner, parent.name)
    before = snapshot(owner)
    with pytest.raises(ValidationError):
        restore_category(owner, parent.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before
    assert snapshot(stranger) == foreign_before


@pytest.mark.parametrize("operation", ["archive", "restore"])
def test_branch_write_rolls_back_if_revision_write_fails(owner, monkeypatch, operation):
    parent = root(owner)
    child(owner, parent)
    if operation == "restore":
        archive(owner, parent)
        preview_fn, save_fn = preview_category_restore, restore_category
    else:
        preview_fn, save_fn = preview_category_archive, archive_category
    version = revision(owner)
    before = snapshot(owner)
    preview = preview_fn(owner, parent.pk, revision=version)

    def fail_revision(*args, **kwargs):
        raise RuntimeError("revision write failed")

    with monkeypatch.context() as patch:
        patch.setattr(Budget, "save", fail_revision)
        with pytest.raises(RuntimeError, match="revision write failed"):
            save_fn(owner, parent.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before
    save_fn(owner, parent.pk, revision=version, confirmation=preview.token)
    assert revision(owner) == version + 1
