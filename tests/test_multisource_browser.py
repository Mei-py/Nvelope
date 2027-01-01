"""US-03. Selecting several sources and returning linked funding from history."""

import re
from contextlib import contextmanager

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright
from test_multisource import funded
from test_standalone_funding import envelope
from test_transaction_corrections import account

from access.models import UserPreferences
from access.services import create_user
from envelopes.funding import balances

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def owner(client):
    user = create_user("coverage_browser_example")
    client.force_login(user)
    return user


@pytest.fixture
def visit(owner, live_server, client, settings, request, theme, width):
    UserPreferences.objects.update_or_create(user=owner, defaults={"theme": theme})

    @contextmanager
    def open_page():
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=request.config.getoption("--browser-channel")
            )
            try:
                page = browser.new_page(
                    viewport={"width": width, "height": 640}, reduced_motion="reduce"
                )
                cookie = settings.SESSION_COOKIE_NAME
                page.context.add_cookies(
                    [
                        {
                            "name": cookie,
                            "value": client.cookies[cookie].value,
                            "url": live_server.url,
                        }
                    ]
                )
                yield page
            finally:
                browser.close()

    return open_page


def source(dialog, pk):
    return dialog.locator(f"[data-source-id='{pk}']")


def money(amount):
    return re.compile(rf"^{amount}(?:[,.]00)?$")


def check_layout(page, modal):
    page.evaluate("document.fonts.ready")
    assert modal.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(modal.locator("[type=submit]")).to_be_in_viewport(ratio=1)


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [320, 1366])
def test_suggest_cancel_save_and_correct(owner, visit, live_server, allocate):
    card = account(owner, opening=4000)
    food = funded(owner, allocate, "Продукты", 1000, "everyday")
    fun = funded(owner, allocate, "Развлечения", 1500)
    clothes = funded(owner, allocate, "Одежда", 1000)
    with visit() as page:
        page.goto(live_server.url + reverse("transactions") + f"?expense_envelope={food}")
        expense = page.locator("#expense-dialog")
        amount = expense.locator("[name=amount]")
        amount.fill("3000")
        pick = expense.locator("[data-open-coverage]")
        modal = page.locator("#coverage-dialog")
        expect(pick).to_be_visible()
        pick.press("Enter")
        expect(modal).to_be_visible()
        modal.locator("[data-suggest]").click()
        expect(source(modal, 0)).to_have_value(money(500))
        expect(source(modal, fun)).to_have_value(money(900))
        expect(source(modal, clothes)).to_have_value(money(600))
        check_layout(page, modal)
        page.keyboard.press("Escape")
        expect(modal).to_be_hidden()
        expect(amount).to_have_value(re.compile(r"3\s?000"))
        expect(expense.locator("[data-choice]")).to_contain_text("Продукты")
        expect(expense.get_by_role("button", name="Сохранить", exact=True)).to_be_disabled()
        pick.click()
        modal.locator("[data-suggest]").click()
        expect(modal.locator("[data-remaining]")).to_have_text("0 ₽")
        modal.locator("[type=submit]").click()
        expect(modal).to_be_hidden()
        expect(expense.locator("[data-projected]")).to_have_text("0 ₽")
        expense.get_by_role("button", name="Сохранить", exact=True).click()
        expect(expense).to_be_hidden()
        page.locator("[data-row][data-kind=expense]").click()
        detail = page.locator("#operation-detail")
        detail.locator("[name=amount]").fill("2000")
        detail.get_by_role("button", name="Сохранить", exact=True).click()
        detail.locator("[data-open-coverage]").click()
        expect(source(modal, clothes)).to_have_value(money(600))
        expect(source(modal, fun)).to_have_value(money(400))
        check_layout(page, modal)
        source(modal, clothes).fill("500")
        expect(modal.locator("[type=submit]")).to_be_disabled()
        source(modal, fun).fill("500")
        modal.locator("[type=submit]").click()
        detail.get_by_role("button", name="Подтвердить", exact=True).click()
        expect(detail).to_be_hidden()
    card.refresh_from_db()
    assert card.current_balance == 2000 and card.movements.count() == 2
    assert balances(owner.budget) == {food: 0, fun: 1100, clothes: 900}


@pytest.mark.parametrize(("theme", "width"), [("dark", 320), ("light", 1366)])
def test_required_source_acknowledgement(owner, visit, live_server, allocate):
    card = account(owner, opening=1100)
    food = envelope(owner, "Продукты")
    rent = funded(owner, allocate, "Аренда", 1000, "required")
    with visit() as page:
        page.goto(live_server.url + reverse("transactions") + f"?expense_envelope={food}")
        expense = page.locator("#expense-dialog")
        expense.locator("[name=amount]").fill("500")
        expense.locator("[data-open-coverage]").click()
        modal = page.locator("#coverage-dialog")
        modal.locator("[data-other-sources] summary").click()
        source(modal, rent).fill("300")
        accept = modal.locator("[data-acknowledge]")
        expect(accept).to_be_visible()
        expect(accept).not_to_be_checked()
        expect(modal.locator("[type=submit]")).to_be_disabled()
        accept.check()
        expect(modal.locator("[data-remaining]")).to_have_text("200 ₽")
        modal.locator("[type=submit]").click()
        expect(expense.locator("[data-projected]")).to_have_text("−200 ₽")
        expense.get_by_role("button", name="Сохранить", exact=True).click()
        expect(expense).to_be_hidden()
    card.refresh_from_db()
    assert card.current_balance == 600
    assert balances(owner.budget) == {rent: 700, food: -200}
