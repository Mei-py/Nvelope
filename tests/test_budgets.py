from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from threading import Barrier
from unittest.mock import patch

import pytest
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command, get_commands
from django.db import IntegrityError, connections, transaction
from django.db.models import ProtectedError
from django.urls import reverse
from django.utils.timezone import is_aware

from access.services import create_user
from budgets.models import Budget
from budgets.selectors import get_budget


@pytest.fixture
def owner(db):
    return create_user("vera_example")


@pytest.fixture(params=["application", "admin", "createsuperuser"])
def provision(request, client, monkeypatch, transactional_db):
    username = "mira_example"
    password = "Lantern-Ocean-593!"
    if request.param == "application":
        return lambda: create_user(username, password=password)
    if request.param == "admin":
        staff = create_user("staff_example", is_superuser=True, is_staff=True)
        client.force_login(staff)

        def admin_post():
            response = client.post(
                reverse("admin:auth_user_add"),
                {
                    "username": username,
                    "password1": password,
                    "password2": password,
                    "usable_password": "true",
                },
            )
            assert response.status_code == 302

        return admin_post
    assert get_commands()["createsuperuser"] == "budgets"
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", password)
    return lambda: call_command(
        "createsuperuser", interactive=False, username=username, email="mira@example.org"
    )


def test_provision_creates_one_budget(provision, django_user_model):
    provision()
    user = django_user_model.objects.get(username="mira_example")
    budget = Budget.objects.get(owner=user)
    assert budget.timezone == "Europe/Moscow"
    assert budget.revision == 0
    assert is_aware(budget.created_at)
    user.save()
    assert Budget.objects.get(owner=user) == budget
    assert not admin.site.is_registered(Budget)


def test_provision_failure_rolls_back_user(provision, django_user_model):
    assert transaction.get_autocommit()
    original = set(Budget.objects.values_list("pk", flat=True))
    with patch.object(Budget, "save", side_effect=RuntimeError("provision failed")):
        with pytest.raises(RuntimeError, match="provision failed"):
            provision()
    assert not django_user_model.objects.filter(username="mira_example").exists()
    assert set(Budget.objects.values_list("pk", flat=True)) == original


def test_owner_is_required_unique_and_protected(owner):
    for owner_id in (None, owner.pk):
        with pytest.raises(IntegrityError), transaction.atomic():
            Budget.objects.create(owner_id=owner_id)
    with pytest.raises(ProtectedError):
        owner.delete()
    assert Budget.objects.get().owner == owner
    with pytest.raises(IntegrityError), transaction.atomic():
        Budget.objects.filter(owner=owner).update(revision=-1)


@pytest.mark.django_db(transaction=True)
def test_dangling_owner_rejected_at_commit():
    with pytest.raises(IntegrityError), transaction.atomic():
        Budget.objects.create(owner_id=-1)


def test_budget_reads_and_theme_changes_are_owner_scoped(owner, client):
    other = create_user("igor_example")
    own = get_budget(owner)
    assert own.owner_id == owner.pk
    assert get_budget(other).owner_id == other.pk
    with pytest.raises(PermissionDenied):
        get_budget(AnonymousUser())
    other.is_active = False
    with pytest.raises(PermissionDenied):
        get_budget(other)
    before = Budget.objects.values().get(pk=own.pk)
    client.force_login(owner)
    assert client.post(reverse("set_theme"), {"theme": "dark"}).status_code == 204
    assert Budget.objects.values().get(pk=own.pk) == before


def test_missing_budget_fails_closed_without_reprovisioning(owner, client):
    Budget.objects.filter(owner=owner).delete()
    owner.refresh_from_db()
    with pytest.raises(PermissionDenied):
        get_budget(owner)
    client.force_login(owner)
    assert client.get("/").status_code == 200
    assert client.post(reverse("set_theme"), {"theme": "dark"}).status_code == 204
    assert not Budget.objects.exists()


@pytest.mark.parametrize("zone", ["Unknown/Nowhere", "../UTC", "/UTC", ""])
def test_invalid_budget_zone(owner, zone):
    budget = get_budget(owner)
    budget.timezone = zone
    with pytest.raises(ValidationError) as error:
        budget.full_clean()
    assert "timezone" in error.value.message_dict
    with pytest.raises(ValidationError):
        budget.save()
    budget.refresh_from_db()
    assert budget.timezone == "Europe/Moscow"


def test_financial_month_starts_at_budget_midnight(owner):
    budget = get_budget(owner)
    before = datetime(2026, 1, 31, 20, 59, 59, tzinfo=UTC)
    midnight = datetime(2026, 1, 31, 21, tzinfo=UTC)
    assert budget.local_date(before) == date(2026, 1, 31)
    assert budget.local_date(midnight) == date(2026, 2, 1)
    budget.timezone = "UTC"
    assert budget.local_date(midnight) == date(2026, 1, 31)


def test_new_year_depends_on_budget_zone(owner):
    budget = get_budget(owner)
    instant = datetime(2026, 12, 31, 21, tzinfo=UTC)
    assert budget.local_date(instant) == date(2027, 1, 1)
    budget.timezone = "UTC"
    assert budget.local_date(instant) == date(2026, 12, 31)


def test_berlin_midnight_after_spring_clock_change(owner):
    budget = get_budget(owner)
    budget.timezone = "Europe/Berlin"
    before = datetime(2026, 3, 29, 21, 59, 59, tzinfo=UTC)
    midnight = datetime(2026, 3, 29, 22, tzinfo=UTC)
    assert budget.local_date(before) == date(2026, 3, 29)
    assert budget.local_date(midnight) == date(2026, 3, 30)


@pytest.mark.django_db(transaction=True)
def test_concurrent_budget_creation_allows_only_one_commit():
    owner_id = create_user("race_example").pk
    Budget.objects.filter(owner_id=owner_id).delete()
    barrier = Barrier(2)

    def try_create():
        try:
            with transaction.atomic():
                barrier.wait(timeout=10)
                Budget.objects.create(owner_id=owner_id)
            return True
        except IntegrityError:
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(try_create) for _ in range(2)]
        assert sorted(future.result(timeout=15) for future in futures) == [False, True]
    assert Budget.objects.filter(owner_id=owner_id).count() == 1
