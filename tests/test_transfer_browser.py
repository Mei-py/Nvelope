import re
from contextlib import contextmanager
from datetime import date, time

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright
from test_transfer_funding import account, assign

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key
from envelopes.funding import balances, position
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
    fee = dialog.locator("[name=fee]")
    expect(fee).to_be_visible()
    expect(fee).to_be_disabled()
    expect(fee).to_have_attribute("placeholder", "0")
    return dialog


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [320, 1366])
def test_transfer_funding_preview_and_cancellation(owner, visit, allocate, theme, width):
    source = account(owner, "Карта", 50000)
    destination = account(owner, "Вклад", 0, "savings")
    assign(owner, allocate, "Отпуск", "savings", 20000)
    UserPreferences.objects.update_or_create(user=owner, defaults={"theme": theme})
    with visit("transactions") as page:
        page.set_viewport_size({"width": width, "height": 620})
        dialog = open_transfer(page, source)
        dialog.locator("[name=amount]").fill("20000")
        rows = dialog.locator("[data-transfer-funding] tr")
        free = rows.filter(has_text="Не распределено")
        expect(free.locator("[data-after]")).to_have_text("30 000 ₽")
        dialog.locator("[name=has_fee]").check()
        dialog.locator("[name=fee]").fill("100")
        expect(free.locator("[data-after]")).to_have_text("29 900 ₽")
        expect(free.locator("[data-before]")).to_have_text("30 000 ₽")
        page.evaluate("document.fonts.ready")
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        dialog.locator("[type=submit]").click()
        row = page.locator("[data-row][data-kind=transfer]")
        expect(row).to_contain_text("Комиссия")
        row.click()
        editor = page.locator("#operation-detail")
        editor.locator("[name=fee]").fill("50")
        editor.get_by_role("button", name="Сохранить", exact=True).click()
        impact = editor.locator("tbody tr").filter(has_text="Не распределено")
        expect(impact.locator("td").last).to_have_text("29 950 ₽")
        page.keyboard.press("Escape")
        expect(editor.locator("[name=fee]")).to_have_value("50")
        editor.locator("[data-delete]").click()
        expect(impact.locator("td").last).to_have_text("30 000 ₽")
        expect(impact.locator("td").first).to_have_text("29 900 ₽")
        editor.locator("[data-cancel-edit]").press("Enter")
        expect(editor.locator("[data-delete]")).to_be_visible()
        editor.locator("[data-delete]").click()
        expect(impact.locator("td").last).to_have_text("30 000 ₽")
        editor.locator("[type=submit]").click()
        expect(editor).to_be_hidden()
        expect(row).to_have_count(0)
    assert not Transfer.objects.exists()
    source.refresh_from_db()
    destination.refresh_from_db()
    assert (source.current_balance, destination.current_balance) == (50000, 0)


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [320, 1366])
def test_fee_envelope_create_and_change_to_free(owner, visit, allocate, theme, width):
    source = account(owner, "Карта", 50000)
    account(owner, "Вклад", 0, "savings")
    vacation = assign(owner, allocate, "Отпуск", "savings", 20000)
    UserPreferences.objects.update_or_create(user=owner, defaults={"theme": theme})
    with visit("transactions") as page:
        page.set_viewport_size({"width": width, "height": 620})
        dialog = open_transfer(page, source)
        selector = dialog.locator("select[name=fee_envelope_id]")
        expect(selector).to_be_hidden()
        dialog.locator("[name=amount]").fill("10000")
        dialog.locator("[name=has_fee]").check()
        dialog.locator("[name=fee]").fill("100")
        expect(selector).to_have_value("")
        selector.select_option(str(vacation))
        rows = dialog.locator("[data-transfer-funding] tr")
        expect(rows.filter(has_text="Отпуск").locator("[data-after]")).to_have_text("19 900 ₽")
        expect(rows.filter(has_text="Не распределено").locator("[data-after]")).to_have_text(
            "30 000 ₽"
        )
        page.evaluate("document.fonts.ready")
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        dialog.locator("[type=submit]").click()
        row = page.locator("[data-row][data-kind=transfer]")
        row.click()
        editor = page.locator("#operation-detail")
        current = editor.locator("select[name=fee_envelope_id]")
        expect(current).to_have_value(str(vacation))
        current.select_option("")
        editor.get_by_role("button", name="Сохранить", exact=True).click()
        impact = editor.locator("tbody tr").filter(has_text="Отпуск")
        expect(impact.locator("td").last).to_have_text("20 000 ₽")
        editor.locator("[type=submit]").click()
        expect(editor).to_be_hidden()
        expect(row).to_have_count(1)
    source.refresh_from_db()
    assert source.current_balance == 39900
    assert balances(owner.budget) == {vacation: 20000}
    assert position(owner.budget).free == 29900


@pytest.mark.parametrize("mobile", [False, True])
def test_quick_actions_match_across_pages(owner, visit, live_server, mobile):
    accounts(owner)
    with visit("index", mobile=mobile) as page:

        def appearance(selector):
            return page.locator(selector).first.evaluate(
                """button => {
                    const style = getComputedStyle(button);
                    const icon = button.querySelector('svg');
                    return [style.background, style.color, style.border, style.borderRadius,
                            style.boxShadow, getComputedStyle(icon).color, icon.innerHTML];
                }"""
            )

        def banner_height():
            expect(page.locator(".summary-actions")).to_have_css("gap", "8px")
            page.evaluate("document.fonts.ready")
            return page.locator(".summary-banner").bounding_box()["height"]

        height = banner_height()
        home = {
            action: appearance(f"[data-open-{action}]")
            for action in ("expense", "income", "transfer")
        }
        assert home["expense"][0] != home["income"][0]
        page.goto(live_server.url + reverse("transactions"))
        assert banner_height() == height
        for action, expected in home.items():
            assert appearance(f"[data-open-{action}]") == expected
        page.goto(live_server.url + reverse("accounts"))
        assert banner_height() == height
        assert appearance("[data-open-transfer]") == home["transfer"]
        assert appearance(".account-actions .create-account")[:-1] == home["expense"][:-1]
        assert (
            appearance(".account-actions [data-open-reconciliation]")[:-1] == home["transfer"][:-1]
        )
        page.locator(".account-actions .create-account").click()
        editor = page.locator("#create-account")
        expect(editor).to_be_visible()
        fields = editor.locator(".modal-body" if mobile else ".account-fields")
        expect(fields).to_have_css("row-gap", "12px")
        expect(editor.locator(".modal-footer")).to_have_css("gap", "8px")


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


def test_transfer_settings_use_free_space_above_dialog(owner, visit):
    source, _ = accounts(owner)
    with visit("index", mobile=True) as page:
        page.set_viewport_size({"width": 375, "height": 812})
        dialog = open_transfer(page, source)
        page.evaluate("document.fonts.ready")
        toggle = dialog.locator(".expense-settings-toggle")
        panel = dialog.locator(".movement-settings")
        body = dialog.locator(".modal-body")
        for opened in (True, False):
            toggle.click()
            panel.evaluate("el => Promise.all(el.getAnimations().map(a => a.finished))")
            expect(toggle).to_have_attribute("aria-expanded", str(opened).lower())
            assert body.evaluate("el => el.scrollHeight === el.clientHeight")
            expect(dialog.locator(".modal-footer")).to_be_in_viewport(ratio=1)


def test_transfer_settings_expand_down_and_reopen_cleanly(owner, visit):
    source, _ = accounts(owner)
    with visit("index") as page:
        page.set_viewport_size({"width": 1366, "height": 960})
        dialog = open_transfer(page, source)
        button = dialog.locator(".expense-settings-toggle")
        panel = dialog.locator(".movement-settings")
        top = dialog.bounding_box()["y"]
        height = dialog.bounding_box()["height"]
        button.click()
        expect(panel).to_be_visible()
        panel.evaluate("el => Promise.all(el.getAnimations().map(animation => animation.finished))")
        assert dialog.bounding_box()["y"] == pytest.approx(top, abs=1)
        assert dialog.bounding_box()["height"] > height
        button.click()
        button.click()
        expect(button).to_have_attribute("aria-expanded", "true")
        expect(panel).to_be_visible()
        page.emulate_media(reduced_motion="reduce")
        button.click()
        expect(panel).to_be_hidden()
        assert panel.evaluate("el => el.getAnimations().length") == 0
        assert dialog.bounding_box()["height"] == pytest.approx(height, abs=1)


@pytest.mark.parametrize("mobile", [False, True])
def test_transfer_account_arrows_and_placeholder(owner, visit, mobile):
    source, destination, other = accounts(owner, count=3)
    with visit("index", mobile=mobile) as page:
        dialog = open_transfer(page, source)
        recipient = dialog.locator("[name=destination_id]")
        expect(recipient).to_have_value("")
        for selector in (dialog.locator("[name=source_id]"), recipient):
            if selector.evaluate("el => getComputedStyle(el).appearance !== 'base-select'"):
                pytest.skip("This browser uses a system account picker")
            initial = selector.input_value()
            field = selector.locator("..")
            arrow = field.locator(":scope > svg").bounding_box()
            x = arrow["x"] + arrow["width"] / 2
            y = arrow["y"] + arrow["height"] / 2
            if mobile:
                box = field.bounding_box()
                assert arrow["width"] == arrow["height"] >= 16
                assert y == pytest.approx(box["y"] + box["height"] / 2, abs=1)
            page.mouse.click(x, y)
            expect(dialog.locator("select:open")).to_have_count(1)
            expect(selector.locator("option:visible")).to_have_count(3, timeout=1000)
            expect(selector.locator('option[value=""]')).to_be_hidden()
            page.mouse.click(x, y)
            expect(dialog.locator("select:open")).to_have_count(0, timeout=1000)
            expect(selector).to_have_value(initial)
        dialog.locator("#transfer-destination").click()
        recipient.locator(f'option[value="{destination.pk}"]').click()
        expect(dialog.locator("select:open")).to_have_count(0, timeout=1000)
        dialog.locator("[name=source_id]").select_option(str(other.pk))
        expect(recipient).to_have_value(str(destination.pk))
        for field, selected in zip(
            dialog.locator(".transfer-accounts .expense-field").all(),
            (other, destination),
            strict=True,
        ):
            expect(field.locator("option:checked")).to_have_text(selected.name)
            expect(field.locator("strong")).to_be_visible(visible=not mobile)
            expect(field.locator(".expense-icon")).to_be_visible(visible=not mobile)


def test_home_swap_and_fee_toggle_then_save_without_fee(owner, visit):
    source, destination = accounts(owner)
    with visit("index") as page:
        dialog = open_transfer(page, source)
        expect(dialog.locator(".modal-body")).to_have_css("row-gap", "12px")
        expect(dialog.locator(".modal-footer")).to_have_css("gap", "8px")
        expect(dialog.locator("[name=destination_id]")).to_have_value(str(destination.pk))
        dialog.locator("[data-swap]").click()
        expect(dialog.locator("[name=source_id]")).to_have_value(str(destination.pk))
        expect(dialog.locator("[name=destination_id]")).to_have_value(str(source.pk))
        dialog.locator("[data-swap]").click()
        dialog.locator("[name=amount]").fill("10000")
        toggle = dialog.get_by_role("switch", name="Есть комиссия")
        fields = dialog.locator(".expense-account .expense-field")
        source_box = fields.first.bounding_box()
        destination_box = fields.last.bounding_box()
        assert source_box["x"] + source_box["width"] < destination_box["x"]
        assert source_box["width"] == pytest.approx(destination_box["width"], abs=1)
        assert source_box["y"] == pytest.approx(destination_box["y"], abs=1)
        amount_box = dialog.locator(".expense-amount .expense-field").bounding_box()
        fee = dialog.locator("[name=fee]")
        fee_box = fee.locator("..").bounding_box()
        assert amount_box["y"] > source_box["y"] + source_box["height"]
        assert amount_box["width"] == pytest.approx(fee_box["width"], abs=1)
        assert amount_box["x"] + amount_box["width"] < fee_box["x"]
        assert fee_box["y"] == pytest.approx(amount_box["y"], abs=1)
        expect(dialog.locator("[data-total]")).to_contain_text(re.compile(r"10\s*000"))
        toggle.click()
        expect(fee).to_be_enabled()
        fee.fill("100")
        expect(dialog.locator("[data-total]")).to_contain_text(re.compile(r"10\s*100"))
        toggle.click()
        expect(fee).to_be_visible()
        expect(fee).to_be_disabled()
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
        settings = dialog.get_by_role("button", name="Доп. настройки")
        expect(settings).to_have_attribute("aria-expanded", "false")
        expect(dialog.locator("[name=effective_date]")).to_be_hidden()
        expect(dialog.locator("[name=effective_time]")).to_be_hidden()
        expect(dialog.locator("[name=comment]")).to_be_hidden()
        settings.click()
        dialog.locator("[name=effective_time]").fill("14:30")
        dialog.locator("[name=effective_date]").fill("2024-04-10")
        expect(dialog.locator("[name=effective_time]")).to_have_value("14:30")
        dialog.get_by_role("switch", name="Есть комиссия").click()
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
        dialog.get_by_role("switch", name="Есть комиссия").click()
        dialog.locator("[name=fee]").fill("100")
        dialog.locator("[type=submit]").click()
        expect(dialog.locator("[data-confirm]")).to_be_visible()
        dialog.locator("[data-confirm]").click()
        expect(page.locator(".toast [role=status]")).to_have_text("Перевод сохранён")
        expect(page.locator("[data-row][data-kind=transfer]")).to_contain_text("Комиссия")
        offer = page.locator(".summary-balance [data-overdraft-offer]")
        expect(offer).to_be_visible()
        page.evaluate("document.fonts.ready")
        assert offer.evaluate("el => el.scrollWidth <= el.clientWidth && !el.matches('.card')")
        offer.get_by_role("button", name="Позже").click()
        expect(offer).to_be_hidden()
    assert Transfer.objects.get().outgoing.account.current_balance == -100


def test_missing_income_restores_swapped_transfer_with_fee(owner, visit):
    destination, source = accounts(owner)
    with visit("index", mobile=True) as page:
        dialog = open_transfer(page, destination)
        dialog.locator("[data-swap]").click()
        dialog.locator("[name=amount]").fill("8000")
        dialog.locator("[name=has_fee]").check()
        dialog.locator("[name=fee]").fill("100")
        dialog.locator("[type=submit]").click()
        dialog.get_by_role("button", name="Добавить доход").click()
        income = page.locator("#income-dialog")
        expect(income.locator("[name=account_id]")).to_have_value(str(source.pk))
        income.locator("[name=amount]").fill("150")
        income.locator("[name=effective_time]").fill("10:30")
        income.locator("[type=submit]").click()
        expect(income).to_be_hidden()
        expect(dialog).to_be_visible()
        expect(dialog.locator("[name=source_id]")).to_have_value(str(source.pk))
        expect(dialog.locator("[name=destination_id]")).to_have_value(str(destination.pk))
        expect(dialog.locator("[name=fee]")).to_have_value("100")
        expect(dialog.locator("[data-source] [data-projected]")).to_have_text("50 ₽")
        expect(dialog.locator("[data-confirm]")).to_be_hidden()
        dialog.locator("[type=submit]").click()
        expect(page.locator(".toast [role=status]")).to_have_text("Перевод сохранён")
        expect(page.locator("[data-overdraft-offer]")).to_be_hidden()
    transfer = Transfer.objects.get()
    assert transfer.outgoing.account.current_balance == 50
    assert transfer.incoming.account.current_balance == 53000
    assert transfer.fee.amount == -100
    assert source.movements.get(movement_type="income").amount == 150


def test_home_transfer_preserves_month_and_shows_fee_once(owner, visit):
    source, _ = accounts(owner)
    with visit("index", mobile=True) as page:
        page.goto(page.url + "?month=2024-04")
        dialog = open_transfer(page, source)
        dialog.get_by_role("button", name="Доп. настройки").click()
        dialog.locator("[name=effective_date]").fill("2024-04-10")
        dialog.locator("[name=amount]").fill("10000")
        dialog.locator("[name=has_fee]").check()
        dialog.locator("[name=fee]").fill("100")
        dialog.locator("[name=comment]").fill("На покупки")
        dialog.get_by_role("button", name="Доп. настройки").click()
        expect(dialog.locator("[name=comment]")).to_be_hidden()
        dialog.locator("[type=submit]").click()
        row = page.locator("[data-home-operation]")
        expect(row).to_have_count(1)
        expect(page.locator("form.month output")).to_have_text("Апрель 2024")
        expect(page.locator("[data-home-total]")).to_have_text("52 900 ₽")
        expect(page.locator("[data-home-income]")).to_have_text("0 ₽")
        expect(page.locator("[data-home-spending]")).to_have_text("-100 ₽")
        expect(row).to_contain_text("Основной → Для покупок")
        expect(row.locator("strong")).to_have_text("10 000 ₽")
        expect(row.locator("small")).to_have_text("Комиссия 100 ₽")
        page.locator(".toast:visible button").click()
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
        dialog.get_by_role("button", name="Доп. настройки").click()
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
        expect(dialog.locator("[name=comment]")).to_be_hidden()
    assert not Transfer.objects.exists()


def test_large_transfer_balance_keeps_kopecks_and_currency_together(owner, visit):
    source, _ = accounts(owner, second_balance=9_999_999_999)
    with visit("transactions", mobile=True) as page:
        dialog = open_transfer(page, source)
        dialog.locator("[name=amount]").fill("0,99")
        projected = dialog.locator("[data-destination] [data-projected]")
        expect(projected).to_have_text("9 999 999 999,99 ₽")
        for width in (320, 390):
            page.set_viewport_size({"width": width, "height": 568})
            assert projected.evaluate(
                """cell => {
                    const tail = document.createRange();
                    tail.setStart(cell.firstChild, cell.textContent.lastIndexOf("999,99"));
                    tail.setEnd(cell.firstChild, cell.textContent.length);
                    return tail.getClientRects().length === 1 && cell.scrollWidth <= cell.clientWidth + 1;
                }"""
            )


def test_small_phone_keyboard_and_fee_errors(owner, visit):
    source, _ = accounts(owner, second_balance=98000)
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
        row = dialog.locator("[data-destination]")
        expect(row.locator("[data-current]")).to_have_text("98 000 ₽")
        projected = row.locator("[data-projected]")
        expect(projected).to_have_text("108 000,25 ₽")
        expect(dialog.get_by_role("columnheader", name="Итоги")).to_be_visible()
        assert dialog.locator(".transfer-preview table").evaluate(
            """table => {
                const headers = [...table.tHead.rows[0].cells];
                return [...table.tBodies[0].rows].every(row => {
                    const cells = [...row.cells];
                    return cells.every((cell, index) => {
                        const box = cell.getBoundingClientRect();
                        const header = headers[index].getBoundingClientRect();
                        return box.top === cells[0].getBoundingClientRect().top
                            && box.right === header.right && cell.scrollWidth <= cell.clientWidth + 1;
                    });
                });
            }"""
        )
        assert projected.evaluate(
            """cell => {
                const text = document.createRange();
                text.selectNodeContents(cell);
                return text.getClientRects().length === 1 && cell.scrollWidth <= cell.clientWidth + 1;
            }"""
        )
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
        expect(dialog.locator("[name=fee_envelope_id]")).to_be_focused()
        page.keyboard.press("Tab")
        settings = dialog.get_by_role("button", name="Доп. настройки")
        expect(settings).to_be_focused()
        page.keyboard.press("Enter")
        expect(settings).to_have_attribute("aria-expanded", "true")
        page.keyboard.press("Tab")
        expect(dialog.locator(".expense-calendar")).to_be_focused()
        page.keyboard.press("Tab")
        expect(dialog.locator("[name=effective_date]")).to_be_focused()
        comment = dialog.locator("[name=comment]")
        for _ in range(10):
            page.keyboard.press("Tab")
            if comment.evaluate("el => el === document.activeElement"):
                break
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
