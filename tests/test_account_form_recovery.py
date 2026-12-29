from datetime import date

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from accounts.services import create_account, new_creation_key


@pytest.fixture
def account_tabs(live_server, request, client, settings):
    owner = create_user("recovery_example")
    account = create_account(
        owner,
        name="Основная карта",
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount="100.00",
        opening_date=date(2020, 4, 10),
        creation_key=new_creation_key(),
        revision=0,
    )
    client.force_login(owner)
    cookie = settings.SESSION_COOKIE_NAME
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            url = live_server.url + reverse("accounts")
            page.goto(url)
            second = context.new_page()
            second.goto(url)
            page.bring_to_front()
            yield page, second, account
        finally:
            browser.close()


def open_edit(page):
    page.get_by_role("button", name="Редактировать счёт «Основная карта»").click()
    dialog = page.locator("#create-account")
    expect(dialog.locator("[name=name]")).to_have_value("Основная карта")
    return dialog


def prepare_draft(page, mode):
    if mode == "create":
        page.get_by_role("button", name="Создать счёт", exact=True).click()
        dialog = page.locator("#create-account")
        field = dialog.locator("[name=name]")
        field.fill("Новый вклад")
        dialog.locator("[name=account_type]").select_option("debit")
        dialog.locator(".icon-trigger").click()
        dialog.locator('[data-icon="finance-card"]').click()
        dialog.locator(".icon-apply").click()
        dialog.locator('[name="color_id"][value="18"]').check()
        confirmation = None
    elif mode == "edit":
        dialog = open_edit(page)
        dialog.get_by_role("button", name="Доп. настройки").click()
        field = dialog.locator("[name=comment]")
        field.fill("Черновик изменений")
        confirmation = None
    else:
        edit = open_edit(page)
        edit.locator("[data-correction]").click()
        dialog = page.locator("#opening-correction")
        expect(dialog).to_be_visible()
        field = dialog.locator("[name=opening_amount]")
        field.fill("150,01")
        confirmation = page.locator("#confirm-opening")
    expect(dialog.locator("[type=submit]")).to_be_enabled()
    return dialog, field, confirmation


def save_draft(dialog, confirmation):
    dialog.locator("[type=submit]").click()
    if confirmation is not None:
        expect(confirmation).to_be_visible()
        confirmation.locator("[value=confirm]").click()


@pytest.mark.browser
@pytest.mark.parametrize("mode", ["create", "edit", "opening"])
def test_stale_draft_preserved_until_refresh_is_confirmed(account_tabs, mode):
    page, second, _ = account_tabs
    dialog, field, confirmation = prepare_draft(page, mode)
    original_value = field.input_value()

    concurrent = open_edit(second)
    concurrent.locator("[name=name]").fill("Переименована")
    concurrent.locator("[type=submit]").click()
    expect(second.locator(".account-grid .tile")).to_contain_text("Переименована")
    page.bring_to_front()

    save_draft(dialog, confirmation)
    expect(dialog.locator("[data-refresh-draft]")).to_be_visible()
    expect(field).to_have_value(original_value)
    expect(dialog.locator("[type=submit]")).to_be_disabled()
    refresh = page.locator("#refresh-account-draft")
    dialog.locator("[data-refresh-draft]").click()
    expect(refresh).to_be_visible()
    refresh.locator("[value=cancel]").click()
    expect(dialog).to_be_visible()
    expect(field).to_have_value(original_value)
    dialog.locator("[data-refresh-draft]").click()
    refresh.locator("[value=confirm]").click()
    expect(page.locator(".account-grid .tile")).to_contain_text("Переименована")
    expect(dialog).to_be_hidden()
    expect(page.locator(".metric b")).to_have_text(["100 ₽", "100 ₽"])


@pytest.mark.browser
@pytest.mark.parametrize("mode", ["edit", "opening"])
@pytest.mark.parametrize("committed", [False, True])
def test_lost_response_retains_draft_and_cannot_apply_twice(account_tabs, mode, committed):
    page, _, account = account_tabs
    opening = mode == "opening"
    dialog, field, confirmation = prepare_draft(page, mode)
    original_value = field.input_value()
    endpoint = reverse("account_opening" if opening else "account_edit", args=[account.pk])

    def lose_response(route):
        if committed:
            response = route.fetch()
            assert response.status == 200
        route.abort()

    page.route("**" + endpoint, lose_response, times=1)
    save_draft(dialog, confirmation)
    expect(dialog.locator("[role=alert]")).to_be_visible()
    expect(field).to_have_value(original_value)
    retry = dialog.get_by_role("button", name="Повторить", exact=True)
    expect(retry).to_be_enabled()
    retry.click()

    if committed:
        expect(dialog.locator("[data-refresh-draft]")).to_be_visible()
        expect(field).to_have_value(original_value)
        dialog.locator("[data-refresh-draft]").click()
        page.locator("#refresh-account-draft [value=confirm]").click()
    expect(dialog).to_be_hidden()
    expect(page.locator(".metric b")).to_have_text(
        ["150,01 ₽", "150,01 ₽"] if opening else ["100 ₽", "100 ₽"]
    )

    expect(page.locator(".account-grid .tile")).to_have_count(1)
    edit_url = reverse("account_edit", args=[account.pk])
    saved = page.request.get(page.url.split("/accounts/")[0] + edit_url).json()
    assert saved["revision"] == "2"
    if not opening:
        assert saved["fields"]["comment"] == original_value


@pytest.mark.browser
def test_collapsed_settings_reveal_invalid_comment(account_tabs):
    page, _, _ = account_tabs
    dialog = open_edit(page)
    settings = dialog.locator(".account-settings-toggle")
    comment = dialog.locator("[name=comment]")
    settings.click()
    comment.fill("я" * 1001)
    settings.click()
    expect(settings).to_have_attribute("aria-expanded", "true")
    expect(comment).to_have_attribute("aria-invalid", "true")
    expect(comment).to_have_value("я" * 1001)
    comment.fill("Обновлённый комментарий")
    expect(dialog.locator("[type=submit]")).to_be_enabled()
    settings.click()
    expect(comment).to_be_hidden()
    settings.click()
    expect(comment).to_have_value("Обновлённый комментарий")


@pytest.mark.browser
def test_validation_failure_can_be_retried_without_changing_draft(account_tabs):
    page, _, account = account_tabs
    dialog = open_edit(page)
    dialog.get_by_role("button", name="Доп. настройки").click()
    field = dialog.locator("[name=comment]")
    url = reverse("validate_account_edit", args=[account.pk])
    pattern = "**" + url
    page.route(pattern, lambda route: route.abort())
    field.fill("Черновик без соединения")
    retry = dialog.locator("[data-retry-validation]")
    expect(retry).to_be_visible()
    expect(dialog.locator("[type=submit]")).to_be_disabled()
    page.unroute(pattern)
    retry.click()
    expect(retry).to_be_hidden()
    expect(field).to_have_value("Черновик без соединения")
    expect(dialog.locator("[type=submit]")).to_be_enabled()


def assert_dialog_fits(page, dialog, width, height):
    expect(dialog).to_be_visible()
    header = dialog.locator(".modal-header").bounding_box()
    body = dialog.locator(".modal-body").bounding_box()
    footer = dialog.locator(".modal-footer").bounding_box()
    box = dialog.bounding_box()
    assert 0 <= box["x"] <= box["x"] + box["width"] <= width + 1
    assert 0 <= header["y"] <= header["y"] + header["height"] <= body["y"] + 1
    assert body["y"] + body["height"] <= footer["y"] + 1
    assert footer["y"] + footer["height"] <= height + 1
    assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    dialog.locator(".modal-body").evaluate("el => el.scrollTop = el.scrollHeight")
    assert abs(dialog.locator(".modal-footer").bounding_box()["y"] - footer["y"]) <= 1
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.browser
@pytest.mark.parametrize("width", [320, 390, 768])
def test_mobile_forms_both_themes_and_keyboard(account_tabs, width):
    page, _, _ = account_tabs
    height = 568
    page.set_viewport_size({"width": width, "height": height})
    for theme in ("light", "dark"):
        page.locator(f'[data-choice="{theme}"]').click()
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        page.get_by_role("button", name="Создать счёт", exact=True).press("Enter")
        form = page.locator("#create-account")
        name = form.locator("[name=name]")
        expect(name).to_be_focused()
        name.fill("ДлинноеНазвание" * 6)
        form.locator("[name=account_type]").select_option("debit")
        form.locator("[name=opening_amount]").fill("9 999 999 999,99")
        trigger = form.locator(".icon-trigger")
        trigger.press("Enter")
        picker = form.get_by_role("dialog", name="Выбрать иконку")
        expect(picker).to_be_visible()
        page.keyboard.press("ArrowRight")
        assert page.evaluate("document.activeElement.matches('.icon-choice')")
        page.keyboard.press("Space")
        picker.locator(".icon-apply").press("Enter")
        expect(picker).to_be_hidden()
        expect(trigger).to_be_focused()
        color = form.locator('[name=color_id][value="18"]')
        color.press("Space")
        expect(color).to_be_checked()
        expect(form.locator("[data-amount]")).to_have_text("9 999 999 999,99 ₽")
        amount = form.locator("[name=opening_amount]")
        assert amount.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        amount_box = amount.bounding_box()
        date_box = form.locator("[name=opening_date]").bounding_box()
        assert amount_box["y"] + amount_box["height"] <= date_box["y"]
        expect(form.locator("[type=submit]")).to_be_enabled()
        assert_dialog_fits(page, form, width, height)
        settings = form.get_by_role("button", name="Доп. настройки")
        settings.press("Space")
        expect(form.locator("[name=comment]")).to_be_visible()
        assert_dialog_fits(page, form, width, height)
        page.keyboard.press("Escape")
        discard = page.locator("#discard-dialog")
        expect(discard).to_be_visible()
        discard.locator("[value=cancel]").press("Enter")
        expect(form).to_be_visible()
        expect(name).to_have_value("ДлинноеНазвание" * 6)
        page.keyboard.press("Escape")
        discard.locator("[value=confirm]").press("Enter")
        expect(form).to_be_hidden()

        edit = open_edit(page)
        assert_dialog_fits(page, edit, width, height)
        edit.locator("[data-correction]").press("Enter")
        opening = page.locator("#opening-correction")
        expect(opening).to_be_visible()
        opening.locator("[name=opening_amount]").fill("9 999 999 999,99")
        expect(opening.locator("[type=submit]")).to_be_enabled()
        assert_dialog_fits(page, opening, width, height)
        table = opening.locator(".opening-comparison").bounding_box()
        notice = opening.locator(".opening-notice").bounding_box()
        assert table["y"] + table["height"] <= notice["y"] + 1
        opening.locator("[type=submit]").press("Enter")
        confirm = page.locator("#confirm-opening")
        assert_dialog_fits(page, confirm, width, height)
        page.keyboard.press("Escape")
        expect(opening).to_be_visible()
        expect(opening.locator("[name=opening_amount]")).to_have_value("9 999 999 999,99")
        page.keyboard.press("Escape")
        discard.locator("[value=confirm]").press("Enter")
        expect(opening).to_be_hidden()
        expect(edit).to_be_visible()
        page.keyboard.press("Escape")
        expect(edit).to_be_hidden()
