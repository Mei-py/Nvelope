import pytest
from django.db import IntegrityError, transaction
from django.test import Client
from django.urls import reverse

from access.models import UserPreferences


@pytest.fixture
def owner(db, django_user_model):
    return django_user_model.objects.create_user(username="vera_example")


def test_preferences_require_authenticated_post_with_csrf(client, owner):
    url = reverse("set_theme")
    assert client.post(url, {"theme": "dark"}).url.startswith("/login/")
    client.force_login(owner)
    assert client.get(url).status_code == 405
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(owner)
    assert strict.post(url, {"theme": "dark"}).status_code == 403
    assert b'data-theme="light"' in client.get("/").content
    assert not UserPreferences.objects.exists()


def test_theme_is_scoped_to_owner_and_retry_safe(client, owner, django_user_model):
    other = django_user_model.objects.create_user(username="anna_example")
    second = Client()
    second.force_login(other)
    client.force_login(owner)
    url = reverse("set_theme")
    for _ in range(2):
        assert client.post(url, {"theme": "dark", "user_id": other.pk}).status_code == 204
    assert UserPreferences.objects.get().user == owner
    for invalid in ({}, {"theme": ""}, {"theme": "blue"}):
        assert client.post(url, invalid).status_code == 400
    assert b'data-theme="dark"' in client.get("/planning/").content
    assert b'data-theme="light"' in second.get("/settings/").content
    assert client.post(url, {"theme": "light"}).status_code == 204
    assert UserPreferences.objects.get(user=owner).theme == "light"


def test_database_rejects_unknown_theme_and_duplicate_profile(owner):
    with pytest.raises(IntegrityError), transaction.atomic():
        UserPreferences.objects.create(user=owner, theme="blue")
    UserPreferences.objects.create(user=owner)
    with pytest.raises(IntegrityError), transaction.atomic():
        UserPreferences.objects.create(user=owner)
