from datetime import date, time
from urllib.parse import urljoin

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from categories.services import create_category
from categories.sources import create_income_source
from shared.icons import ICONS_BY_ID
from transactions.services import new_submission_key, post_expense


def seed_source(owner):
    create_income_source(owner, revision=0, name="Оклад", icon_id="finance-wallet", color_id="18")


def seed_editors(owner):
    account = create_account(
        owner,
        revision=0,
        name="Карта",
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=500,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
    )
    category = create_category(
        owner,
        revision=1,
        name="Продукты",
        icon_id="food-apple",
        color_id="18",
        spending_type=SpendingType.EVERYDAY,
    )
    create_income_source(
        owner, revision=2, name="Зарплата", icon_id="finance-wallet", color_id="18"
    )
    # A purchase hides the opening correction and adds a deletion hint to the category footer.
    post_expense(
        owner,
        revision=3,
        account_id=account.pk,
        category_id=category.pk,
        amount=100,
        effective_date=date(2024, 1, 2),
        effective_time=time(12),
        submission_key=new_submission_key(),
    )
    # Include the inheritance count when comparing the edit and create layouts.
    create_category(owner, revision=4, name="Рынки", icon_id="food-cart", parent_id=category.pk)


@pytest.fixture
def source_page(live_server, request, client, settings):
    owner = create_user("source_browser_example")
    if hasattr(request, "param"):
        request.param(owner)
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


def desktop_editor_layout(page, action):
    page.get_by_role("button", name=action, exact=True).click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    page.evaluate("document.fonts.ready")
    frame = dialog.bounding_box()
    name = dialog.locator("[name=name]").bounding_box()
    icon = dialog.locator(".icon-trigger").bounding_box()
    palette = dialog.locator(".palette").bounding_box()
    preview = dialog.locator(".live-preview .card-surface").bounding_box()
    footer = dialog.locator(".modal-footer").bounding_box()
    assert frame["width"] == pytest.approx(min(930, page.viewport_size["width"] * 0.96), abs=1)
    assert name["y"] == pytest.approx(icon["y"], abs=1)
    assert name["x"] + name["width"] < icon["x"]
    assert name["width"] == pytest.approx(icon["width"], abs=1)
    assert palette["x"] == pytest.approx(icon["x"], abs=1)
    assert palette["width"] == pytest.approx(icon["width"], abs=1)
    assert preview["x"] == pytest.approx(name["x"], abs=1)
    assert preview["width"] == pytest.approx(name["width"], abs=1)
    assert preview["height"] == 70
    assert footer["y"] - preview["y"] - preview["height"] == pytest.approx(12, abs=1)
    if dialog.locator("#source-schedule").count():
        schedule = dialog.locator("#source-schedule").bounding_box()
        assert schedule["x"] == pytest.approx(name["x"], abs=1)
        assert schedule["width"] == pytest.approx(name["width"], abs=1)
        assert name["y"] + name["height"] < schedule["y"] < preview["y"] - schedule["height"]
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    return {
        "left": name["x"] - frame["x"],
        "right": icon["x"] - frame["x"],
        "column_width": name["width"],
        "icon_top": icon["y"] - frame["y"],
        "palette_top": palette["y"] - frame["y"],
        "preview_top": preview["y"] - frame["y"],
    }


@pytest.mark.browser
@pytest.mark.parametrize("width", [1440, 761])
@pytest.mark.parametrize("source_page", [seed_editors], indirect=True)
def test_desktop_account_category_and_source_forms_match(source_page, width):
    page = source_page
    page.set_viewport_size({"width": width, "height": 900})
    reference = desktop_editor_layout(page, "Добавить категорию")
    for action in (
        "Редактировать категорию «Продукты»",
        "Добавить источник",
        "Редактировать источник «Зарплата»",
    ):
        assert desktop_editor_layout(page, action) == pytest.approx(reference, abs=1), action
    page.goto(urljoin(page.url, reverse("accounts")))
    for action in ("Создать счёт", "Редактировать счёт «Карта»"):
        assert desktop_editor_layout(page, action) == pytest.approx(reference, abs=1), action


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
def test_mobile_source_preview_stays_visible(source_page):
    page = source_page
    page.set_viewport_size({"width": 320, "height": 568})
    page.get_by_role("button", name="Тёмная тема").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    dialog = open_creation(page, empty=True)
    name = dialog.locator("[name=name]")
    name.fill("Премия")
    name_top = name.bounding_box()["y"]
    card = dialog.locator(".category-preview-row")
    icon = card.locator("[data-preview-icon]")
    header = dialog.locator(".modal-header").bounding_box()
    top = header["y"] + header["height"] + 12
    assert card.bounding_box()["y"] == pytest.approx(top, abs=1)
    expect(card.locator("[data-preview-name]")).to_have_text("Премия")

    dialog.locator("[name=color_id]").last.check()
    assert name.bounding_box()["y"] < name_top
    assert dialog.locator(".palette").evaluate("el => el.scrollTop > 0")
    swatch = dialog.locator("input:checked + .swatch-color")
    color = swatch.evaluate("el => getComputedStyle(el).backgroundColor")
    assert color in gradient(icon)
    expect(icon.locator("[data-preview-placeholder]")).to_be_visible()
    expect(card).to_be_in_viewport(ratio=0.99)
    assert card.bounding_box()["y"] == pytest.approx(top, abs=1)

    select_icon(dialog, "finance-wallet")
    expect(icon.locator("svg")).to_be_visible()
    expect(icon.locator("path")).to_have_attribute("d", ICONS_BY_ID["finance-wallet"]["path"])
    assert color in gradient(icon)
    expect(card).to_be_in_viewport(ratio=0.99)
    assert card.bounding_box()["y"] == pytest.approx(top, abs=1)


@pytest.mark.browser
@pytest.mark.parametrize("source_page", [seed_source], indirect=True)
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
