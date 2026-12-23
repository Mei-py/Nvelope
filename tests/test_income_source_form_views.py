import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.services import create_user
from budgets.models import Budget
from categories.models import ExpenseCategory, IncomeSource, SpendingType

pytestmark = pytest.mark.django_db(transaction=True)


def revision(owner):
    return Budget.objects.get(owner=owner).revision


def draft(owner, **overrides):
    return {
        "revision": str(revision(owner)),
        "name": "Зарплата",
        "icon_id": "finance-wallet",
        "color_id": "01",
    } | overrides


def source(owner, name, *, archived=False):
    return IncomeSource.objects.create(
        budget=owner.budget,
        name=name,
        icon_id="finance-wallet",
        color_id="01",
        archived_at=timezone.now() if archived else None,
    )


def snapshot(owner):
    return revision(owner), list(
        IncomeSource.objects.filter(budget__owner=owner).order_by("pk").values()
    )


@pytest.fixture
def owner(client):
    user = create_user("source_form_example")
    client.force_login(user)
    return user


def test_source_create_draft_and_edit_preserve_style(client, owner):
    # Settings D253/D254: explicit style, read-only draft, normalized name and no-op edit.
    url = reverse("source_create")
    before = snapshot(owner)
    opened = client.get(url)
    assert opened.status_code == 200 and "no-store" in opened["Cache-Control"]
    assert opened.json() == {"revision": "0", "source": None}
    assert snapshot(owner) == before

    result = client.post(url, draft(owner, name="  МоЯ    Ёлка  "))
    assert result.status_code == 201
    row = IncomeSource.objects.get(pk=result.json()["source_id"])
    assert (row.name, row.budget_id, row.icon_id, row.color_id) == (
        "МоЯ Ёлка",
        owner.budget.pk,
        "finance-wallet",
        "01",
    )
    assert revision(owner) == 1
    edit = reverse("source_edit", args=[row.pk])
    before = snapshot(owner)
    opened = client.get(edit)
    assert opened.status_code == 200 and "no-store" in opened["Cache-Control"]
    assert opened.json() == {
        "revision": "1",
        "actions": {"archive_url": reverse("source_archive", args=[row.pk])},
        "source": {
            "id": str(row.pk),
            "name": "МоЯ Ёлка",
            "icon_id": "finance-wallet",
            "color_id": "01",
        },
    }
    assert snapshot(owner) == before

    result = client.post(edit, draft(owner, name=" Оклад   основной "))
    assert result.status_code == 200 and result.json()["source_id"] == str(row.pk)
    row.refresh_from_db()
    assert (row.name, row.icon_id, row.color_id) == ("Оклад основной", "finance-wallet", "01")
    assert revision(owner) == 2
    assert (
        client.post(
            edit, draft(owner, name=row.name, icon_id="home-house", color_id="18")
        ).status_code
        == 200
    )
    row.refresh_from_db()
    assert (row.icon_id, row.color_id) == ("home-house", "18")
    assert revision(owner) == 3
    before = snapshot(owner)
    result = client.post(
        edit, draft(owner, name="  Оклад   основной ", icon_id="home-house", color_id="18")
    )
    assert result.status_code == 200
    assert snapshot(owner) == before


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"name": " "}, "name"),
        ({"name": "Я" * 101}, "name"),
        ({"name": "Две\nстроки"}, "name"),
        ({"name": "  бЕз   ИСТОЧНИКА "}, "name"),
        ({"icon_id": ""}, "icon_id"),
        ({"icon_id": "unknown-example"}, "icon_id"),
        ({"color_id": ""}, "color_id"),
        ({"color_id": "#FFAA00"}, "color_id"),
        ({"revision": "NaN"}, "revision"),
    ],
)
def test_source_form_invalid_fields_return_errors_without_writes(client, owner, changes, field):
    row = source(owner, "Оклад")
    before = snapshot(owner)
    for url in (reverse("source_create"), reverse("source_edit", args=[row.pk])):
        response = client.post(url, draft(owner, **changes))
        assert response.status_code == 422
        assert field in response.json()["errors"]
        assert snapshot(owner) == before


def test_source_name_namespace_and_active_duplicates(client, owner):
    row = source(owner, "Премия")
    another = source(owner, "Оклад")
    archived = source(owner, "Подарок", archived=True)
    foreign = create_user("foreign_source_names_example")
    source(foreign, "Подарок")
    ExpenseCategory.objects.create(
        budget=owner.budget,
        name="Подарок",
        icon_id="home-house",
        color_id="18",
        spending_type=SpendingType.REQUIRED,
    )
    before = snapshot(owner)
    foreign_before = snapshot(foreign)
    for url in (reverse("source_create"), reverse("source_edit", args=[another.pk])):
        response = client.post(url, draft(owner, name="  пРЕМИЯ "))
        assert response.status_code == 422 and "name" in response.json()["errors"]
        assert snapshot(owner) == before
    result = client.post(reverse("source_create"), draft(owner, name="Подарок"))
    assert result.status_code == 201
    archived.refresh_from_db()
    row.refresh_from_db()
    assert archived.archived_at is not None and row.name == "Премия"
    assert snapshot(foreign) == foreign_before


def test_source_ownership_and_forbidden_extra_fields(client, owner):
    row = source(owner, "Мой источник")
    archived = source(owner, "Архив", archived=True)
    stranger = create_user("foreign_source_form_example")
    foreign = source(stranger, "Чужое имя")
    before = snapshot(owner)
    foreign_before = snapshot(stranger)
    create = reverse("source_create")
    edit = reverse("source_edit", args=[row.pk])
    opened = client.get(create, {"budget_id": stranger.budget.pk})
    assert opened.json() == {"revision": str(revision(owner)), "source": None}
    for hidden in (archived, foreign):
        hidden_url = reverse("source_edit", args=[hidden.pk])
        assert client.get(hidden_url).status_code == 404
        assert client.post(hidden_url, draft(owner)).status_code == 404
    for url in (create, edit):
        for extra in (
            {"budget_id": stranger.budget.pk},
            {"schedule": "2026-07-14"},
            {"amount": "100.00"},
        ):
            result = client.post(url, draft(owner, **extra))
            assert result.status_code == 422 and result.json()["errors"]
    assert snapshot(owner) == before
    assert snapshot(stranger) == foreign_before


def test_source_stale_replay_cannot_repeat_create_or_edit(client, owner):
    create = reverse("source_create")
    original = draft(owner)
    created = client.post(create, original)
    assert created.status_code == 201
    row = IncomeSource.objects.get(pk=created.json()["source_id"])
    before = snapshot(owner)
    assert client.post(create, original).status_code == 409
    assert client.post(create, original | {"name": "Другое имя"}).status_code == 409
    assert snapshot(owner) == before

    edit = reverse("source_edit", args=[row.pk])
    original = draft(owner, name="Оклад")
    assert client.post(edit, original).status_code == 200
    before = snapshot(owner)
    assert client.post(edit, original).status_code == 409
    assert client.post(edit, original | {"name": "Старый черновик"}).status_code == 409
    assert snapshot(owner) == before


def test_source_routes_require_login_csrf_and_http_methods(client, owner):
    row = source(owner, "Оклад")
    urls = (reverse("source_create"), reverse("source_edit", args=[row.pk]))
    strict = Client(enforce_csrf_checks=True)
    for url in urls:
        assert strict.get(url).url == f"{reverse('login')}?next={url}"
    strict.force_login(owner)
    before = snapshot(owner)
    for url in urls:
        assert strict.get(url).status_code == 200
        assert strict.post(url, draft(owner)).status_code == 403
        assert client.put(url, draft(owner)).status_code == 405
    assert snapshot(owner) == before
    # The settings page supplies a CSRF cookie for the authenticated form.
    assert strict.get(reverse("settings")).status_code == 200
    csrf = strict.cookies["csrftoken"].value
    assert strict.post(urls[0], draft(owner), HTTP_X_CSRFTOKEN=csrf).status_code == 201
