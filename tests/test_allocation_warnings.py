"""D413. Manual warning priority and distribution navigation beside Baksik."""

from decimal import Decimal

import pytest
from django.urls import reverse
from playwright.sync_api import expect
from test_multisource_browser import owner as owner
from test_multisource_browser import visit as visit
from test_settlement import deferred
from test_standalone_funding import envelope

from envelopes.payments import create_payment

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]


@pytest.mark.parametrize(("theme", "width"), [("dark", 320), ("light", 1366)])
def test_manual_priority(owner, visit, live_server, allocate):
    deferred(owner, allocate, opening=5000)
    target = envelope(owner, "ЖКХ", "required")
    owner.budget.refresh_from_db()
    create_payment(owner.budget, target, "Вода", Decimal(1250), owner.budget.local_date())
    with visit() as page:
        page.goto(live_server.url + reverse("envelopes"))
        banner = page.locator(".envelope-summary .summary-balance")
        status = banner.locator("[data-warning-nav] span")
        expect(status).to_have_text("1 / 3")
        expect(banner.locator("[data-settle-deficit]")).to_be_visible()
        forward = banner.get_by_role("button", name="Следующее предупреждение")
        forward.press("Enter")
        expect(forward).to_be_focused()
        expect(status).to_have_text("2 / 3")
        expect(banner.locator("[data-required-gap]")).to_have_text("1 250 ₽")
        expect(banner.locator("[data-settle-deficit]")).to_be_hidden()
        forward.click()
        expect(status).to_have_text("3 / 3")
        expect(banner.locator("h2:visible")).to_have_text("Свободно 2 000 ₽")
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        forward.click()
        expect(status).to_have_text("1 / 3")
        banner.get_by_role("button", name="Предыдущее предупреждение").click()
        expect(status).to_have_text("3 / 3")
        banner.get_by_role("link", name="К распределению").click()
        expect(page).to_have_url(live_server.url + reverse("allocation"))
