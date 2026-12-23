from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from access.models import Theme, UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key

pytestmark = pytest.mark.django_db


def test_accounts_uses_signed_in_budget_and_theme(client):
    owner = create_user("owner_example")
    other = create_user("other_example")
    UserPreferences.objects.update_or_create(user=owner, defaults={"theme": Theme.DARK})
    account = create_account(
        owner,
        name="Кошелёк",
        account_type="cash",
        icon_id="home-house",
        color_id="01",
        opening_amount="125.50",
        opening_date=date(2020, 1, 1),
        revision=0,
        creation_key=new_creation_key(),
    )
    url = reverse("accounts")
    assert url == "/accounts/"
    client.force_login(owner)
    assert client.head(url).status_code == 200
    response = client.get(url, {"budget_id": other.budget.pk})
    assert response.status_code == 200
    assert response.context["section"] == "accounts"
    assert response.context["theme"] == Theme.DARK
    overview = response.context["overview"]
    assert overview.groups["cash"].accounts == (account,)
    assert overview.totals.total == Decimal("125.50")

    client.force_login(other)
    empty = client.get(url, {"budget_id": owner.budget.pk}).context["overview"]
    assert not empty.groups
    assert empty.totals.total == empty.totals.budget == 0
