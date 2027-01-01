"""US-03. Reopen deferred coverage from Baksik and envelope details."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect
from test_multisource_browser import check_layout, money, source
from test_multisource_browser import owner as owner
from test_multisource_browser import visit as visit
from test_settlement import deferred

from envelopes.funding import balances

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [320, 1366])
def test_settle_from_baksik_then_details(owner, visit, live_server, allocate):
    card, _, food, fun, clothes = deferred(owner, allocate, opening=3000)
    with visit() as page:
        page.goto(live_server.url + reverse("envelopes"))
        warning = page.locator("[data-settle-deficit]:visible")
        modal = page.locator("#coverage-dialog")
        expect(warning).to_be_visible()
        warning.press("Enter")
        expect(modal).to_be_visible()
        expect(modal.locator("[data-later]")).to_be_hidden()
        modal.locator("[data-suggest]").click()
        expect(source(modal, fun)).to_have_value(money(600))
        expect(source(modal, clothes)).to_have_value(money(400))
        check_layout(page, modal)
        page.keyboard.press("Escape")
        expect(modal).to_be_hidden()
        warning.click()
        expect(modal).to_be_visible()
        expect(modal.locator("[data-remaining]")).to_have_text("1 000 ₽")
        source(modal, fun).fill("500")
        expect(modal.locator("[data-remaining]")).to_have_text("500 ₽")
        with page.expect_navigation():
            modal.locator("[type=submit]").click()
        expect(warning).to_be_visible()
        tile = page.locator("[data-envelope-card]").filter(has_text="Продукты")
        tile.locator("[data-open-envelope]").click()
        detail = page.locator("#envelope-details")
        detail.locator("[data-settle-deficit]").click()
        expect(modal).to_be_visible()
        expect(modal.locator("[data-remaining]")).to_have_text("500 ₽")
        source(modal, clothes).fill("500")
        expect(modal.locator("[data-remaining]")).to_have_text("0 ₽")
        with page.expect_navigation():
            modal.locator("[type=submit]").click()
        expect(warning).to_have_count(0)
        tile.locator("[data-open-envelope]").click()
        expect(detail.locator("[data-balance]")).to_have_text("0 ₽")
        expect(detail.locator("[data-settle-deficit]")).to_be_hidden()
    card.refresh_from_db()
    assert card.current_balance == 2000 and card.movements.count() == 2
    assert balances(owner.budget) == {food: 0, fun: 700, clothes: 300}


@pytest.mark.parametrize(("theme", "width"), [("dark", 320), ("light", 1366)])
def test_baksik_allows_reallocation_during_budget_gap(owner, visit, live_server, allocate):
    card, _, food, fun, clothes = deferred(owner, allocate)
    with visit() as page:
        page.goto(live_server.url + reverse("envelopes"))
        banner = page.locator("[data-allocation-warning]")
        expect(banner).to_contain_text("1 000 ₽")
        banner.locator("[data-settle-deficit]").click()
        modal = page.locator("#coverage-dialog")
        modal.locator("[data-suggest]").click()
        expect(source(modal, fun)).to_have_value(money(600))
        expect(source(modal, clothes)).to_have_value(money(400))
        expect(modal.locator("[data-remaining]")).to_have_text("0 ₽")
        with page.expect_navigation():
            modal.locator("[type=submit]").click()
        expect(banner).to_have_count(0)
        expect(page.locator("[data-settle-deficit]:visible")).to_have_count(0)
    card.refresh_from_db()
    assert card.current_balance == 1000 and card.movements.count() == 2
    assert balances(owner.budget) == {food: 0, fun: 600, clothes: 400}
