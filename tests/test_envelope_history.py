"""Stage 2.6. Read monthly envelope movements independently of cash history."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from access.services import create_user
from budgets.models import Budget
from categories.models import ExpenseCategory, SpendingType
from categories.services import create_category
from envelopes import history
from envelopes.models import Envelope, EnvelopeVersion
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = pytest.mark.django_db


@pytest.fixture
def catalogue(client):
    owner = create_user("history_example")
    client.force_login(owner)
    card = create_envelope(
        owner,
        revision=0,
        draft=EnvelopeDraft(
            name="Продукты", envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )
    parent = create_category(
        owner,
        revision=1,
        name="Питание",
        icon_id="food-basket",
        color_id="17",
        spending_type=SpendingType.EVERYDAY,
        envelope_choice=str(card.pk),
    )
    child = create_category(
        owner, revision=2, name="Рынки", icon_id="food-cart", parent_id=parent.pk
    )
    return card, parent, child, reverse("envelope_history", args=[card.pk])


def test_empty_history_is_read_only_and_respects_month_boundaries(client, catalogue):
    card, parent, child, url = catalogue
    before = Budget.objects.get(pk=card.budget_id).revision
    response = client.get(url)
    assert response.status_code == 200 and "no-store" in response["Cache-Control"]
    data = response.json()
    assert data["month"] == card.budget.local_date().isoformat()[:7]
    assert data["opening_balance"] is None
    assert data["movements"] == []
    assert client.get(url, {"month": "0001-01"}).json()["previous_month"] is None
    assert client.get(url, {"month": "9999-12"}).json()["next_month"] is None
    for pk in (parent.pk, child.pk):
        filtered = client.get(url, {"month": "2026-01", "type": "expense", "category": pk}).json()
        assert filtered["movements"] == []
        assert filtered["previous_month"] == "2025-12"
        assert filtered["next_month"] == "2026-02"
    assert Budget.objects.get(pk=card.budget_id).revision == before
    assert EnvelopeVersion.objects.filter(envelope=card).count() == 1


def test_history_restricts_http_method_owner_and_categories(client, catalogue):
    card, parent, child, url = catalogue
    assert Client().get(url).url == f"/login/?next={url}"
    assert client.post(url).status_code == 405
    other = create_user("history_other")
    foreign = create_category(
        other,
        revision=0,
        name="Личный транспорт",
        icon_id="transport-taxi",
        color_id="17",
        spending_type=SpendingType.EVERYDAY,
    )
    assert client.get(url, {"category": foreign.pk}).status_code == 404
    ExpenseCategory.objects.filter(pk=child.pk).update(
        archived_at=timezone.now(), archive_batch=uuid4()
    )
    assert client.get(url, {"category": child.pk}).status_code == 404
    other_client = Client()
    other_client.force_login(other)
    assert other_client.get(url).status_code == 404
    assert other_client.get(url, {"category": parent.pk}).status_code == 404
    Envelope._base_manager.filter(pk=card.pk).update(archived_at=timezone.now())
    assert client.get(url).status_code == 404


@pytest.mark.parametrize(
    "query",
    [
        "month=2026-13",
        "month=2026-1",
        "month=2026-01&month=2026-02",
        "type=income",
        "type=expense&type=allocation",
        "category=-1",
        "category=999999999999999999999999",
        "category=&category=",
        "owner=1",
    ],
)
def test_history_rejects_malformed_or_ambiguous_filters(client, catalogue, query):
    *_, url = catalogue
    assert client.get(f"{url}?{query}").status_code == 404


def test_history_filters_only_rows_and_preserves_month_totals(client, catalogue, monkeypatch):
    card, parent, child, url = catalogue

    def month(envelope, first):
        assert envelope.pk == card.pk and first == date(2026, 4, 1)
        return history.MonthHistory(
            opening_balance=Decimal("100.01"),
            spent=Decimal("15.25"),
            movements=(
                history.Movement(
                    date(2026, 4, 22), "expense", "Рынки", Decimal("-10.25"), category_id=child.pk
                ),
                history.Movement(
                    date(2026, 4, 21), "expense", "Питание", Decimal("-5.00"), category_id=parent.pk
                ),
                history.Movement(date(2026, 4, 20), "reallocation", "В поездку", Decimal("-50.00")),
                history.Movement(date(2026, 4, 19), "allocation", "Пополнение", Decimal("300.00")),
            ),
        )

    monkeypatch.setattr(history, "read_month", month)

    def fetch(**filters):
        response = client.get(url, {"month": "2026-04", **filters}).json()
        assert response["spent"] == "15.25"
        assert response["opening_balance"] == (None if filters else "100.01")
        return response["movements"]

    rows = fetch()
    assert [row["amount"] for row in rows] == ["-10.25", "-5.00", "-50.00", "300.00"]
    assert rows[0]["date"] == "2026-04-22" and rows[0]["title"] == "Рынки"
    assert fetch(category=parent.pk) == rows[:2]
    assert fetch(type="expense", category=child.pk) == rows[:1]
    assert fetch(type="allocation") == rows[-1:]
    assert fetch(type="reallocation") == rows[2:3]
    assert fetch(type="allocation", category=child.pk) == []
