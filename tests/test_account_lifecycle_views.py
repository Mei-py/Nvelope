from datetime import date
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, edit_account, new_creation_key
from budgets.models import Budget

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("archive_views_example")
    client.force_login(user)
    return user


def add(user, name="Для поездок", amount=0, *, used=False):
    row = create_account(
        user,
        name=name,
        account_type="debit",
        bank_name="Банк Север",
        icon_id="finance-card",
        color_id="02",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=Budget.objects.get(owner=user).revision,
    )
    if used:
        row.reconciliations.create(recorded_balance=amount, observed_balance=amount)
    return row


def url(row):
    return reverse("account_lifecycle", args=[row.pk])


def confirm(client, row, action, **fields):
    state = client.get(url(row)).json()
    assert state["action"] == action
    data = {"action": action, "revision": state["revision"], **fields}
    preview = client.post(url(row), data)
    assert preview.status_code == 200 and "no-store" in preview["Cache-Control"]
    token = preview.json()["confirmation"]
    assert token and Account.objects.filter(pk=row.pk).exists()
    response = client.post(url(row), data | {"confirmation": token})
    assert response.status_code == 200 and response.json()["ok"]
    return data | {"confirmation": token}


def test_archive_access_control_and_methods(client, owner):
    row = add(owner)
    archive = reverse("account_archive")
    for path in (archive, url(row)):
        assert Client().get(path).url == f"{reverse('login')}?next={path}"
        assert "no-store" in client.get(path)["Cache-Control"]
        assert client.put(path).status_code == 405
    assert client.post(archive).status_code == 405
    assert Client().post(url(row)).status_code == 302
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(owner)
    assert strict.post(url(row), {"action": "delete", "revision": 1}).status_code == 403
    foreign = add(create_user("outside_archive_views_example"))
    assert client.get(url(foreign)).status_code == 404
    assert client.post(url(foreign), {"action": "delete", "revision": 1}).status_code == 404


def test_archive_is_newest_first_scoped_and_escaped(client, owner):
    active = add(owner, "Основная карта вне архива")
    first = add(owner, "Карта <b>один</b>", used=True)
    last = add(owner, "Карта два", used=True)
    outsider = create_user("foreign_archive_example")
    other = Client()
    other.force_login(outsider)
    foreign = add(outsider, "Чужая", used=True)
    confirm(other, foreign, "archive")
    for row in (first, last):
        confirm(client, row, "archive")
    response = client.get(reverse("account_archive"), {"budget_id": foreign.budget_id})
    html = response.content.decode()
    assert html.index(last.name) < html.index("Карта &lt;b&gt;один&lt;/b&gt;")
    assert active.name not in html and foreign.name not in html
    assert client.get(url(foreign)).status_code == 404
    assert client.post(url(foreign), {"action": "restore", "revision": 5}).status_code == 404
    assert "Архив (2)" in client.get(reverse("accounts")).content.decode()


def test_delete_confirmation_is_bound_to_revision_and_cannot_be_replayed(client, owner):
    row = add(owner, amount=5000)
    state = client.get(url(row)).json()
    assert state["action"] == "delete" and Decimal(state["amount"]) == 5000
    data = {"action": "delete", "revision": state["revision"]}
    for invalid in ({"action": "invalid"}, {"revision": "x"}, {"revision": ""}):
        assert client.post(url(row), data | invalid).status_code == 422
    assert client.post(url(row), data | {"confirmation": "invalid"}).status_code == 409
    token = client.post(url(row), data).json()["confirmation"]
    assert Budget.objects.get(owner=owner).revision == 1
    edit_account(owner, row.pk, revision=1, name="Другая карта")
    for revision in (1, 2):
        response = client.post(url(row), data | {"confirmation": token, "revision": revision})
        assert response.status_code == 409 and response.json()["error"]
    assert AccountMovement.objects.get().amount == 5000
    replay = confirm(client, row, "delete")
    assert client.post(url(row), replay).status_code == 404
    assert not Account.objects.exists() and not AccountMovement.objects.exists()
    assert Budget.objects.get(owner=owner).revision == 3


def test_history_blocks_deletion_and_nonzero_balance_blocks_archive(client, owner):
    row = add(owner, amount=300, used=True)
    state = client.get(url(row)).json()
    assert state["action"] == "archive" and state["blocked"]
    for action in ("delete", "archive"):
        response = client.post(url(row), {"action": action, "revision": state["revision"]})
        assert response.status_code in (409, 422) and response.json()["error"]
    row.refresh_from_db()
    assert row.archived_at is None and row.current_balance == 300


def test_default_replacement_and_conflicting_restore(client, owner):
    row = add(owner, used=True)
    replacement = add(owner, "Запасная")
    foreign = add(create_user("replacement_views_example"))
    state = client.get(url(row)).json()
    assert state["replacement_choices"] == [{"id": str(replacement.pk), "name": replacement.name}]
    data = {"action": "archive", "revision": state["revision"]}
    assert client.post(url(row), data).status_code == 422
    assert client.post(url(row), data | {"replacement_id": foreign.pk}).status_code == 404
    confirm(client, row, "archive", replacement_id=replacement.pk)
    assert not client.get(url(row)).json()["name_conflict"]
    add(owner, row.name.upper())
    state = client.get(url(row)).json()
    assert state["name_conflict"]
    data = {"action": "restore", "revision": state["revision"]}
    assert client.post(url(row), data).status_code == 422
    confirm(client, row, "restore", name="Прежняя")
    row.refresh_from_db()
    assert row.name == "Прежняя" and row.archived_at is None
    assert Account.objects.get(budget=row.budget, is_default=True) == replacement
