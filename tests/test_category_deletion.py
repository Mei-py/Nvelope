from datetime import date
from uuid import uuid4

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.archiving import (
    archive_category,
    preview_category_archive,
    preview_category_restore,
)
from categories.deletion import delete_category, preview_category_delete
from categories.models import ExpenseCategory, SpendingType
from categories.services import create_category, edit_category

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner():
    return create_user("category_deletion_example")


def revision(user):
    return Budget.objects.get(owner=user).revision


def root(user, name="Питание"):
    return create_category(
        user,
        revision=revision(user),
        name=name,
        icon_id="home-house",
        color_id="01",
        spending_type=SpendingType.EVERYDAY,
    )


def child(user, parent, name="Продукты"):
    return create_category(
        user,
        revision=revision(user),
        parent_id=parent.pk,
        name=name,
        icon_id="finance-card",
    )


def archive(user, category):
    version = revision(user)
    preview = preview_category_archive(user, category.pk, revision=version)
    archive_category(user, category.pk, revision=version, confirmation=preview.token)
    category.refresh_from_db()


def snapshot(user):
    return (
        revision(user),
        list(ExpenseCategory.objects.filter(budget__owner=user).order_by("pk").values()),
    )


@pytest.mark.parametrize("is_child", [False, True])
@pytest.mark.parametrize("archived", [False, True])
def test_delete_single_unused_category_preserves_other_records(owner, is_child, archived):
    # Settings / D251: delete one active or archived unused category after confirmation.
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
    movement_before = AccountMovement.objects.values().get(account=account)
    parent = root(owner)
    if is_child:
        target = child(owner, parent)
        sibling = child(owner, parent, "Кафе")
        # Archived children may be deleted while their parent is also archived.
        if archived:
            archive(owner, parent)
    else:
        target = parent
        sibling = root(owner, "Досуг")
        if archived:
            archive(owner, target)

    version, rows = snapshot(owner)
    preview = preview_category_delete(owner, target.pk, revision=version)
    assert len(preview.entries) == 1
    entry = preview.entries[0]
    assert (entry.id, entry.name, entry.proposed_name) == (target.pk, target.name, target.name)
    assert snapshot(owner) == (version, rows)

    pk = target.pk
    assert delete_category(owner, pk, revision=version, confirmation=preview.token) == pk
    assert snapshot(owner) == (version + 1, [row for row in rows if row["id"] != pk])
    assert ExpenseCategory.objects.filter(pk=sibling.pk).exists()
    assert Account.objects.values().get(pk=account.pk) == account_before
    assert AccountMovement.objects.values().get(account=account) == movement_before
    with pytest.raises(Http404):
        delete_category(owner, pk, revision=revision(owner), confirmation=preview.token)


@pytest.mark.parametrize("archived_child", [False, True])
def test_parent_with_children_cannot_be_deleted_even_after_preview(owner, archived_child):
    parent = root(owner)
    version = revision(owner)
    preview = preview_category_delete(owner, parent.pk, revision=version)

    # A direct insert simulates a dependency added without a revision change.
    ExpenseCategory.objects.create(
        budget=parent.budget,
        parent=parent,
        name="Продукты",
        icon_id="finance-card",
        archived_at=timezone.now() if archived_child else None,
        archive_batch=uuid4() if archived_child else None,
    )
    assert revision(owner) == version
    before = snapshot(owner)

    with pytest.raises(ValidationError):
        preview_category_delete(owner, parent.pk, revision=version)
    with pytest.raises(ValidationError):
        delete_category(owner, parent.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before


def test_delete_rejects_missing_tampered_and_other_action_tokens(owner):
    target = root(owner)
    other = root(owner, "Досуг")
    version = revision(owner)
    archive_preview = preview_category_archive(owner, target.pk, revision=version)
    other_preview = preview_category_delete(owner, other.pk, revision=version)
    before = snapshot(owner)
    for token in (None, "tampered", archive_preview.token, other_preview.token):
        with pytest.raises(ValidationError):
            delete_category(owner, target.pk, revision=version, confirmation=token)
    assert snapshot(owner) == before

    archive(owner, target)
    version = revision(owner)
    restore_preview = preview_category_restore(owner, target.pk, revision=version)
    before = snapshot(owner)
    with pytest.raises(ValidationError):
        delete_category(owner, target.pk, revision=version, confirmation=restore_preview.token)
    assert snapshot(owner) == before


def test_delete_rejects_stale_preview_and_foreign_or_anonymous_requests(owner):
    target = root(owner)
    stranger = create_user("category_deletion_foreign_example")
    foreign = root(stranger, target.name)
    version = revision(owner)
    preview = preview_category_delete(owner, target.pk, revision=version)
    foreign_before = snapshot(stranger)
    before = snapshot(owner)

    for user, pk in ((owner, foreign.pk), (stranger, target.pk)):
        with pytest.raises(Http404):
            preview_category_delete(user, pk, revision=revision(user))
        with pytest.raises(Http404):
            delete_category(user, pk, revision=revision(user), confirmation=preview.token)
    with pytest.raises(PermissionDenied):
        preview_category_delete(AnonymousUser(), target.pk, revision=version)
    with pytest.raises(PermissionDenied):
        delete_category(AnonymousUser(), target.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before
    assert snapshot(stranger) == foreign_before

    edit_category(owner, target.pk, revision=version, name="Покупки")
    before = snapshot(owner)
    with pytest.raises(ValidationError):
        delete_category(owner, target.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before


def test_delete_rolls_back_if_revision_write_fails(owner, monkeypatch):
    target = root(owner)
    version = revision(owner)
    preview = preview_category_delete(owner, target.pk, revision=version)
    before = snapshot(owner)

    def fail_save(self, *args, **kwargs):
        raise RuntimeError("revision write failed")

    with monkeypatch.context() as patch:
        patch.setattr(Budget, "save", fail_save)
        with pytest.raises(RuntimeError, match="revision write failed"):
            delete_category(owner, target.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before
    assert (
        delete_category(owner, target.pk, revision=version, confirmation=preview.token) == target.pk
    )
    assert revision(owner) == version + 1
