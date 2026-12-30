import os
from datetime import date
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from accounts.services import create_account, new_creation_key

SECTIONS = {
    "/": "Главная",
    "/accounts/": "Счета",
    "/envelopes/": "Конверты",
    "/transactions/": "Операции",
    "/planning/": "Планирование",
    "/analytics/": "Аналитика",
    "/settings/": "Настройки",
}


@pytest.mark.django_db
@pytest.mark.parametrize("path, title", SECTIONS.items())
def test_shell_requires_login_and_is_read_only(client, django_user_model, path, title):
    assert client.get(path).url == f"/login/?next={path}"
    client.force_login(django_user_model.objects.create_user(username="vera_example"))
    response = client.get(path)
    assert response.status_code == 200
    assert response.context["title"] == title
    assert "no-store" in response["Cache-Control"]
    assert client.post(path).status_code == 405


@pytest.fixture
def shell_owner(live_server, django_user_model):
    return django_user_model.objects.create_user(
        username="vera_example", password="Test-River-802!"
    )


@pytest.fixture
def home_page(live_server, request, shell_owner, client, settings):
    client.force_login(shell_owner)
    cookie_name = settings.SESSION_COOKIE_NAME
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(viewport={"width": 1366, "height": 768})
            page.context.add_cookies(
                [
                    {
                        "name": cookie_name,
                        "value": client.cookies[cookie_name].value,
                        "url": live_server.url + "/",
                    }
                ]
            )
            page.goto(live_server.url + "/")
            yield page
        finally:
            browser.close()


@pytest.fixture
def banner_accounts(shell_owner, theme):
    UserPreferences.objects.update_or_create(user=shell_owner, defaults={"theme": theme})
    for revision, (name, kind, amount, included) in enumerate(
        [
            ("Основной", "debit", 45000, True),
            ("Для покупок", "debit", 8000, True),
            ("Накопительный", "savings", 10000, True),
            ("Резерв", "savings", 1001100, False),
            ("Кошелёк", "cash", 12000, True),
        ]
    ):
        create_account(
            shell_owner,
            name=name,
            account_type=kind,
            opening_amount=amount,
            opening_date=date(2024, 1, 1),
            include_in_total=True,
            include_in_budget=included,
            icon_id="finance-wallet" if kind == "cash" else "finance-card",
            color_id=("18", "23", "17", "19", "42")[revision],
            creation_key=new_creation_key(),
            revision=revision,
        )


@pytest.mark.browser
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_account_banner_fits_viewport(banner_accounts, home_page, live_server, theme):
    page = home_page
    page.set_viewport_size({"width": 390, "height": 850})
    page.evaluate("document.fonts.ready")
    assert page.locator("[data-home-total]").evaluate(
        "node => node.offsetHeight < 1.5 * parseFloat(getComputedStyle(node).fontSize)"
    )
    page.goto(live_server.url + "/accounts/")
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    expect(page.locator(".metric b")).to_have_text(["1 076 100 ₽", "75 000 ₽"])
    page.evaluate("document.fonts.ready")
    artwork = page.locator(".banner img.art")
    assert artwork.get_attribute("src").endswith("/accounts/11-wallet.png")
    assert artwork.evaluate("image => image.naturalWidth > 0")
    for width in (320, 390, 565, 760, 761, 1024, 1140, 1279, 1280, 1440, 1920):
        page.set_viewport_size({"width": width, "height": 850})
        banner = page.locator(".banner").bounding_box()
        art = artwork.bounding_box()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert art["x"] >= 0
        hero = page.locator(".summary-banner").bounding_box()
        details = page.locator(".summary-details").bounding_box()
        if width > 860:
            assert hero["height"] == details["height"]
            assert hero["y"] == details["y"]
            assert details["x"] - (hero["x"] + hero["width"]) == 20
        else:
            assert details["y"] >= hero["y"] + hero["height"]
        assert page.locator(".metric b").evaluate_all(
            "nodes => nodes.every(node => node.scrollWidth <= node.clientWidth + 1)"
        )
        if width == 1440 and (folder := os.environ.get("HISTORY_SCREENSHOTS")):
            directory = Path(folder)
            directory.mkdir(parents=True, exist_ok=True)
            page.screenshot(
                path=directory / f"accounts-{theme}.png", full_page=True, animations="disabled"
            )
        if width >= 1440:
            assert 260 <= hero["height"] <= 280
            assert 240 <= art["height"] <= 270
        assert art["y"] >= banner["y"] - 40
        assert art["y"] + art["height"] <= page.locator(".account-actions").bounding_box()["y"] + 20
        total = page.locator(".summary-metric").bounding_box()
        assert total["x"] + total["width"] <= art["x"] + 1


@pytest.mark.browser
def test_desktop_shell(home_page):
    page = home_page
    nav = page.get_by_role("navigation", name="Основная навигация")
    expect(nav.get_by_role("link")).to_have_count(len(SECTIONS))
    expect(nav.get_by_role("link", name="Накопления")).to_have_count(0)
    expect(nav.get_by_role("button", name="Ещё")).to_be_hidden()
    for path, title in SECTIONS.items():
        expect(nav.get_by_role("link", name=title, exact=True)).to_have_attribute("href", path)
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    light = page.get_by_role("button", name="Светлая тема")
    dark = page.get_by_role("button", name="Тёмная тема")
    expect(light).to_have_attribute("aria-pressed", "true")
    dark.click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    expect(dark).to_have_attribute("aria-pressed", "true")
    light.click()
    expect(page.locator("html")).to_have_attribute("data-theme", "light")

    month = page.locator(".month output")
    initial = month.inner_text()
    page.get_by_role("button", name="Следующий месяц").click()
    expect(month).not_to_have_text(initial)
    page.get_by_role("button", name="Предыдущий месяц").click()
    expect(month).to_have_text(initial)

    notices = page.get_by_text("Уведомлений пока нет", exact=True)
    expect(notices).to_be_hidden()
    page.get_by_role("button", name="Уведомления").click()
    expect(notices).to_be_visible()
    page.keyboard.press("Escape")
    expect(notices).to_be_hidden()

    accounts = nav.get_by_role("link", name="Счета", exact=True)
    accounts.click()
    expect(accounts).to_have_attribute("aria-current", "page")
    expect(page.locator("h1")).to_have_text("Счета")


@pytest.mark.browser
@pytest.mark.parametrize("width", [320, 390])
def test_mobile_navigation(home_page, width):
    page = home_page
    page.set_viewport_size({"width": width, "height": 700})
    nav = page.get_by_role("navigation", name="Основная навигация")
    more = nav.get_by_role("button", name="Ещё")
    expect(nav.get_by_role("link")).to_have_count(4)
    more.press("Enter")
    expect(more).to_have_attribute("aria-expanded", "true")
    expect(nav.get_by_role("link")).to_have_count(len(SECTIONS))
    expect(nav.get_by_role("link", name="Накопления")).to_have_count(0)
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.keyboard.press("Escape")
    expect(more).to_be_focused()
    expect(more).to_have_attribute("aria-expanded", "false")
    more.click()
    nav.get_by_role("link", name="Настройки", exact=True).click()
    expect(page.locator("h1")).to_have_text("Настройки")
    expect(more).to_have_attribute("aria-expanded", "false")


@pytest.mark.browser
def test_warning_actions_have_room_for_focus(home_page, live_server):
    page = home_page
    for path in ("/", "/accounts/", "/transactions/", "/settings/", "/envelopes/"):
        page.goto(live_server.url + path)
        dialogs = page.locator("dialog.confirm, dialog:has(.confirm-actions)")
        assert dialogs.count()
        for dialog in dialogs.all():
            dialog.evaluate("d => d.showModal()")
            for theme in ("light", "dark"):
                page.locator("html").evaluate("(el,t) => el.dataset.theme=t", theme)
                for width in (320, 390, 1366):
                    page.set_viewport_size({"width": width, "height": 768})
                    assert dialog.evaluate("""d => {
                        const footer = d.querySelector('.modal-footer');
                        const buttons = [...footer.querySelectorAll('.btn')]
                            .filter(b => b.getClientRects().length);
                        buttons[0]?.focus();
                        const rects = buttons.map(b => b.getBoundingClientRect());
                        return footer.scrollWidth <= footer.clientWidth + 1 &&
                            rects.every((r,i) => !i || r.left - rects[i-1].right >= 15 ||
                                r.top - rects[i-1].bottom >= 15);
                    }"""), (path, dialog.get_attribute("id"), width, theme)
            dialog.evaluate("d => d.close()")


def check_card_styles(page, home):
    plain = ".card:not(.summary-banner, .settings-profile)"
    surface = ".card-surface:not(.history-list, .archive-list):visible"
    title = ["fontFamily", "fontWeight", "fontSize", "lineHeight", "color"]
    checks = {
        f".card:visible, {surface}": ["background", "border", "borderRadius", "boxShadow"],
        f"{plain}:visible, {surface}": ["padding"],
        f"{plain} h2:not(.history-day), .account-heading h2": title,
        ".summary-banner h2, .settings-profile h2": title,
        ".home-recent-title, .settings-budget-heading, .catalogue-title": ["background"],
    }
    for selector, properties in checks.items():
        styles = page.locator(selector).evaluate_all(
            """(nodes, keys) => nodes.map(node => {
                const style = getComputedStyle(node);
                return Object.fromEntries(keys.map(key => [key, style[key]]));
            })""",
            properties,
        )
        if selector not in home:
            home[selector] = styles[0]
        for style in styles:
            assert style == home[selector], (page.url, selector)


@pytest.mark.browser
@pytest.mark.parametrize("width", [320, 390, 860, 1024, 1366])
def test_shared_controls_in_every_section(home_page, live_server, width):
    page = home_page
    page.set_viewport_size({"width": width, "height": 768})
    expected_gap = 18 if width <= 860 else 32
    home_styles = {"dark": {}, "light": {}}
    settings_pair = (".settings-budget", "#income-catalogue")
    if width <= 860:
        settings_pair = (".settings-profile", ".settings-budget")
    elif width <= 1139:
        settings_pair = (".settings-budget", ".settings-profile")
    stacked_blocks = {
        "/settings/": settings_pair,
        "/accounts/": (".banner", ".account-heading"),
        "/transactions/": (".history-banner", "#history-form"),
    }
    for path in SECTIONS:
        page.goto(live_server.url + path)
        expect(page.locator("form.month output")).to_have_count(int(path in {"/", "/envelopes/"}))
        if path in stacked_blocks:
            page.evaluate("document.fonts.ready")
            top, bottom = (page.locator(css).bounding_box() for css in stacked_blocks[path])
            assert bottom["y"] - (top["y"] + top["height"]) == expected_gap, path
        if path == "/settings/" and width > 1139:
            profile = page.locator(".settings-profile").bounding_box()
            budget = page.locator(".settings-budget").bounding_box()
            assert profile["x"] - (budget["x"] + budget["width"]) == 20
        selector = page.get_by_role("group", name="Тема оформления")
        for theme, label in (("dark", "Тёмная тема"), ("light", "Светлая тема")):
            selector.get_by_role("button", name=label).click()
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            if path == "/" or path in stacked_blocks:
                check_card_styles(page, home_styles[theme])
        page.get_by_role("button", name="Уведомления").click()
        expect(page.locator("#notices")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("#notices")).to_be_hidden()


@pytest.mark.browser
def test_month_waits_for_pending_theme_write(home_page):
    page = home_page
    pending = []
    page.route("**/preferences/theme/", pending.append, times=1)
    month = page.locator(".month output")
    initial = month.inner_text()
    with page.expect_request("**/preferences/theme/"):
        page.get_by_role("button", name="Тёмная тема").click()
    page.get_by_role("button", name="Следующий месяц").click()
    expect(month).to_have_text(initial)
    pending[0].continue_()
    expect(month).not_to_have_text(initial)
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")


@pytest.mark.browser
def test_theme_survives_navigation_and_another_device(home_page, live_server):
    page = home_page

    def sign_in(device):
        device.goto(live_server.url + "/login/")
        device.get_by_label("Логин", exact=True).fill("vera_example")
        device.get_by_label("Пароль", exact=True).fill("Test-River-802!")
        device.get_by_role("button", name="Войти").click()
        expect(device.locator("h1")).to_have_text("Главная")

    page.get_by_role("link", name="Счета", exact=True).click()
    page.get_by_role("button", name="Тёмная тема").click()
    page.get_by_role("link", name="Операции", exact=True).click()
    expect(page.locator("h1")).to_have_text("Операции")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    phone = page.context.browser.new_page(viewport={"width": 390, "height": 844})
    sign_in(phone)
    expect(phone.get_by_role("button", name="Тёмная тема")).to_have_attribute(
        "aria-pressed", "true"
    )
    phone.goto(live_server.url + "/settings/")
    phone.get_by_role("button", name="Выйти").click()
    expect(phone.get_by_role("button", name="Войти")).to_be_visible()
    sign_in(phone)
    expect(phone.locator("html")).to_have_attribute("data-theme", "dark")


@pytest.mark.browser
def test_theme_failure_restores_previous_choice_and_allows_retry(home_page):
    page = home_page
    endpoint = "**/preferences/theme/"
    page.route(endpoint, lambda route: route.fulfill(status=500), times=1)
    dark = page.get_by_role("button", name="Тёмная тема")
    dark.click()
    expect(page.get_by_role("alert")).to_be_visible()
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    expect(dark).to_have_attribute("aria-pressed", "false")
    with page.expect_response(endpoint) as response:
        dark.click()
    assert response.value.status == 204
    expect(page.get_by_role("alert")).to_be_hidden()
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")


@pytest.mark.browser
def test_password_form_uses_saved_theme(home_page, live_server):
    page = home_page
    page.goto(live_server.url + "/settings/")
    page.get_by_role("button", name="Тёмная тема").click()
    page.get_by_role("link", name="Изменить пароль").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.get_by_label("Текущий пароль", exact=True).fill("wrong-password")
    page.get_by_label("Новый пароль", exact=True).fill("New-River-742!")
    page.get_by_label("Повторите новый пароль", exact=True).fill("New-River-742!")
    page.get_by_role("button", name="Сохранить пароль").click()
    expect(page.get_by_label("Текущий пароль", exact=True)).to_have_attribute(
        "aria-invalid", "true"
    )
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")


@pytest.mark.browser
def test_mobile_password_dialog_dismissal(home_page, live_server):
    page = home_page
    page.set_viewport_size({"width": 320, "height": 480})
    page.goto(live_server.url + "/settings/")
    trigger = page.get_by_role("link", name="Изменить пароль")
    modal = page.get_by_role("dialog", name="Смена пароля")
    trigger.click()
    expect(modal).to_be_visible()
    current = modal.get_by_label("Текущий пароль", exact=True)
    expect(current).to_be_focused()
    expect(modal.get_by_role("button", name="Сохранить пароль")).to_be_in_viewport()
    assert modal.evaluate("el => el.scrollWidth <= el.clientWidth")
    page.mouse.click(2, 2)
    expect(modal).to_be_hidden()
    expect(trigger).to_be_focused()
    trigger.click()
    current.fill("draft")
    page.keyboard.press("Escape")
    confirm = page.locator("#discard-dialog")
    expect(confirm).to_be_visible()
    confirm.get_by_role("button", name="Отмена").click()
    expect(current).to_have_value("draft")
    modal.get_by_role("button", name="Закрыть").click()
    confirm.get_by_role("button", name="Не сохранять").click()
    expect(modal).to_be_hidden()
    trigger.click()
    expect(current).to_have_value("")
    modal.get_by_role("button", name="Отмена").click()
    expect(modal).to_be_hidden()


@pytest.mark.browser
def test_discard_confirmation_can_reopen_before_previous_close_event(home_page, live_server):
    page = home_page
    page.goto(live_server.url + "/settings/")
    page.get_by_role("link", name="Изменить пароль").click()
    modal = page.locator("#password-dialog")
    field = modal.get_by_label("Текущий пароль", exact=True)
    field.fill("draft")
    confirm = page.locator("#discard-dialog")

    # Reopen the confirmation in the same task as the first dismissal.
    # Await the first close event before interacting with the second confirmation.
    modal.evaluate("""dialog => {
        const discard = document.getElementById('discard-dialog');
        const requestDismiss = () => dialog.dispatchEvent(new Event('cancel', {cancelable: true}));
        requestDismiss();
        discard.addEventListener('close', () => discard.dataset.firstClose = 'complete', {once: true});
        discard.querySelector('[value=cancel]').click();
        requestDismiss();
    }""")

    expect(confirm).to_have_attribute("data-first-close", "complete")
    expect(confirm).to_be_visible()
    expect(field).to_have_value("draft")
    confirm.locator("[value=confirm]").press("Enter")
    expect(modal).to_be_hidden()


@pytest.mark.browser
def test_password_dialog_failure_retry_and_success(home_page, live_server):
    page = home_page
    page.goto(live_server.url + "/settings/")
    page.get_by_role("link", name="Изменить пароль").click()
    modal = page.locator("#password-dialog")
    old = modal.get_by_label("Текущий пароль", exact=True)
    new = modal.get_by_label("Новый пароль", exact=True)
    repeat = modal.get_by_label("Повторите новый пароль", exact=True)
    old.fill("Test-River-802!")
    new.fill("New-River-742!")
    repeat.fill("New-River-742!")
    save = modal.locator('button[type="submit"]')
    expect(save).to_have_accessible_name("Сохранить пароль")

    def fail_save(route):
        expect(save).to_be_disabled()
        expect(save).to_have_accessible_name("Сохранение…")
        route.fulfill(status=500)

    page.route("**/password/change/", fail_save, times=1)
    save.click()
    expect(modal.get_by_role("alert")).to_be_visible()
    expect(old).to_have_value("Test-River-802!")
    expect(new).to_have_value("New-River-742!")
    expect(repeat).to_have_value("New-River-742!")
    expect(save).to_have_accessible_name("Повторить")
    save.click()
    expect(modal).to_be_hidden()
    toast = page.locator(".toast")
    expect(toast.get_by_role("status")).to_have_text("Пароль изменён.")
    expect(toast).to_be_visible()
    expect(toast).to_be_hidden(timeout=5000)
