from urllib.parse import urljoin

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from categories.sources import create_income_source
from shared.icons import ICONS_BY_ID


@pytest.fixture
def source_page(live_server, request, client, settings):
    owner = create_user("source_browser_example")
    if getattr(request, "param", False):
        create_income_source(
            owner, revision=0, name="Оклад", icon_id="finance-wallet", color_id="18"
        )
    client.force_login(owner)
    key = settings.SESSION_COOKIE_NAME
    cookie = {"name": key, "value": client.cookies[key].value, "url": live_server.url + "/"}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 1010})
            page.context.add_cookies([cookie])
            page.goto(live_server.url + reverse("settings"))
            yield page
        finally:
            browser.close()


def open_creation(page, *, empty=False):
    label = "Создать источник" if empty else "Добавить источник"
    trigger = page.get_by_role("button", name=label, exact=True)
    expect(trigger).to_be_enabled()
    trigger.click()
    dialog = page.locator("#source-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role("heading", name="Создать источник дохода")).to_be_visible()
    return dialog


def open_edit(page, name):
    page.get_by_role("button", name=f"Редактировать источник «{name}»", exact=True).click()
    dialog = page.locator("#source-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role("heading", name="Редактировать источник дохода")).to_be_visible()
    expect(dialog.locator("[name=name]")).to_have_value(name)
    return dialog


def select_icon(dialog, key):
    dialog.locator(".icon-trigger").click()
    dialog.locator(f'[data-icon="{key}"]').click()
    dialog.locator(".icon-apply").click()
    expect(dialog.locator("[name=icon_id]")).to_have_value(key)


def select_color(dialog, key):
    radio = dialog.locator(f'[name="color_id"][value="{key}"]')
    radio.check()
    expect(radio).to_be_checked()


def fill_source(dialog, name, *, icon="finance-wallet", color="18"):
    dialog.locator("[name=name]").fill(name)
    select_icon(dialog, icon)
    select_color(dialog, color)


def submit(page, dialog, status):
    control = dialog.locator('button[type="submit"]')
    expect(control).to_be_enabled()
    with page.expect_response(
        lambda response: "/settings/sources/" in response.url and response.request.method == "POST"
    ) as result:
        control.click()
    assert result.value.status == status
    return result.value


def api_draft(page, url_name, *args):
    response = page.request.get(urljoin(page.url, reverse(url_name, args=args)))
    assert response.status == 200
    return response.json()


def gradient(locator):
    return locator.evaluate("node => getComputedStyle(node).backgroundImage")


@pytest.mark.browser
def test_source_create_rename_style_edit_discard_and_category_independence(source_page):
    page = source_page
    dialog = open_creation(page, empty=True)
    expect(dialog.locator("[name=name]")).to_have_value("")
    expect(dialog.locator("[name=icon_id]")).to_have_value("")
    expect(dialog.locator("[name=color_id]:checked")).to_have_count(0)
    page.set_viewport_size({"width": 390, "height": 844})
    palette = dialog.locator(".palette")
    palette.evaluate("node => { node.scrollTop = node.scrollHeight; }")
    assert palette.evaluate("node => node.scrollTop > 0")
    dialog.get_by_role("button", name="Отмена", exact=True).click()
    expect(dialog).to_be_hidden()
    dialog = open_creation(page, empty=True)
    assert dialog.locator(".palette").evaluate("node => node.scrollTop") == 0
    page.set_viewport_size({"width": 1440, "height": 1010})
    expect(dialog.locator("[data-preview-placeholder]")).to_be_visible()
    expect(dialog.locator("#source-schedule")).to_be_disabled()
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    expect(page.locator("#source-form [name=name]")).not_to_have_attribute("id", "id_name")
    assert page.evaluate("""() => {
      const ids = [...document.querySelectorAll('[id]')].map(element => element.id);
      return new Set(ids).size === ids.length;
    }""")

    dialog.locator("[name=name]").fill("Зарплата")
    select_icon(dialog, "finance-wallet")
    expect(dialog.locator("[data-preview-placeholder]")).to_be_visible()
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    select_color(dialog, "18")
    expect(dialog.locator("[data-preview-placeholder]")).to_be_hidden()
    expect(dialog.locator("[data-preview-name]")).to_have_text("Зарплата")
    preview_color = gradient(dialog.locator("[data-preview-icon]"))
    submit(page, dialog, 201)
    row = page.locator("#income-catalogue .income-row").filter(has_text="Зарплата")
    expect(row).to_be_visible()
    assert gradient(row.locator(".catalogue-icon")) == preview_color
    expect(row.locator(".catalogue-icon path")).to_have_attribute(
        "d", ICONS_BY_ID["finance-wallet"]["path"]
    )

    page.get_by_role("button", name="Тёмная тема").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    dark_color = gradient(row.locator(".catalogue-icon"))
    assert dark_color != preview_color

    dialog = open_edit(page, "Зарплата")
    expect(dialog.locator("[name=icon_id]")).to_have_value("finance-wallet")
    expect(dialog.locator("[name=color_id]:checked")).to_have_value("18")
    assert gradient(dialog.locator("[data-preview-icon]")) == dark_color
    dialog.locator("[name=name]").fill("Оклад основной")
    assert gradient(dialog.locator("[data-preview-icon]")) == dark_color
    expect(dialog.locator("[name=icon_id]")).to_have_value("finance-wallet")
    submit(page, dialog, 200)
    row = page.locator("#income-catalogue .income-row").filter(has_text="Оклад основной")
    expect(row).to_be_visible()
    result = api_draft(page, "source_edit", row.get_attribute("data-source-id"))["source"]
    assert (result["name"], result["icon_id"], result["color_id"]) == (
        "Оклад основной",
        "finance-wallet",
        "18",
    )

    dialog = open_edit(page, "Оклад основной")
    dialog.locator("[name=name]").fill("Черновик")
    select_icon(dialog, "home-house")
    select_color(dialog, "01")
    page.keyboard.press("Escape")
    discard = page.locator("#discard-dialog")
    expect(discard).to_be_visible()
    discard.locator("[value=confirm]").click()
    expect(dialog).to_be_hidden()
    dialog = open_edit(page, "Оклад основной")
    expect(dialog.locator("[name=icon_id]")).to_have_value("finance-wallet")
    expect(dialog.locator("[name=color_id]:checked")).to_have_value("18")
    select_icon(dialog, "home-house")
    select_color(dialog, "01")
    new_color = gradient(dialog.locator("[data-preview-icon]"))
    assert new_color != dark_color
    submit(page, dialog, 200)
    expect(row).to_be_visible()
    assert gradient(row.locator(".catalogue-icon")) == new_color
    expect(row.locator(".catalogue-icon path")).to_have_attribute(
        "d", ICONS_BY_ID["home-house"]["path"]
    )

    category_trigger = page.get_by_role("button", name="Создать категорию", exact=True)
    category_trigger.click()
    category = page.locator("#category-dialog")
    expect(category).to_be_visible()
    expect(category.locator("[name=name]")).to_have_value("")
    expect(category.locator("[name=icon_id]")).to_have_value("")
    expect(category.locator("[name=color_id]:checked")).to_have_count(0)
    category.locator("[name=name]").fill("Категория-черновик")
    page.keyboard.press("Escape")
    expect(discard).to_be_visible()
    discard.locator("[value=confirm]").click()
    expect(category).to_be_hidden()
    dialog = open_creation(page)
    expect(dialog.locator("[name=name]")).to_have_value("")
    expect(dialog.locator("[name=icon_id]")).to_have_value("")
    expect(dialog.locator("[name=color_id]:checked")).to_have_count(0)


@pytest.mark.browser
@pytest.mark.parametrize("source_page", [True], indirect=True)
def test_source_duplicate_and_stale_draft_preserve_fields_on_mobile(source_page):
    page = source_page
    page.set_viewport_size({"width": 390, "height": 844})
    dialog = open_creation(page)
    fill_source(dialog, "  ОКЛАД  ")
    original_revision = dialog.locator("[name=revision]").input_value()
    submit(page, dialog, 422)
    name = dialog.locator("[name=name]")
    expect(name).to_have_attribute("aria-invalid", "true")
    expect(name).to_have_value("  ОКЛАД  ")
    expect(dialog.locator("[name=color_id]:checked")).to_have_value("18")
    expect(dialog.locator("[name=icon_id]")).to_have_value("finance-wallet")
    name.fill("  бЕз   ИСТОЧНИКА ")
    submit(page, dialog, 422)
    expect(name).to_have_attribute("aria-invalid", "true")
    expect(name).to_have_value("  бЕз   ИСТОЧНИКА ")
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    name.fill("Новая выплата")
    expect(dialog.locator('button[type="submit"]')).to_be_enabled()

    for width in (320, 390):
        page.set_viewport_size({"width": width, "height": 844})
        assert dialog.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
        expect(dialog.locator('button[type="submit"]')).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    # Category and income source services share the same budget revision.
    concurrent = page.request.post(
        urljoin(page.url, reverse("category_create")),
        headers={"X-CSRFToken": dialog.locator("[name=csrfmiddlewaretoken]").input_value()},
        form={
            "revision": original_revision,
            "kind": "root",
            "name": "Другая категория",
            "icon_id": "home-house",
            "color_id": "01",
            "spending_type": "required",
        },
    )
    assert concurrent.status == 201
    submit(page, dialog, 409)
    expect(dialog).to_be_visible()
    expect(name).to_have_value("Новая выплата")
    expect(dialog.locator("[name=revision]")).to_have_value(original_revision)
    expect(dialog.locator("[role=alert]:visible").first).to_be_visible()
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    assert int(api_draft(page, "source_create")["revision"]) == int(original_revision) + 1
    expect(page.locator("#income-catalogue .income-row")).to_have_count(1)


@pytest.mark.browser
def test_uncertain_source_create_response_does_not_repeat_write(source_page):
    page = source_page
    dialog = open_creation(page, empty=True)
    fill_source(dialog, "Премия")
    original_revision = dialog.locator("[name=revision]").input_value()
    received = []

    def lost_response(route):
        if route.request.method != "POST":
            route.continue_()
            return
        result = route.fetch()
        received.append(result.status)
        route.abort("failed")

    page.route("**/settings/sources/create/", lost_response)
    dialog.locator('button[type="submit"]').click()
    expect(dialog.locator("[role=alert]:visible").first).to_be_visible()
    expect(dialog.locator("[name=name]")).to_have_value("Премия")
    expect(dialog.locator("[name=revision]")).to_have_value(original_revision)
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    assert received == [201]
    page.unroute("**/settings/sources/create/", lost_response)
    assert int(api_draft(page, "source_create")["revision"]) == int(original_revision) + 1
    page.reload()
    expect(page.locator("#income-catalogue .income-row")).to_have_count(1)
    expect(page.locator("#income-catalogue .income-row")).to_contain_text("Премия")
