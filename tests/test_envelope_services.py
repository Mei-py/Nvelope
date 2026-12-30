from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from threading import Barrier

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connections, transaction
from django.http import Http404
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from envelopes.models import Envelope, EnvelopeVersion
from envelopes.services import (
    EnvelopeDraft,
    create_envelope,
    edit_envelope,
    get_envelope,
    preview_type_change,
    set_favorite,
)

pytestmark = pytest.mark.django_db

HEALTH = EnvelopeDraft(
    name="Здоровье", envelope_type="everyday", icon_id="health-cross", color_id="51"
)
GOAL = replace(
    HEALTH, envelope_type="savings", target_amount="20 000,00", deadline=date(2027, 5, 1)
)


@pytest.fixture
def owner():
    return create_user("envelope_services_example")


def state():
    return tuple(
        list(model.objects.order_by("pk").values()) for model in (Budget, Envelope, EnvelopeVersion)
    )


def test_one_snapshot_per_significant_edit_even_on_the_same_local_day(owner, monkeypatch):
    stamp = datetime(2026, 12, 31, 21, 0, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: stamp)
    item = create_envelope(owner, revision=0, draft=replace(HEALTH, name="  Здоровье  "))
    assert item.budget.revision == 1
    assert item.name == "Здоровье"
    before = state()
    preview = preview_type_change(owner, item.pk, revision=1, draft=GOAL)
    assert (preview.previous_type, preview.proposed_type) == ("everyday", "savings")
    assert preview.target_amount == Decimal("20000") and preview.deadline == GOAL.deadline
    assert state() == before
    edit_envelope(
        owner,
        item.pk,
        revision=1,
        draft=replace(GOAL, target_amount=20000),
        confirmation=preview.token,
    )
    renamed = replace(GOAL, name="Здоровье семьи")
    edit_envelope(owner, item.pk, revision=2, draft=renamed)
    increased = replace(renamed, target_amount="20 000,01")
    edit_envelope(owner, item.pk, revision=3, draft=increased)
    edit_envelope(owner, item.pk, revision=4, draft=replace(increased, deadline=None))
    back = preview_type_change(owner, item.pk, revision=5, draft=HEALTH)
    edit_envelope(owner, item.pk, revision=5, draft=HEALTH, confirmation=back.token)

    saved = get_envelope(owner, item.pk)
    assert saved.pk == item.pk and saved.budget.revision == 6
    assert saved.target_amount is None and saved.deadline is None
    versions = list(saved.versions.order_by("budget_revision"))
    assert [v.budget_revision for v in versions] == list(range(1, 7))
    assert {v.created_at for v in versions} == {stamp}
    assert {v.effective_date for v in versions} == {date(2027, 1, 1)}
    assert [(v.name, v.envelope_type, v.target_amount, v.deadline) for v in versions] == [
        ("Здоровье", "everyday", None, None),
        ("Здоровье", "savings", Decimal("20000"), GOAL.deadline),
        ("Здоровье семьи", "savings", Decimal("20000"), GOAL.deadline),
        ("Здоровье семьи", "savings", Decimal("20000.01"), GOAL.deadline),
        ("Здоровье семьи", "savings", Decimal("20000.01"), None),
        ("Здоровье", "everyday", None, None),
    ]
    assert not Account.objects.exists() and not AccountMovement.objects.exists()


def test_account_opening_invalidates_preview_and_type_change_preserves_cash(owner):
    item = create_envelope(owner, revision=0, draft=HEALTH)
    original = preview_type_change(owner, item.pk, revision=1, draft=GOAL)
    account = create_account(
        owner,
        revision=1,
        name="Кошелёк",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount="4 000,01",
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
    )
    before = AccountMovement.objects.values().get(account=account)
    for revision, error in [(1, "revision"), (2, "confirmation")]:
        with pytest.raises(ValidationError, match=error):
            edit_envelope(
                owner, item.pk, revision=revision, draft=GOAL, confirmation=original.token
            )
    fresh = preview_type_change(owner, item.pk, revision=2, draft=GOAL)
    edit_envelope(owner, item.pk, revision=2, draft=GOAL, confirmation=fresh.token)
    account.refresh_from_db()
    assert account.current_balance == Decimal("4000.01")
    assert AccountMovement.objects.values().get(account=account) == before
    assert account.budget.revision == 3
    assert set(item.versions.values_list("budget_revision", flat=True)) == {1, 3}


def test_style_description_and_star_do_not_create_versions_or_repeat_updates(owner):
    item = create_envelope(owner, revision=0, draft=HEALTH)
    styled = replace(HEALTH, icon_id="home-house", color_id="01", description="Для семьи")
    edit_envelope(owner, item.pk, revision=1, draft=styled)
    starred = replace(styled, is_favorite=True)
    edit_envelope(owner, item.pk, revision=2, draft=starred)
    saved = get_envelope(owner, item.pk)
    assert (saved.icon_id, saved.color_id, saved.description) == ("home-house", "01", "Для семьи")
    assert saved.favorite_slot == 1 and saved.budget.revision == 3
    before = state()
    set_favorite(owner, item.pk, revision=3, is_favorite=True)
    edit_envelope(owner, item.pk, revision=3, draft=replace(starred, name=" Здоровье  "))
    assert state() == before
    edit_envelope(owner, item.pk, revision=3, draft=replace(starred, name="Семья"))
    assert list(
        item.versions.order_by("budget_revision").values_list("budget_revision", flat=True)
    ) == [1, 4]


def test_seventh_favorite_leaves_all_rows_unchanged_and_reuses_first_gap(owner):
    items = [
        create_envelope(
            owner,
            revision=i,
            draft=replace(HEALTH, name=f"Цель {i}", is_favorite=i < 6),
        )
        for i in range(7)
    ]
    assert [item.favorite_slot for item in items] == [1, 2, 3, 4, 5, 6, None]
    before = state()
    with pytest.raises(ValidationError, match="В избранном уже 6"):
        set_favorite(owner, items[6].pk, revision=7, is_favorite=True)
    with pytest.raises(ValidationError, match="В избранном уже 6"):
        create_envelope(owner, revision=7, draft=replace(HEALTH, is_favorite=True))
    assert state() == before
    set_favorite(owner, items[2].pk, revision=7, is_favorite=False)
    new = set_favorite(owner, items[6].pk, revision=8, is_favorite=True)
    assert new.favorite_slot == 3 and new.budget.revision == 9
    assert not get_envelope(owner, items[2].pk).is_favorite
    assert EnvelopeVersion.objects.count() == 7


def test_name_conflicts_check_the_owner_across_types_before_preview_and_save(owner):
    create_envelope(owner, revision=0, draft=HEALTH)
    another = create_envelope(owner, revision=1, draft=replace(HEALTH, name="Другое"))
    duplicate = replace(GOAL, name=" ЗДОРОВЬЕ ")
    before = state()
    with pytest.raises(ValidationError, match="названием"):
        create_envelope(owner, revision=2, draft=duplicate)
    with pytest.raises(ValidationError, match="названием"):
        preview_type_change(owner, another.pk, revision=2, draft=duplicate)
    with pytest.raises(ValidationError, match="названием"):
        edit_envelope(owner, another.pk, revision=2, draft=HEALTH)
    assert state() == before


def test_confirmation_is_bound_to_preview_fields_owner_target_day_and_revision(owner, monkeypatch):
    stamp = datetime(2026, 5, 1, 20, 59, tzinfo=UTC)
    monkeypatch.setattr(timezone, "now", lambda: stamp)
    item = create_envelope(owner, revision=0, draft=HEALTH)
    second = create_envelope(owner, revision=1, draft=replace(HEALTH, name="Другое"))
    other = create_user("second_envelope_example")
    foreign = create_envelope(other, revision=0, draft=HEALTH)
    create_envelope(other, revision=1, draft=replace(HEALTH, name="Другое"))
    draft = replace(GOAL, name="Общая цель")
    token = preview_type_change(owner, item.pk, revision=2, draft=draft).token
    before = state()
    for changed in (
        replace(draft, target_amount=1),
        replace(draft, deadline=None),
        replace(draft, description="Изменено"),
        replace(draft, is_favorite=True),
        replace(draft, color_id="02"),
        replace(draft, icon_id="home-house"),
        replace(draft, name="Другая цель"),
        HEALTH,
    ):
        with pytest.raises(ValidationError, match="confirmation"):
            edit_envelope(owner, item.pk, revision=2, draft=changed, confirmation=token)
    for invalid in [None, "bad", "чужая подпись"]:
        with pytest.raises(ValidationError, match="confirmation"):
            edit_envelope(owner, item.pk, revision=2, draft=draft, confirmation=invalid)
    for user, row in [(owner, second), (other, foreign)]:
        with pytest.raises(ValidationError, match="confirmation"):
            edit_envelope(user, row.pk, revision=2, draft=draft, confirmation=token)
    stamp += timedelta(minutes=1)
    with pytest.raises(ValidationError, match="confirmation"):
        edit_envelope(owner, item.pk, revision=2, draft=draft, confirmation=token)
    assert state() == before

    fresh = preview_type_change(owner, item.pk, revision=2, draft=draft)
    edit_envelope(owner, item.pk, revision=2, draft=draft, confirmation=fresh.token)
    after = state()
    with pytest.raises(ValidationError, match="revision"):
        edit_envelope(owner, item.pk, revision=2, draft=draft, confirmation=fresh.token)
    assert state() == after


def test_owner_scope_and_archived_rows_are_checked_before_stale_revisions(owner):
    other = create_user("envelope_scope_example")
    foreign = create_envelope(other, revision=0, draft=HEALTH)
    row = create_envelope(owner, revision=0, draft=HEALTH)
    Envelope._base_manager.filter(pk=row.pk).update(archived_at=timezone.now())
    before = state()
    for pk in [foreign.pk, row.pk, True, None, -1]:
        with pytest.raises(Http404):
            get_envelope(owner, pk)
        with pytest.raises(Http404):
            preview_type_change(owner, pk, revision=0, draft=GOAL)
        with pytest.raises(Http404):
            edit_envelope(owner, pk, revision=0, draft=HEALTH)
        with pytest.raises(Http404):
            set_favorite(owner, pk, revision=0, is_favorite=True)
    assert state() == before
    User.objects.filter(pk=owner.pk).update(is_active=False)
    for denied in [owner, AnonymousUser()]:
        with pytest.raises(PermissionDenied):
            get_envelope(denied, row.pk)
        with pytest.raises(PermissionDenied):
            create_envelope(denied, revision=1, draft=HEALTH)


def test_ordinary_model_writes_cannot_detach_an_envelope_from_its_history(owner):
    item = create_envelope(owner, revision=0, draft=GOAL)
    before = state()
    item.target_amount = 10
    with pytest.raises(ValidationError):
        item.save(update_fields=["target_amount"])
    with pytest.raises(ValidationError):
        item.save()
    with pytest.raises(ValidationError):
        Envelope.objects.filter(pk=item.pk).update(target_amount=10)
    with pytest.raises(ValidationError):
        item.versions.get().delete()
    with pytest.raises(ValidationError):
        item.versions.all().delete()
    with pytest.raises(ValidationError):
        item.versions.update(target_amount=10)
    assert state() == before


def test_failed_snapshot_rolls_back_settings_star_and_revision(owner, monkeypatch):
    item = create_envelope(owner, revision=0, draft=HEALTH)
    before = state()

    def fail(*args, **kwargs):
        raise RuntimeError("snapshot failure")

    monkeypatch.setattr(EnvelopeVersion, "save", fail)
    with pytest.raises(RuntimeError, match="snapshot failure"):
        edit_envelope(
            owner, item.pk, revision=1, draft=replace(HEALTH, name="Дом", is_favorite=True)
        )
    with pytest.raises(RuntimeError, match="snapshot failure"):
        create_envelope(owner, revision=1, draft=replace(HEALTH, name="Семья"))
    assert state() == before


@pytest.mark.django_db(transaction=True)
def test_writes_require_an_outermost_transaction_and_a_valid_revision(owner):
    with transaction.atomic(), pytest.raises(RuntimeError, match="durable"):
        create_envelope(owner, revision=0, draft=HEALTH)
    before = state()
    for revision in [True, False, "0", -1, 1]:
        with pytest.raises(ValidationError, match="revision"):
            create_envelope(owner, revision=revision, draft=HEALTH)
    assert state() == before


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("last_slot", [False, True])
def test_two_tabs_compete_for_one_name_or_the_last_slot(owner, last_slot):
    count = 7 if last_slot else 0
    items = [
        create_envelope(
            owner, revision=i, draft=replace(HEALTH, name=f"Цель {i}", is_favorite=i < 5)
        )
        for i in range(count)
    ]
    barrier = Barrier(2)

    def save(index):
        try:
            barrier.wait(timeout=10)
            if last_slot:
                set_favorite(owner, items[index + 5].pk, revision=count, is_favorite=True)
            else:
                create_envelope(owner, revision=count, draft=HEALTH)
            return "saved"
        except ValidationError as error:
            assert set(error.message_dict) == {"revision"}
            return "stale"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(save, (0, 1), timeout=30)) == ["saved", "stale"]
    assert Budget.objects.get(owner=owner).revision == count + 1
    assert Envelope.objects.count() == EnvelopeVersion.objects.count() == max(count, 1)
    if last_slot:
        assert Envelope.objects.filter(favorite_slot__isnull=False).count() == 6
