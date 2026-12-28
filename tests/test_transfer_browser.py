import re
from contextlib import contextmanager
from datetime import date, time

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key
from transactions.models import Transfer

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.browser]


@pytest.fixture
def owner(client):
    user = create_user("transfer_browser_example")
    client.force_login(user)
    return user


def accounts(owner, count=2, second_balance=8000):
    return [
        create_account(
            owner,
            name=name,
            account_type="debit",
            icon_id="finance-card",
            color_id="18",
            opening_amount=amount,
            opening_date=date(2020, 1, 1),
            creation_key=new_creation_key(),
            revision=index,
        )
        for index, (name, amount) in enumerate(
            [("Основной", 45000), ("Для покупок", second_balance), ("Другой", 3000)][:count]
        )
    ]


@pytest.fixture
def visit(live_server, request, settings, owner, client):
    @contextmanager
    def open_page(route, *, mobile=False):
        if mobile:
            UserPreferences.objects.update_or_create(user=owner, defaults={"theme": "dark"})
        cookie = settings.SESSION_COOKIE_NAME
        width, height = (390, 844) if mobile else (1366, 768)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=request.config.getoption("--browser-channel")
            )
            page = browser.new_page(viewport={"width": width, "height": height})
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            try:
                page.goto(live_server.url + reverse(route))
                yield page
            finally:
                browser.close()

    return open_page


def open_transfer(page, source):
    trigger = page.locator("[data-open-transfer]").first
    expect(trigger).to_be_enabled()
    trigger.click()
    dialog = page.locator("#transfer-dialog")
    expect(dialog.locator("[name=source_id]")).to_have_value(str(source.pk))
    expect(dialog.locator("[name=has_fee]")).not_to_be_checked()
    expect(dialog.locator("[name=fee]")).to_be_hidden()
    return dialog


@pytest.mark.parametrize("count", [0, 1, 2])
def test_fewer_than_two_active_accounts_disables_all_entry_points(owner, visit, live_server, count):
    rows = accounts(owner, count, second_balance=0)
    if count == 2:
        rows[1].archived_at = timezone.now()
        rows[1].save(update_fields=["archived_at"])
    with visit("index") as page:
        for route in ("index", "accounts", "transactions"):
            if route != "index":
                page.goto(live_server.url + reverse(route))
            button = page.locator("[data-open-transfer]").first
            expect(button).to_be_visible()
            expect(button).to_be_disabled()
            expect(page.locator("#transfer-dialog")).to_be_hidden()


def test_home_swap_and_fee_toggle_then_save_without_fee(owner, visit):
    source, destination = accounts(owner)
    with visit("index") as page:
        dialog = open_transfer(page, source)
        expect(dialog.locator("[name=destination_id]")).to_have_value(str(destination.pk))
        dialog.locator("[data-swap]").click()
        expect(dialog.locator("[name=source_id]")).to_have_value(str(destination.pk))
        expect(dialog.locator("[name=destination_id]")).to_have_value(str(source.pk))
        dialog.locator("[data-swap]").click()
        dialog.locator("[name=amount]").fill("10000")
        toggle = dialog.get_by_text("Есть комиссия", exact=True)
        toggle.click()
        dialog.locator("[name=fee]").fill("100")
        expect(dialog.locator("[data-total]")).to_contain_text(re.compile(r"10\s*100"))
        toggle.click()
        expect(dialog.locator("[name=fee]")).to_be_hidden()
        expect(dialog.locator("[data-total]")).to_contain_text(re.compile(r"10\s*000"))
        expect(dialog.locator("[data-source] [data-projected]")).to_contain_text(
            re.compile(r"35\s*000")
        )
        dialog.locator("[type=submit]").click()
        expect(page.locator(".toast [role=status]")).to_have_text("Перевод сохранён")
    transfer = Transfer.objects.get()
    assert transfer.fee_id is None
    assert transfer.outgoing.account.current_balance == 35000
    assert transfer.incoming.account.current_balance == 18000


def test_accounts_mobile_manual_recipient_fee_and_uncertain_retry(owner, visit):
    source, destination, _ = accounts(owner, 3)
    with visit("accounts", mobile=True) as page:
        dialog = open_transfer(page, source)
        recipient = dialog.locator("[name=destination_id]")
        expect(recipient).to_have_value("")
        recipient.select_option(str(destination.pk))
        dialog.locator("[name=amount]").fill("10000")
        dialog.locator("[name=effective_time]").fill("14:30")
        dialog.locator("[name=effective_date]").fill("2024-04-10")
        expect(dialog.locator("[name=effective_time]")).to_have_value("14:30")
        dialog.get_by_text("Есть комиссия", exact=True).click()
        dialog.locator("[name=fee]").fill("100")
        dialog.locator("[name=comment]").fill("На покупки")
        expect(dialog.locator("[data-source] [data-projected]")).to_contain_text(
            re.compile(r"34\s*900")
        )
        expect(dialog.locator("[data-destination] [data-projected]")).to_contain_text(
            re.compile(r"18\s*000")
        )
        assert dialog.evaluate("node => node.scrollWidth <= node.clientWidth")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        def lose_response(route):
            assert route.fetch().status == 201
            route.abort()

        page.route("**" + reverse("transfer"), lose_response, times=1)
        dialog.locator("[type=submit]").click()
        expect(dialog.locator("[data-retry]")).to_be_visible()
        expect(dialog.locator("[name=comment]")).to_have_value("На покупки")
        dialog.locator("[data-retry]").click()
        expect(page.locator(".toast [role=status]")).to_have_text("Перевод сохранён")
    transfer = Transfer.objects.get()
    assert transfer.fee.amount == -100
    assert transfer.outgoing.effective_date == date(2024, 4, 10)
    assert transfer.outgoing.effective_time == time(14, 30)
    assert transfer.outgoing.account.current_balance == 34900
    assert transfer.incoming.account.current_balance == 18000


def test_operations_cancel_then_confirm_overdraft(owner, visit):
    source, _ = accounts(owner)
    with visit("transactions") as page:
        dialog = open_transfer(page, source)
        dialog.locator("[name=amount]").fill("500")
        page.keyboard.press("Escape")
        page.locator("#discard-dialog").get_by_role("button", name="Не сохранять").click()
        expect(dialog).to_be_hidden()
        dialog = open_transfer(page, source)
        expect(dialog.locator("[name=amount]")).to_have_value("")
        dialog.locator("[name=amount]").fill("45000")
        dialog.get_by_text("Есть комиссия", exact=True).click()
        dialog.locator("[name=fee]").fill("100")
        dialog.locator("[type=submit]").click()
        expect(dialog.locator("[data-confirm]")).to_be_visible()
        dialog.locator("[data-confirm]").click()
        expect(page.locator(".toast [role=status]")).to_have_text("Перевод сохранён")
        expect(page.locator("[data-row][data-kind=transfer]")).to_contain_text("Комиссия")
    assert Transfer.objects.get().outgoing.account.current_balance == -100


def test_home_transfer_preserves_month_and_shows_fee_once(owner, visit):
    source, _ = accounts(owner)
    with visit("index", mobile=True) as page:
        page.goto(page.url + "?month=2024-04")
        dialog = open_transfer(page, source)
        dialog.locator("[name=effective_date]").fill("2024-04-10")
        dialog.locator("[name=amount]").fill("10000")
        dialog.locator("[name=has_fee]").check()
        dialog.locator("[name=fee]").fill("100")
        dialog.locator("[name=comment]").fill("На покупки")
        dialog.locator("[type=submit]").click()
        row = page.locator("[data-home-operation]")
        expect(row).to_have_count(1)
        expect(page.locator(".month output")).to_have_text("Апрель 2024")
        expect(page.locator("[data-home-total]")).to_have_text("52 900 ₽")
        expect(page.locator("[data-home-income]")).to_have_text("0 ₽")
        expect(page.locator("[data-home-spending]")).to_have_text("-100 ₽")
        expect(row).to_contain_text("Основной → Для покупок")
        expect(row.locator("strong")).to_have_text("10 000 ₽")
        expect(row.locator("small")).to_have_text("Комиссия 100 ₽")
        page.locator(".toast button").click()
        row.click()
        details = page.locator("[data-home-details]:visible")
        for text in ("Основной", "Для покупок", "10 000 ₽", "100 ₽", "На покупки"):
            expect(details).to_contain_text(text)
        page.keyboard.press("Escape")
        expect(details).to_be_hidden()


def test_reopening_after_discard_never_shows_old_draft_on_load_error(owner, visit):
    source, _ = accounts(owner)
    with visit("transactions") as page:
        dialog = open_transfer(page, source)
        dialog.locator("[name=comment]").fill("Отменённый перевод")
        dialog.locator("[name=amount]").fill("500")
        page.keyboard.press("Escape")
        page.locator("#discard-dialog").get_by_role("button", name="Не сохранять").click()
        expect(dialog).to_be_hidden()
        page.route("**" + reverse("transfer"), lambda route: route.abort(), times=1)
        page.locator("[data-open-transfer]").click()
        expect(dialog.locator("[data-retry]")).to_be_visible()
        expect(dialog.locator("[name=comment]")).to_have_value("")
        expect(dialog.locator("[name=amount]")).to_have_value("")
        expect(dialog.locator("[data-current]").first).not_to_contain_text("45 000")
        dialog.locator("[data-retry]").click()
        expect(dialog.locator("[name=source_id]")).to_have_value(str(source.pk))
        expect(dialog.locator("[name=amount]")).to_be_enabled()
    assert not Transfer.objects.exists()


def test_small_phone_keyboard_and_fee_errors(owner, visit):
    source, _ = accounts(owner)
    with visit("transactions", mobile=True) as page:
        page.set_viewport_size({"width": 320, "height": 568})
        dialog = open_transfer(page, source)
        amount = dialog.locator("[name=amount]")
        amount.fill("9" * 1000)
        expect(amount).to_have_value("9" * 1000)
        amount.fill("100,5")
        expect(dialog.locator("[data-total]")).to_have_text("100,50 ₽")
        amount.fill("10000,25")
        expect(amount).to_have_value(re.compile(r"10\s000,25"))
        toggle = dialog.locator("[name=has_fee]")
        toggle.focus()
        page.keyboard.press("Space")
        page.keyboard.press("Tab")
        fee = dialog.locator("[name=fee]")
        expect(fee).to_be_focused()
        expect(fee).to_be_in_viewport()
        fee.fill("0")
        dialog.locator("[type=submit]").click()
        expect(fee).to_have_attribute("aria-invalid", "true")
        expect(fee).to_be_focused()
        fee.fill("0,25")
        page.keyboard.press("Tab")
        comment = dialog.locator("[name=comment]")
        expect(comment).to_be_focused()
        expect(comment).to_be_in_viewport()
        expect(dialog.locator("[data-total]")).to_contain_text(re.compile(r"10\s000,50"))
        expect(dialog.locator("[type=submit]")).to_be_in_viewport()
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth")
    assert not Transfer.objects.exists()


def test_refresh_disables_transfer_if_second_account_is_no_longer_available(owner, visit):
    accounts(owner)

    def updated_draft(route):
        response = route.fetch()
        data = response.json()
        data["accounts"] = data["accounts"][:1]
        route.fulfill(response=response, json=data)

    with visit("accounts") as page:
        page.route("**" + reverse("transfer"), updated_draft, times=1)
        trigger = page.locator("[data-open-transfer]")
        trigger.click()
        dialog = page.locator("#transfer-dialog")
        expect(dialog.get_by_text("Для перевода нужны два активных счёта.")).to_be_visible()
        expect(dialog.locator("[type=submit]")).to_be_disabled()
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        expect(trigger).to_be_disabled()
