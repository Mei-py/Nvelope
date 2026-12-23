from datetime import date

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.models import IncomeSource, SpendingType
from categories.services import create_category
from categories.sources import (
    archive_income_source,
    create_income_source,
    edit_income_source,
    preview_source_archive,
    preview_source_restore,
    restore_income_source,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner():
    return create_user("income_source_example")


def revision(user):
    return Budget.objects.get(owner=user).revision


def source(user, name="Зарплата", **changes):
    version = changes.pop("revision") if "revision" in changes else revision(user)
    return create_income_source(
        user,
        **(
            {
                "revision": version,
                "name": name,
                "icon_id": "finance-wallet",
                "color_id": "01",
            }
            | changes
        ),
    )


def snapshot(user):
    return (
        revision(user),
        list(IncomeSource.objects.filter(budget__owner=user).order_by("pk").values()),
    )


def archive(user, row):
    version = revision(user)
    preview = preview_source_archive(user, row.pk, revision=version)
    assert (
        archive_income_source(user, row.pk, revision=version, confirmation=preview.token) == row.pk
    )
    row.refresh_from_db()


def test_source_creation_rename_style_and_personal_namespace(owner):
    # US-02a / D253-D254: preserve explicit style on rename and keep sources independent.
    row = source(owner, "  МоЯ   Ёлка ")
    another = source(owner, "моя елка")
    other_owner = create_user("another_income_source_example")
    foreign = source(other_owner, "моя ёЛКА")
    category = create_category(
        owner,
        revision=revision(owner),
        name="моя ёлка",
        icon_id="home-house",
        color_id="18",
        spending_type=SpendingType.REQUIRED,
    )
    assert row.name == "МоЯ Ёлка"
    assert revision(owner) == 3
    assert snapshot(other_owner)[0] == 1

    before = snapshot(owner)
    with pytest.raises(ValidationError):
        source(owner, "  моя   ёлка ")
    with pytest.raises(ValidationError):
        edit_income_source(owner, row.pk, revision=revision(owner), name=another.name.upper())
    assert snapshot(owner) == before

    edit_income_source(owner, row.pk, revision=revision(owner), icon_id="home-house", color_id="18")
    edit_income_source(owner, row.pk, revision=revision(owner), name="  Оклад   основной ")
    row.refresh_from_db()
    assert (row.name, row.icon_id, row.color_id) == ("Оклад основной", "home-house", "18")
    assert revision(owner) == 5
    category.refresh_from_db()
    another.refresh_from_db()
    foreign.refresh_from_db()
    assert category.name == "моя ёлка"
    assert another.name == "моя елка"
    assert foreign.name == "моя ёЛКА"
    before = snapshot(owner)
    edit_income_source(owner, row.pk, revision=revision(owner), name="  Оклад  основной ")
    assert snapshot(owner) == before


@pytest.mark.parametrize(
    "changes",
    [
        {"name": ""},
        {"name": "  бЕз   ИСТОЧНИКА "},
        {"name": "Имя\nв две строки"},
        {"name": "Я" * 101},
        {"icon_id": "unknown-example"},
        {"color_id": "99"},
    ],
)
def test_create_and_edit_reject_invalid_source_values(owner, changes):
    row = source(owner)
    before = snapshot(owner)
    with pytest.raises(ValidationError):
        source(owner, **({"name": "Второй источник"} | changes))
    with pytest.raises(ValidationError):
        edit_income_source(owner, row.pk, revision=revision(owner), **changes)
    assert snapshot(owner) == before


def test_archive_and_restore_with_conflicting_name_and_no_financial_changes(owner):
    # Settings / D254: previews never write, archived names can be reused.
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
    row = source(owner, "  Премия ", icon_id="home-house", color_id="18")
    version, rows = snapshot(owner)
    preview = preview_source_archive(owner, row.pk, revision=version)
    assert (preview.source_id, preview.name, preview.proposed_name) == (row.pk, "Премия", "Премия")
    assert snapshot(owner) == (version, rows)
    assert (
        archive_income_source(owner, row.pk, revision=version, confirmation=preview.token) == row.pk
    )
    row.refresh_from_db()
    assert row.archived_at is not None
    assert revision(owner) == version + 1
    active = source(owner, "  пРЕМИЯ ")
    before = snapshot(owner)
    version = revision(owner)
    for replacement in (None, "  ПРЕМИЯ ", "  Без  источника ", "", "Я" * 101):
        with pytest.raises(ValidationError):
            preview_source_restore(owner, row.pk, revision=version, replacement_name=replacement)
        assert snapshot(owner) == before

    preview = preview_source_restore(
        owner, row.pk, revision=version, replacement_name="  Старая   премия "
    )
    assert (preview.source_id, preview.name, preview.proposed_name) == (
        row.pk,
        "Премия",
        "Старая премия",
    )
    assert snapshot(owner) == before
    with pytest.raises(ValidationError):
        restore_income_source(
            owner,
            row.pk,
            revision=version,
            replacement_name="Другая премия",
            confirmation=preview.token,
        )
    assert snapshot(owner) == before
    assert (
        restore_income_source(
            owner,
            row.pk,
            revision=version,
            replacement_name="Старая премия",
            confirmation=preview.token,
        )
        == row.pk
    )
    row.refresh_from_db()
    active.refresh_from_db()
    assert row.archived_at is None
    assert (row.name, row.icon_id, row.color_id) == ("Старая премия", "home-house", "18")
    assert active.name == "пРЕМИЯ" and active.archived_at is None
    assert revision(owner) == version + 1
    assert Account.objects.values().get(pk=account.pk) == account_before
    assert AccountMovement.objects.values().get(account=account) == movement_before


def test_source_edit_archive_and_restore_reject_stale_tampered_and_foreign_requests(owner):
    row = source(owner)
    second = source(owner, "Оклад")
    stranger = create_user("foreign_income_source_example")
    foreign = source(stranger)
    version = revision(owner)
    preview = preview_source_archive(owner, row.pk, revision=version)
    foreign_before = snapshot(stranger)
    before = snapshot(owner)

    with pytest.raises(ValidationError):
        source(owner, "Старый черновик", revision=version - 1)
    with pytest.raises(ValidationError):
        edit_income_source(owner, row.pk, revision=version - 1, name="Старый черновик")
    with pytest.raises(ValidationError):
        edit_income_source(owner, row.pk, revision=version, budget_id=stranger.budget.pk)
    with pytest.raises(PermissionDenied):
        source(AnonymousUser(), revision=0)
    with pytest.raises(PermissionDenied):
        preview_source_archive(AnonymousUser(), row.pk, revision=version)
    with pytest.raises(PermissionDenied):
        archive_income_source(AnonymousUser(), row.pk, revision=version, confirmation=preview.token)
    with pytest.raises(Http404):
        edit_income_source(owner, foreign.pk, revision=version, name="Чужое имя")
    with pytest.raises(Http404):
        preview_source_archive(owner, foreign.pk, revision=version)
    with pytest.raises(Http404):
        archive_income_source(owner, foreign.pk, revision=version, confirmation=preview.token)
    for token in (None, "tampered"):
        with pytest.raises(ValidationError):
            archive_income_source(owner, row.pk, revision=version, confirmation=token)
    with pytest.raises(ValidationError):
        archive_income_source(owner, second.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before
    assert snapshot(stranger) == foreign_before

    edit_income_source(owner, row.pk, revision=version, name="Оклад новый")
    before = snapshot(owner)
    with pytest.raises(ValidationError):
        archive_income_source(owner, row.pk, revision=version, confirmation=preview.token)
    assert snapshot(owner) == before
    archive(owner, row)
    version = revision(owner)
    restore_preview = preview_source_restore(owner, row.pk, revision=version)
    before = snapshot(owner)
    with pytest.raises(Http404):
        edit_income_source(owner, row.pk, revision=version, name="Архивное имя")
    with pytest.raises(Http404):
        preview_source_restore(stranger, row.pk, revision=revision(stranger))
    with pytest.raises(Http404):
        restore_income_source(
            stranger, row.pk, revision=revision(stranger), confirmation=restore_preview.token
        )
    for token in (None, "tampered", preview.token):
        with pytest.raises(ValidationError):
            restore_income_source(owner, row.pk, revision=version, confirmation=token)
    assert snapshot(owner) == before
    assert snapshot(stranger) == foreign_before
    source(owner, "Новое поступление")
    before = snapshot(owner)
    with pytest.raises(ValidationError):
        restore_income_source(owner, row.pk, revision=version, confirmation=restore_preview.token)
    assert snapshot(owner) == before


@pytest.mark.parametrize("operation", ["create", "edit", "archive", "restore"])
def test_source_write_rolls_back_if_revision_write_fails(owner, monkeypatch, operation):
    row = source(owner)
    if operation == "restore":
        archive(owner, row)
    version = revision(owner)
    before = snapshot(owner)
    if operation == "archive":
        preview = preview_source_archive(owner, row.pk, revision=version)
    elif operation == "restore":
        preview = preview_source_restore(owner, row.pk, revision=version, replacement_name="Оклад")

    def write():
        if operation == "create":
            return source(owner, "Оклад", revision=version)
        if operation == "edit":
            return edit_income_source(owner, row.pk, revision=version, name="Оклад")
        if operation == "archive":
            return archive_income_source(
                owner, row.pk, revision=version, confirmation=preview.token
            )
        return restore_income_source(
            owner, row.pk, revision=version, replacement_name="Оклад", confirmation=preview.token
        )

    def fail_revision(*args, **kwargs):
        raise RuntimeError("revision write failed")

    with monkeypatch.context() as patch:
        patch.setattr(Budget, "save", fail_revision)
        with pytest.raises(RuntimeError, match="revision write failed"):
            write()
    assert snapshot(owner) == before
    write()
    assert revision(owner) == version + 1
