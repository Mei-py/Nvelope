"""D443 and D449: a split is one movement per participant, never a cash posting."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect
from test_multisource_browser import owner as owner
from test_multisource_browser import visit as visit
from test_standalone_funding import account, envelope, revision, submission

from envelopes.allocations import allocate, reallocate
from envelopes.services import EnvelopeDraft, edit_envelope

pytestmark = pytest.mark.django_db(transaction=True)
NOTE = "Резерв <em>на месяц</em>"


def split(user):
    account(user, "Карта", 12000)
    home = envelope(user, "Дом")
    food = envelope(user, "Продукты")
    internet = envelope(user, "Связь")
    allocate(user, envelope_id=home, amount=10000, **submission(user))
    reallocate(
        user,
        source_id=home,
        destinations={food: "7000.01", internet: 1000},
        release="1999.99",
        comment=NOTE,
        **submission(user),
    )
    return home, food, internet


def test_split_keeps_original_names_and_separate_correction(owner, client):
    home, food, internet = split(owner)
    edit_envelope(
        owner,
        home,
        revision=revision(owner),
        draft=EnvelopeDraft(
            name="Квартира", envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )
    reallocate(owner, source_id=food, destinations={internet: 500}, **submission(owner))

    def movements(pk):
        response = client.get(reverse("envelope_history", args=[pk]), {"type": "reallocation"})
        data = response.json()
        assert not float(data["spent"])
        return data["movements"]

    (original,) = movements(home)
    assert original["amount"] == "-10000.00"
    data = original["split"]
    assert data["source"] == "Дом"
    assert data["comment"] == NOTE
    assert data["total"] == "10000.00"
    assert data["release"] == "1999.99"
    assert {leg["name"]: leg["amount"] for leg in data["destinations"]} == {
        "Продукты": "7000.01",
        "Связь": "1000.00",
    }
    correction, initial = movements(food)
    assert correction["amount"] == "-500.00"
    assert initial["amount"] == "7000.01"
    assert initial["split"] == data == movements(internet)[1]["split"]


@pytest.mark.browser
@pytest.mark.parametrize(("theme", "width"), [("dark", 320), ("light", 1366)])
def test_split_history_expands_with_keyboard(owner, visit, live_server):
    split(owner)
    with visit() as page:
        page.goto(live_server.url + reverse("envelopes"))
        tile = page.locator("[data-envelope-card]").filter(has_text="Продукты")
        tile.locator("[data-open-envelope]").click()
        details = page.locator(".envelope-movements details")
        summary = details.locator("summary")
        expect(summary).to_contain_text("Из «Дом»")
        summary.press("Enter")
        expect(details.locator("small").last).to_have_text(NOTE)
        expect(details.locator("em")).to_have_count(0)
        expect(details).to_contain_text("В свободные средства")
        expect(details).to_contain_text("В «Связь»")
        page.evaluate("document.fonts.ready")
        assert details.evaluate("el => el.scrollWidth <= el.clientWidth")
        summary.press("Space")
        expect(details.locator("small").last).to_be_hidden()
