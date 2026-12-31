from datetime import date
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.services import create_user
from accounts.models import Account
from accounts.services import create_account, new_creation_key

pytestmark = pytest.mark.django_db(transaction=True)


def add(user, name, amount=100):
    user.budget.refresh_from_db()
    return create_account(
        user,
        name=name,
        account_type="debit",
        bank_name="Банк Север",
        icon_id="finance-card",
        color_id="18",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=user.budget.revision,
    )


@pytest.fixture
def cards(client):
    owner = create_user("owner_example")
    client.force_login(owner)
    return add(owner, "Основная", "100.50"), add(owner, "Для покупок", 25)


def edit_url(card):
    return reverse("account_edit", args=[card.pk])


def draft(client, card):
    result = client.get(edit_url(card)).json()
    fields = result["fields"]
    assert "include_in_budget" not in fields
    for key in ("is_default", "include_in_total"):
        if fields.pop(key):
            fields[key] = "on"
    return fields | {"edit_token": result["edit_token"]}


def test_edit_requires_login_csrf_and_active_owned_targets(client, cards):
    main, second = cards
    archived = add(main.budget.owner, "Старая", 0)
    Account.objects.filter(pk=archived.pk).update(archived_at=timezone.now())
    url = edit_url(main)
    data = draft(client, main)
    strict = Client(enforce_csrf_checks=True)
    assert strict.get(url).url == f"{reverse('login')}?next={url}"
    strict.force_login(main.budget.owner)
    assert strict.post(url, data).status_code == 403
    assert client.post(edit_url(second), data).status_code == 409
    foreign = add(create_user("other_example"), "Чужая")
    del data["is_default"]
    for target in (foreign, archived):
        assert client.get(edit_url(target)).status_code == 404
        assert client.post(edit_url(target), data).status_code == 404
        validate = reverse("validate_account_edit", args=[target.pk])
        assert client.post(validate, data).status_code == 404
        assert client.post(url, data | {"replacement_id": target.pk}).status_code == 404


def test_edit_validates_names_and_preserves_opening(client, cards):
    main, _ = cards
    url = edit_url(main)
    initial = client.get(url)
    assert "no-store" in initial["Cache-Control"]
    assert initial.json()["can_correct"]
    assert initial.json()["balance"].split() == ["100,50", "₽"]
    opening = main.movements.values().get()
    data = draft(client, main)
    validate = reverse("validate_account_edit", args=[main.pk])
    assert client.post(validate, data).json()["errors"] == {}
    duplicate = data | {"name": "  ДЛЯ    покупок  "}
    assert "name" in client.post(validate, duplicate).json()["errors"]
    assert client.post(url, duplicate).status_code == 422
    for field in ("opening_amount", "opening_date", "current_balance"):
        assert client.post(url, data | {field: "500"}).status_code == 422
    changes = data | {"account_type": "savings", "name": "  Мой   резерв ", "color_id": "02"}
    assert client.post(url, changes).status_code == 200
    assert client.post(url, data).status_code == 409
    main.refresh_from_db()
    assert (main.account_type, main.name, main.color_id) == ("savings", "Мой резерв", "02")
    assert main.include_in_budget and main.include_in_total and main.is_default
    assert main.current_balance == Decimal("100.50")
    assert main.movements.values().get() == opening


def test_confirm_exact_default_replacement_and_headline_change(client, cards):
    main, second = cards
    url = edit_url(main)
    data = draft(client, main)
    del data["is_default"]
    assert client.post(url, data).status_code == 422
    data["replacement_id"] = second.pk
    del data["include_in_total"]
    response = client.post(url, data)
    assert response.status_code == 409
    preview = response.json()
    assert (preview["default_before"], preview["default_after"]) == (main.name, second.name)
    assert preview["before"]["total"].split() == ["125,50", "₽"]
    assert preview["after"]["total"].split() == ["25", "₽"]
    assert preview["before"]["budget"] == preview["after"]["budget"]
    assert preview["after"]["budget"].split() == ["125,50", "₽"]
    confirmed = data | {"confirmation": preview["confirmation"]}
    assert client.post(url, confirmed | {"comment": "Изменено"}).status_code == 409
    main.refresh_from_db()
    assert main.is_default and main.include_in_total
    assert client.post(url, confirmed).status_code == 200
    assert client.post(url, confirmed).status_code == 409
    main.refresh_from_db()
    assert not main.include_in_total and not main.is_default
    assert main.budget.accounts.get(is_default=True) == second
    main.budget.refresh_from_db()
    assert main.budget.revision == 3


def test_promoting_another_card_requires_confirmation_even_without_amount_changes(client, cards):
    main, second = cards
    url = edit_url(second)
    data = draft(client, second) | {"is_default": "on"}
    response = client.post(url, data)
    assert response.status_code == 409
    assert response.json()["before"] == response.json()["after"]
    assert main.budget.accounts.get(is_default=True) == main
    confirmed = data | {"confirmation": response.json()["confirmation"]}
    assert client.post(url, confirmed).status_code == 200
    assert main.budget.accounts.get(is_default=True) == second
