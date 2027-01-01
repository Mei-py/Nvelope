"""D123, D438. Funding offers are independent of committed openings and receipts."""

from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright
from test_account_save import draft

from access.services import create_user
from envelopes.funding import balances

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("funding_prompt_example")
    client.force_login(user)
    return user


def test_positive_opening_prompts_once_even_below_receipt_threshold(client, owner):
    create = reverse("account_create")
    prompt = reverse("allocation_prompt")
    data = draft(client, opening_amount="0,01")
    for _ in range(2):
        assert client.post(create, data).status_code == 200
    assert client.get(prompt).status_code == 405
    assert Client().post(prompt).status_code == 302
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(owner)
    assert strict.post(prompt).status_code == 403
    offer = client.post(prompt).json()
    assert len(offer["entries"]) == 1
    amount, opening, *_ = offer["entries"][0]
    assert opening and Decimal(amount) == Decimal(offer["free"]) == Decimal("0.01")
    assert client.post(create, data).status_code == 200
    assert client.post(prompt).json() == {}
    assert owner.budget.accounts.get().movements.count() == 1


@pytest.mark.browser
def test_home_defer_receipt_then_start_distribution(client, owner, live_server, settings, request):
    data = draft(client, opening_amount="0")
    assert client.post(reverse("account_create"), data).status_code == 200
    assert client.post(reverse("allocation_prompt")).json() == {}
    account = owner.budget.accounts.get()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=request.config.getoption("--browser-channel"))
        page = browser.new_page(reduced_motion="reduce", viewport={"width": 390, "height": 844})
        cookie = settings.SESSION_COOKIE_NAME
        page.context.add_cookies(
            [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
        )
        page.goto(live_server.url + reverse("index"))
        offer = page.locator("#fund-dialog")
        for action, total in (("Позже", 1000), ("Распределить сейчас", 2000)):
            page.locator(".home-actions [data-open-income]").click()
            income = page.locator("#income-dialog")
            income.locator("[name=amount]").fill("1000")
            income.get_by_role("button", name="Сохранить", exact=True).click()
            expect(offer).to_contain_text("Получен доход")
            expect(offer).to_contain_text(f"{total // 1000} 000 ₽")
            offer.get_by_role("button", name=action).click()
            expect(offer).to_have_count(0)
            if action == "Позже":
                expect(page.locator("[data-home-total]")).to_have_text("1 000 ₽")
                page.reload()
                expect(page.locator("script[data-prompt]")).to_have_count(0)
            else:
                page.wait_for_url(live_server.url + reverse("allocation"))
                expect(page.locator("#distribution")).to_be_visible()
        browser.close()
    account.refresh_from_db()
    assert account.current_balance == 2000
    assert balances(owner.budget) == {}
