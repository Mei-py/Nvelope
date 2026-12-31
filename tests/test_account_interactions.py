import os
from datetime import date
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from accounts.services import create_account, new_creation_key


@pytest.fixture
def account_page(live_server, request, client, settings):
    owner = create_user("visibility_example")
    for revision, (kind, name, amount) in enumerate(request.param):
        create_account(
            owner,
            account_type=kind,
            name=name,
            icon_id="finance-wallet",
            color_id="01",
            opening_amount=amount,
            opening_date=date(2020, 1, 1),
            creation_key=new_creation_key(),
            revision=revision,
        )
    client.force_login(owner)
    key = settings.SESSION_COOKIE_NAME
    cookie = {"name": key, "value": client.cookies[key].value, "url": live_server.url + "/"}

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page()
            page.context.add_cookies([cookie])
            page.goto(live_server.url + "/accounts/")
            yield page
        finally:
            browser.close()


@pytest.mark.browser
@pytest.mark.parametrize(
    "account_page", [[("debit", "Карта", 120), ("cash", "Кошелёк", 230)]], indirect=True
)
def test_account_visibility_and_collapse_last_one_visit(account_page):
    page = account_page
    group = page.get_by_role("button", name="Дебетовые")
    card = page.get_by_role("article").filter(has_text="Карта")
    wallet = page.get_by_role("article").filter(has_text="Кошелёк")
    hide_card = page.get_by_role("button", name="Скрыть баланс счёта «Карта»")
    hide_all = page.get_by_role("button", name="Скрыть все суммы")

    group.press("Space")
    expect(group).to_have_attribute("aria-expanded", "false")
    expect(card).to_be_hidden()
    expect(wallet).to_be_visible()
    expect(group).to_contain_text("Дебетовые 1 120 ₽")
    group.press("Enter")
    hide_card.press("Enter")
    expect(card).not_to_contain_text("120")
    expect(wallet).to_contain_text("230 ₽")
    expect(group).to_contain_text("120 ₽")
    expect(page.locator(".metric b")).to_have_text(["350 ₽", "350 ₽"])

    hide_all.click()
    visible = page.locator("main").inner_text()
    assert all(value not in visible for value in ("120", "230", "350"))
    expect(wallet.locator(".balance button")).to_be_disabled()
    page.get_by_role("button", name="Показать все суммы").click()
    expect(wallet).to_contain_text("230 ₽")
    expect(card).not_to_contain_text("120")
    page.get_by_role("button", name="Показать баланс счёта «Карта»").click()
    expect(card).to_contain_text("120 ₽")

    hide_card.click()
    group.click()
    hide_all.click()
    page.reload()
    expect(group).to_have_attribute("aria-expanded", "true")
    expect(hide_card).to_be_enabled()
    expect(card).to_contain_text("120 ₽")
    expect(page.locator(".metric b")).to_have_text(["350 ₽", "350 ₽"])


@pytest.mark.browser
@pytest.mark.parametrize(
    "account_page", [[("debit", "Карта", 16500), ("debit", "Запас", 0)]], indirect=True
)
def test_single_type_keeps_desktop_columns(account_page):
    page = account_page
    columns = page.locator(".account-groups > section")
    empty = columns.filter(has_not=page.locator("article"))
    expect(empty).to_have_text(["Накопительные 0", "Наличные 0"])
    expect(empty.locator("button, svg, b")).to_have_count(0)
    for width in (1024, 1625, 390):
        page.set_viewport_size({"width": width, "height": 864})
        for theme in ("light", "dark"):
            page.locator(f'[data-choice="{theme}"]').click()
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            expect(page.locator(".empty-type:visible")).to_have_count(0 if width == 390 else 2)
            if width >= 1024:
                boxes = [column.bounding_box() for column in columns.all()]
                assert len({box["y"] for box in boxes}) == 1
                assert max(box["width"] for box in boxes) <= width / 3
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if folder := os.environ.get("ACCOUNT_SCREENSHOTS"):
                page.screenshot(path=Path(folder) / f"accounts-{width}-{theme}.png")


@pytest.mark.browser
@pytest.mark.parametrize("account_page", [[("cash", "Кошелёк", 230)]], indirect=True)
def test_revisit_accounts_from_main_navigation(account_page):
    page = account_page
    nav = page.get_by_role("navigation", name="Основная навигация")
    group = page.get_by_role("button", name="Наличные")
    for width in (1366, 390):
        page.set_viewport_size({"width": width, "height": 768})
        group.click()
        page.get_by_role("button", name="Скрыть все суммы").click()
        nav.get_by_role("link", name="Главная").click()
        expect(page.locator("h1")).to_have_text("Главная")
        accounts = nav.get_by_role("link", name="Счета")
        accounts.click()
        expect(accounts).to_have_attribute("aria-current", "page")
        expect(group).to_have_attribute("aria-expanded", "true")
        expect(page.get_by_role("article")).to_be_visible()
        expect(page.get_by_role("article")).to_contain_text("230 ₽")
        expect(page.get_by_role("button", name="Карточки")).to_have_attribute(
            "aria-pressed", "true"
        )
        expect(page.get_by_role("button", name="Сверить балансы")).to_be_enabled()
        expect(page.get_by_role("link", name="Архив (0)")).to_be_visible()
        for name in ("Перевод", "Список"):
            control = page.get_by_role("button", name=name, exact=True)
            expect(control).to_be_visible()
            expect(control).to_be_disabled()
            assert control.get_attribute("title") is None


@pytest.mark.browser
@pytest.mark.parametrize(
    "account_page", [[("debit", "Карта" * 20, "9999999999.99")]], indirect=True
)
def test_mobile_accounts_fit_above_navigation(account_page):
    page = account_page
    page.evaluate("document.fonts.ready")
    expect(page.locator(".balance")).to_contain_text("9 999 999 999,99 ₽")
    for width in (320, 390, 768, 900, 1051):
        page.set_viewport_size({"width": width, "height": 640})
        for theme in ("light", "dark"):
            page.locator(f'[data-choice="{theme}"]').click()
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            overflow = page.locator(
                "html, .metric, .group, .tile, .identity, .balance"
            ).evaluate_all(
                """elements => elements.filter(el => el.scrollWidth > el.clientWidth + 1)
                    .map(el => el.className || el.tagName)"""
            )
            assert not overflow, (width, theme, overflow)
            if width == 900:
                assert page.locator(".summary-banner").bounding_box()["height"] <= 241
            assert page.locator(".account-grid .identity").bounding_box()["width"] >= 150
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            archive = page.locator(".archive").bounding_box()
            nav = page.get_by_role("navigation").bounding_box()
            assert 0 <= archive["y"] < archive["y"] + archive["height"] <= nav["y"]


@pytest.mark.browser
@pytest.mark.parametrize(
    "account_page",
    [
        [
            ("debit", "Основная", 100),
            ("debit", "Покупки", 200),
            ("savings", "Резерв", 300),
            ("cash", "Кошелёк", 400),
        ]
    ],
    indirect=True,
)
def test_account_groups_reflow_and_stack_cards(account_page):
    page = account_page
    groups = page.locator(".account-groups > section")
    expect(groups).to_have_count(3)
    cards = groups.first.locator(".account-grid .tile")
    for width, columns in ((390, 1), (900, 2), (1440, 3)):
        page.set_viewport_size({"width": width, "height": 900})
        boxes = [group.bounding_box() for group in groups.all()]
        assert sum(box["y"] == boxes[0]["y"] for box in boxes) == columns
        first, second = [card.bounding_box() for card in cards.all()]
        assert first["x"] == second["x"]
        assert first["y"] + first["height"] <= second["y"]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    groups.first.locator(".group").click()
    expect(groups.first.locator(".account-grid")).to_be_hidden()
    expect(groups.locator(".account-grid:visible")).to_have_count(2)


@pytest.mark.browser
@pytest.mark.parametrize(
    "account_page", [[("debit", "Основная", 120), ("cash", "Кошелёк", 230)]], indirect=True
)
def test_edit_account_preview_and_default_replacement(account_page):
    page = account_page
    page.set_default_timeout(5000)
    edit = page.get_by_role("button", name="Редактировать счёт «Основная»")
    edit.press("Enter")
    dialog = page.get_by_role("dialog", name="Редактировать счёт")
    expect(dialog.locator("[data-current-balance]")).to_have_text("120 ₽")
    expect(dialog.locator("[name=opening_amount]")).to_be_disabled()
    expect(dialog.locator("[name=icon_id]")).to_have_value("finance-wallet")
    expect(dialog.locator("[name=color_id]:checked")).to_have_value("01")
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    edit.click()
    name = dialog.locator("[name=name]")
    expect(name).to_have_attribute("autocomplete", "off")
    name.fill("Вклад")
    dialog.locator("[name=account_type]").select_option("savings")
    settings = dialog.locator(".account-settings-toggle")
    expect(settings).to_have_attribute("aria-expanded", "false")
    expect(dialog.locator("[name=comment]")).to_be_hidden()
    expect(dialog.locator("[name=bank_name]")).to_be_hidden()
    page.emulate_media(reduced_motion="reduce")
    preview = dialog.locator(".account-preview .tile")
    before = preview.bounding_box()
    settings.click()
    expect(dialog.locator("#account-appearance")).to_be_hidden()
    expect(dialog.locator("#account-settings")).to_have_css("transition-duration", "0s")
    expect(dialog.locator("[name=bank_name]")).to_be_visible()
    assert preview.bounding_box() == pytest.approx(before, abs=1)
    expect(dialog.locator("[name=include_in_budget]")).to_have_count(0)
    headline = dialog.locator("[name=include_in_total]")
    expect(headline).to_be_checked()
    headline.uncheck()
    dialog.locator("[name=is_default]").uncheck()
    save = dialog.locator("[type=submit]")
    expect(save).to_be_disabled()
    dialog.locator("[name=replacement_id]").select_option(label="Кошелёк")
    settings.click()
    expect(headline).to_be_hidden()
    save.click()
    confirm = page.locator("#confirm-edit")
    expect(confirm.locator("[data-before-budget]")).to_have_text("350 ₽")
    expect(confirm.locator("[data-after-budget]")).to_have_text("350 ₽")
    expect(confirm.locator("[data-after-total]")).to_have_text("230 ₽")
    expect(confirm.locator("[data-after-default]")).to_have_text("Кошелёк")
    confirm.locator("[value=cancel]").click()
    expect(dialog.locator("[name=name]")).to_have_value("Вклад")
    save.click()
    confirm.locator("[value=confirm]").click()
    expect(page.locator(".metric b")).to_have_text(["230 ₽", "350 ₽"])
    expect(page.get_by_role("article").filter(has_text="Кошелёк")).to_contain_text("По умолчанию")
    expect(page.get_by_role("article").filter(has_text="Вклад")).not_to_contain_text("Вне бюджета")


@pytest.mark.browser
@pytest.mark.parametrize("account_page", [[("savings", "Резерв", 0)]], indirect=True)
def test_zero_balance_edit_and_return_to_creation(account_page):
    page = account_page
    page.set_default_timeout(5000)
    page.locator(".edit-account").click()
    dialog = page.locator("#create-account")
    expect(dialog.locator("[name=is_default]")).to_be_disabled()
    dialog.get_by_role("button", name="Доп. настройки").click()
    dialog.locator("[name=include_in_total]").uncheck()
    dialog.locator("[type=submit]").click()
    confirm = page.locator("#confirm-edit")
    expect(confirm.locator("[data-confirm-account]")).to_contain_text("исключить из общей суммы")
    expect(confirm.locator("[data-after-budget]")).to_have_text("0 ₽")
    confirm.locator("[value=cancel]").click()
    page.keyboard.press("Escape")
    page.locator("#discard-dialog [value=confirm]").click()
    page.get_by_role("button", name="Создать счёт", exact=True).click()
    expect(dialog.locator("[name=name]")).to_have_value("")
    expect(dialog.locator("[name=icon_id]")).to_have_value("")
    expect(dialog.locator("[name=color_id]:checked")).to_have_count(0)
    expect(dialog.locator("[name=opening_amount]")).to_be_enabled()
    expect(dialog.locator("[name=is_default]")).to_be_enabled()


@pytest.mark.browser
@pytest.mark.parametrize("account_page", [[("debit", "Карта", 16306)]], indirect=True)
def test_mobile_edit_keeps_balance_in_preview_and_actions_on_one_line(account_page):
    page = account_page
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator(".edit-account").click()
    dialog = page.locator("#create-account")
    amount = dialog.locator(".account-preview [data-amount]")
    expect(amount).to_have_text("16 306 ₽")
    reconcile = dialog.locator("[data-reconcile-edit]")
    settings = dialog.locator(".account-settings-toggle")
    page.evaluate("document.fonts.ready")
    for width in (320, 375, 390, 430):
        page.set_viewport_size({"width": width, "height": 844})
        expect(amount).to_be_in_viewport()
        expect(dialog.locator("[data-current-balance]")).to_be_hidden()
        for expanded in ("false", "true"):
            expect(settings).to_have_attribute("aria-expanded", expanded)
            left, right = reconcile.bounding_box(), settings.bounding_box()
            assert left["height"] == right["height"] == 44
            assert left["y"] == right["y"]
            assert right["x"] - left["x"] - left["width"] == pytest.approx(8, abs=1)
            assert settings.locator("span").bounding_box()["height"] < 24
            settings.click()
    page.set_viewport_size({"width": 1366, "height": 768})
    expect(dialog.locator("[data-current-balance]")).to_be_visible()
    expect(dialog.locator("[data-current-balance]")).to_have_text("16 306 ₽")


@pytest.mark.browser
@pytest.mark.parametrize(
    "account_page", [[("debit", "Основная", 120), ("cash", "Кошелёк", 230)]], indirect=True
)
def test_reconcile_from_editor_preserves_unsaved_edits_and_selects_account(account_page):
    page = account_page
    page.get_by_role("button", name="Редактировать счёт «Кошелёк»").click()
    editor = page.locator("#create-account")
    name = editor.locator("[name=name]")
    name.fill("Другой кошелёк")
    editor.locator("[data-reconcile-edit]").click()
    expect(editor).to_be_visible()
    expect(name).to_have_value("Другой кошелёк")
    name.fill("Кошелёк")
    editor.locator("[data-reconcile-edit]").click()
    review = page.locator("#reconciliation-dialog")
    expect(review.locator("option:checked")).to_have_text("Кошелёк")
    expect(review.locator("[data-reconciliation-balance]")).to_contain_text("230")
    expect(editor).to_be_hidden()
