from datetime import date
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from envelopes.models import Envelope, EnvelopeVersion
from envelopes.selectors import envelope_overview
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner(client):
    user = create_user("envelope_overview_owner")
    client.force_login(user)
    return user


def add(user, revision, name, kind="everyday", **settings):
    return create_envelope(
        user,
        revision=revision,
        draft=EnvelopeDraft(
            name=name, envelope_type=kind, icon_id="health-cross", color_id="51", **settings
        ),
    )


def test_overview_requires_an_active_owned_budget_and_never_creates_one(client, owner):
    url = reverse("envelopes")
    assert url == "/envelopes/"
    assert Client().get(url).url == f"/login/?next={url}"
    assert client.post(url).status_code == 405
    assert client.head(url).status_code == 200
    Budget.objects.filter(owner=owner).delete()
    assert client.get(url).status_code == 403
    assert not Budget.objects.filter(owner=owner).exists()


def test_empty_overview_does_not_expose_foreign_records_or_write_preferences(client, owner):
    other = create_user("envelope_overview_other")
    add(other, 0, "Чужая цель", "savings", target_amount=12345, is_favorite=True)
    archived = add(other, 1, "Чужой архив")
    Envelope._base_manager.filter(pk=archived.pk).update(archived_at=timezone.now())
    create_account(
        other,
        revision=2,
        name="Чужой счёт",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount=123,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
    )
    response = client.get(reverse("envelopes"), {"budget_id": other.budget.pk, "user_id": other.pk})
    assert response.status_code == 200
    assert "no-store" in response["Cache-Control"]
    assert response.context["month_picker"]["month"] == owner.budget.local_date().isoformat()[:7]
    summary = response.context["overview"]
    assert [g.code for g in summary.groups] == [
        "required",
        "everyday",
        "discretionary",
        "savings",
        "reserve",
    ]
    assert all(not g.cards and g.total == 0 for g in summary.groups)
    assert (
        summary.total
        == summary.aside
        == summary.free
        == summary.count
        == summary.archive_count
        == 0
    )
    assert "Чуж" not in response.content.decode()
    assert "Конвертов пока нет" in response.content.decode()
    assert not owner.budget.envelopes.exists()
    assert Budget.objects.get(owner=owner).revision == 0
    assert not UserPreferences.objects.filter(user=owner).exists()


def test_cards_are_current_private_and_separate_from_targets_and_account_cash(client, owner):
    first = add(owner, 0, "Аптека <b>тест</b>", description="Скрытая заметка", is_favorite=True)
    edit = add(owner, 1, "Второй")
    add(owner, 2, "Отпуск", "savings", target_amount="20 000,01")
    add(owner, 3, "Запас", "reserve")
    add(owner, 4, "Ремонт", "reserve", target_amount=500)
    old = add(owner, 5, "В архиве")
    Envelope._base_manager.filter(pk=old.pk).update(archived_at=timezone.now())
    create_account(
        owner,
        revision=6,
        name="Личный кошелёк владельца",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount="90210.99",
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
    )
    response = client.get(reverse("envelopes"), {"month": "2026-04"})
    summary = response.context["overview"]
    assert summary.archive_count == 1 and summary.count == 5
    assert summary.total == summary.aside == 0 and summary.free == Decimal("90210.99")
    assert [len(g.cards) for g in summary.groups] == [0, 2, 0, 1, 2]
    cards = summary.groups[1].cards
    assert [c.id for c in cards] == [first.pk, edit.pk]
    assert cards[0].is_favorite and not cards[1].is_favorite
    assert cards[0].balance == cards[0].spent == cards[0].kopecks == 0
    goal = summary.groups[3].cards[0]
    assert goal.target == Decimal("20000.01") and goal.balance == goal.progress == 0
    reserve, repair = summary.groups[4].cards
    assert reserve.progress is None and repair.progress == 0
    assert reserve.spent == 0
    assert repair.spent is goal.spent is None
    html = response.content.decode()
    assert "Аптека &lt;b&gt;тест&lt;/b&gt;" in html
    assert "В архиве" not in html and "Скрытая заметка" not in html
    assert "Личный кошелёк владельца" not in html
    assert html.partition("<dialog")[0].count("Потрачено") == 3
    assert Budget.objects.get(owner=owner).revision == 7
    assert EnvelopeVersion.objects.count() == 6


def test_overview_does_not_query_per_card(owner, django_assert_num_queries):
    for i in range(10):
        add(owner, i, f"Конверт {i}")
    budget = owner.budget
    # Groups, balances, spending, archive count and the two free-funds aggregates.
    with django_assert_num_queries(6):
        data = envelope_overview(budget)
        assert data.count == 10 and data.archive_count == 0


@pytest.mark.parametrize("month", ["0000-01", "2026-02-01", "2026-13", "2026-1", "invalid"])
def test_invalid_month(client, owner, month):
    assert client.get(reverse("envelopes"), {"month": month}).status_code == 404


@pytest.mark.parametrize(
    ("month", "previous", "following"),
    [("0001-01", None, "0001-02"), ("2026-01", "2025-12", "2026-02"), ("9999-12", "9999-11", None)],
)
def test_overview_month_navigation(client, owner, month, previous, following):
    picker = client.get(reverse("envelopes"), {"month": month}).context["month_picker"]
    assert picker["month"] == month
    assert picker["previous_month"] == previous
    assert picker["next_month"] == following
