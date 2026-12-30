from datetime import date, datetime
from decimal import Decimal

import pytest
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Value
from django.db.models.functions import Cast
from django.utils.timezone import is_aware, now

from access.services import create_user
from envelopes.models import Envelope, EnvelopeType, EnvelopeVersion

DAY = date(2024, 4, 10)
MINIMUM = Decimal("0.01")
MAXIMUM = Decimal("9999999999.99")


@pytest.fixture
def budget(db):
    return create_user("envelope_model_example").budget


def envelope(budget, **changes):
    defaults = {
        "name": "Здоровье",
        "envelope_type": EnvelopeType.EVERYDAY,
        "icon_id": "health-cross",
        "color_id": "01",
    }
    return Envelope(budget=budget, **(defaults | changes))


def snapshot(item, **changes):
    at = now()
    defaults = {
        "budget_revision": 1,
        "name": item.name,
        "envelope_type": item.envelope_type,
        "target_amount": item.target_amount,
        "deadline": item.deadline,
        "effective_date": item.budget.local_date(at),
        "created_at": at,
    }
    return EnvelopeVersion(envelope=item, **(defaults | changes))


def test_empty_budget_and_shared_appearance(budget):
    assert not budget.envelopes.exists()
    assert not admin.site.is_registered(Envelope)
    assert not admin.site.is_registered(EnvelopeVersion)
    assert set(EnvelopeType.values) == {
        "required",
        "everyday",
        "discretionary",
        "savings",
        "reserve",
    }
    item = envelope(budget)
    item.save()
    item.refresh_from_db()
    assert item.description == ""
    assert item.archived_at is None and item.favorite_slot is None
    assert is_aware(item.created_at) and is_aware(item.updated_at)
    other = envelope(budget, name="Я" * 100, description="Б" * 1000)
    other.save()
    other.refresh_from_db()
    assert other.icon_id == item.icon_id == "health-cross"
    assert other.color_id == item.color_id == "01"
    assert other.name == "Я" * 100
    assert other.description == "Б" * 1000


@pytest.mark.parametrize(
    ("kind", "target", "deadline"),
    [
        ("required", None, None),
        ("everyday", None, None),
        ("discretionary", None, None),
        ("savings", MINIMUM, None),
        ("savings", MAXIMUM, DAY),
        ("reserve", None, None),
        ("reserve", MINIMUM, None),
        ("reserve", MAXIMUM, None),
    ],
)
def test_current_and_historical_goal_fields_round_trip(budget, kind, target, deadline):
    item = envelope(budget, envelope_type=kind, target_amount=target, deadline=deadline)
    item.save()
    version = snapshot(item)
    version.save()
    for row in (item, version):
        row.refresh_from_db()
        assert (row.envelope_type, row.target_amount, row.deadline) == (kind, target, deadline)


@pytest.mark.parametrize(
    ("kind", "target", "deadline"),
    [
        ("unknown", None, None),
        ("required", MINIMUM, None),
        ("everyday", MINIMUM, None),
        ("discretionary", MINIMUM, None),
        ("required", None, DAY),
        ("everyday", None, DAY),
        ("discretionary", None, DAY),
        ("savings", None, None),
        ("savings", None, DAY),
        ("savings", 0, None),
        ("savings", -MINIMUM, DAY),
        ("reserve", 0, None),
        ("reserve", -MINIMUM, None),
        ("reserve", None, DAY),
        ("reserve", MAXIMUM, DAY),
    ],
)
def test_goal_rules_apply_in_django_and_postgres_to_both_tables(budget, kind, target, deadline):
    item = envelope(budget)
    item.save()
    changes = {"envelope_type": kind, "target_amount": target, "deadline": deadline}
    for invalid in (envelope(budget, name="Другое", **changes), snapshot(item, **changes)):
        with pytest.raises(ValidationError):
            invalid.save()
        # Bypass save() to exercise the underlying PostgreSQL checks independently.
        with pytest.raises(IntegrityError), transaction.atomic():
            type(invalid).objects.bulk_create([invalid])


@pytest.mark.parametrize("amount", [Decimal("0.001"), MAXIMUM + MINIMUM, Decimal("NaN"), True, 0.1])
def test_reject_invalid_targets_before_postgresql_can_round_them(budget, amount):
    item = envelope(budget)
    item.save()
    for kind in (EnvelopeType.SAVINGS, EnvelopeType.RESERVE):
        changes = {"envelope_type": kind, "target_amount": amount}
        with pytest.raises(ValidationError):
            envelope(budget, name="Другое", **changes).save()
        with pytest.raises(ValidationError):
            snapshot(item, **changes).save()


def test_postgres_rejects_nonfinite_targets_even_when_they_compare_above_zero(budget):
    item = envelope(budget, envelope_type=EnvelopeType.SAVINGS, target_amount=MINIMUM)
    item.save()
    version = snapshot(item)
    version.save()
    for row in (item, version):
        nan = Cast(Value("NaN"), row._meta.get_field("target_amount"))
        with pytest.raises(IntegrityError), transaction.atomic():
            type(row)._base_manager.filter(pk=row.pk).update(target_amount=nan)


@pytest.mark.parametrize(
    "changes",
    [
        {"name": ""},
        {"name": "Две\nстроки"},
        {"name": "Я" * 101},
        {"description": "Б" * 1001},
        {"description": "Две\x00части"},
        {"icon_id": "missing-icon"},
        {"color_id": "99"},
    ],
)
def test_model_validates_text_limits_and_catalogue_membership(budget, changes):
    with pytest.raises(ValidationError):
        envelope(budget, **changes).save()
    assert not budget.envelopes.exists()


@pytest.mark.parametrize(
    "changes",
    [
        {"icon_id": ""},
        {"icon_id": "ABC"},
        {"color_id": "1"},
        {"color_id": "０１"},
        {"description": "Б" * 1001},
        {"favorite_slot": 0},
        {"favorite_slot": 7},
        {"favorite_slot": 1, "archived_at": now()},
    ],
)
def test_database_rejects_bad_styles_description_and_slots(budget, changes):
    item = envelope(budget)
    item.save()
    with pytest.raises(ValidationError):
        envelope(budget, name="Другой", **changes).save()
    with pytest.raises(IntegrityError), transaction.atomic():
        Envelope._base_manager.filter(pk=item.pk).update(**changes)


def test_database_checks_canonical_names_in_both_tables(budget):
    item = envelope(budget)
    item.save()
    version = snapshot(item)
    version.save()
    for name in ("", "Два  слова", "Два\u00a0слова"):
        for row in (item, version):
            with pytest.raises(IntegrityError), transaction.atomic():
                type(row)._base_manager.filter(pk=row.pk).update(name=name)


def test_names_span_types_and_can_be_reused_after_archiving(budget):
    item = envelope(budget, name="  МоЯ   Ёлка ")
    item.save()
    item.refresh_from_db()
    assert item.name == "МоЯ Ёлка"
    second = envelope(budget, name="Второй", envelope_type=EnvelopeType.RESERVE)
    second.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        Envelope._base_manager.filter(pk=second.pk).update(name="МОЯ ёлка")
    other = create_user("another_envelope_example").budget
    envelope(other, name="моя ёлка").save()
    Envelope._base_manager.filter(pk=item.pk).update(archived_at=now())
    Envelope._base_manager.filter(pk=second.pk).update(name="моя ёлка")
    with pytest.raises(IntegrityError), transaction.atomic():
        Envelope._base_manager.filter(pk=item.pk).update(archived_at=None)


def test_six_unique_slots_per_budget_and_multiple_unstarred_rows(budget):
    for slot in range(1, 7):
        envelope(budget, name=f"Избранное {slot}", favorite_slot=slot).save()
    envelope(budget, name="Без звезды").save()
    extra = envelope(budget)
    extra.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        Envelope._base_manager.filter(pk=extra.pk).update(favorite_slot=6)
    other = create_user("another_favorite_example").budget
    envelope(other, favorite_slot=6).save()
    assert budget.envelopes.filter(favorite_slot__isnull=False).count() == 6
    assert budget.envelopes.filter(favorite_slot__isnull=True).count() == 2


def test_history_revisions_are_positive_and_unique_per_envelope(budget):
    first = envelope(budget)
    first.save()
    second = envelope(budget, name="Другое")
    second.save()
    snapshot(first).save()
    snapshot(second).save()
    snapshot(first, budget_revision=3).save()
    assert list(
        first.versions.order_by("budget_revision").values_list("budget_revision", flat=True)
    ) == [1, 3]
    for invalid in (snapshot(first), snapshot(first, budget_revision=0)):
        with pytest.raises(IntegrityError), transaction.atomic():
            EnvelopeVersion.objects.bulk_create([invalid])


def test_history_requires_an_aware_timestamp_and_protects_saved_records(budget):
    item = envelope(budget)
    item.save()
    with pytest.raises(ValidationError):
        snapshot(item, created_at=datetime(2024, 4, 10, 12)).save()
    version = snapshot(item)
    version.save()
    version.name = "Изменено"
    with pytest.raises(ValidationError):
        version.save()
    version.refresh_from_db()
    assert version.name == item.name
    with pytest.raises(ProtectedError):
        item.delete()
    with pytest.raises(ProtectedError):
        budget.delete()


@pytest.mark.django_db(transaction=True)
def test_database_rejects_missing_budget_and_envelope_on_commit():
    item = envelope(create_user("envelope_fk_example").budget)
    item.save()
    version = snapshot(item)
    version.save()
    for row, changes in ((item, {"budget_id": -1}), (version, {"envelope_id": -1})):
        with pytest.raises(IntegrityError) as error, transaction.atomic():
            type(row)._base_manager.filter(pk=row.pk).update(**changes)
        assert error.value.__cause__.sqlstate == "23503"
