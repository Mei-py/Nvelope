from urllib.parse import urljoin

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from categories.models import SpendingType
from categories.services import create_category
from shared.icons import ICONS_BY_ID


@pytest.fixture
def category_page(live_server, request, client, settings):
    owner = create_user("category_browser_example")
    if getattr(request, "param", False):
        create_category(
            owner,
            revision=0,
            name="Дом",
            icon_id="home-house",
            color_id="18",
            spending_type=SpendingType.EVERYDAY,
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
            yield page, owner
        finally:
            browser.close()


def open_creation(page, *, empty=False):
    label = "Создать категорию" if empty else "Добавить категорию"
    trigger = page.get_by_role("button", name=label, exact=True)
    expect(trigger).to_be_enabled()
    trigger.click()
    dialog = page.locator("#category-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role("heading", name="Создать категорию")).to_be_visible()
    expect(dialog.locator("[name=kind]")).to_have_value("root")
    return dialog


def open_edit(page, name, *, child=False):
    label = ("Редактировать подкатегорию" if child else "Редактировать категорию") + f" «{name}»"
    page.get_by_role("button", name=label, exact=True).click()
    dialog = page.locator("#category-dialog")
    expect(dialog).to_be_visible()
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


def fill_root(dialog, name, *, color="18"):
    dialog.locator("[name=name]").fill(name)
    dialog.locator("[name=spending_type]").select_option(SpendingType.EVERYDAY)
    select_icon(dialog, "home-house")
    select_color(dialog, color)


def submit(page, dialog, status):
    control = dialog.locator('button[type="submit"]')
    expect(control).to_be_enabled()
    with page.expect_response(
        lambda response: (
            "/settings/categories/" in response.url and response.request.method == "POST"
        )
    ) as result:
        control.click()
    assert result.value.status == status
    return result.value


def api_draft(page, url_name, *args):
    response = page.request.get(urljoin(page.url, reverse(url_name, args=args)))
    assert response.status == 200
    return response.json()


@pytest.mark.browser
def test_create_edit_and_cancel_category_and_child_in_browser(category_page):
    page, _ = category_page
    dialog = open_creation(page, empty=True)
    expect(dialog.locator("#category-parent-hint")).to_be_visible()
    assert dialog.locator("[name=name]").bounding_box()["y"] == pytest.approx(
        dialog.locator(".icon-trigger").bounding_box()["y"], abs=1
    )
    expect(dialog.locator("[name=name]")).to_have_value("")
    expect(dialog.locator("[name=spending_type]")).to_have_value("")
    expect(dialog.locator("[name=icon_id]")).to_have_value("")
    expect(dialog.locator("[name=color_id]:checked")).to_have_count(0)
    expect(dialog.locator("[data-preview-placeholder]")).to_be_visible()
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    dialog.locator("[name=name]").fill("Питание")
    dialog.locator("[name=spending_type]").select_option(SpendingType.EVERYDAY)
    select_icon(dialog, "home-house")
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    expect(dialog.locator("[data-preview-placeholder]")).to_be_visible()
    select_color(dialog, "18")
    expect(dialog.locator("[data-category-preview]")).to_contain_text("Питание")
    expect(dialog.locator("[data-preview-placeholder]")).to_be_hidden()
    preview_gradient = dialog.locator("[data-preview-icon]").evaluate(
        "node => getComputedStyle(node).backgroundImage"
    )
    submit(page, dialog, 201)

    expense = page.locator("#expense-catalogue")
    parent = expense.locator(".category-root").filter(has_text="Питание")
    expect(parent).to_be_visible()
    parent_icon = parent.locator(".catalogue-icon")
    light_gradient = parent_icon.evaluate("node => getComputedStyle(node).backgroundImage")
    assert light_gradient == preview_gradient

    dialog = open_creation(page)
    dialog.locator("[data-kind=child]").click()
    expect(dialog.get_by_role("heading", name="Создать подкатегорию")).to_be_visible()
    expect(dialog.locator("[name=parent_id]")).to_have_value("")
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    dialog.locator("[name=parent_id]").select_option(label="Питание")
    expect(dialog.locator("[name=color_id]").first).to_be_disabled()
    expect(dialog.locator("[name=spending_type]")).to_be_disabled()
    expect(dialog.locator("[data-inherited-type]")).to_have_text("Повседневные")
    expect(dialog.locator("[data-preview-placeholder]")).to_be_visible()
    dialog.locator("[name=name]").fill("Продукты")
    select_icon(dialog, "finance-card")
    expect(dialog.locator("[data-category-preview]")).to_contain_text("Продукты")
    assert (
        dialog.locator("[data-preview-icon]").evaluate(
            "node => getComputedStyle(node).backgroundImage"
        )
        == light_gradient
    )
    submit(page, dialog, 201)
    child = expense.locator(".category-child").filter(has_text="Продукты")
    expect(child).to_be_visible()
    child_icon = child.locator(".catalogue-icon")
    assert child_icon.evaluate("node => getComputedStyle(node).backgroundImage") == light_gradient
    expect(child_icon.locator("path")).to_have_attribute("d", ICONS_BY_ID["finance-card"]["path"])

    page.get_by_role("button", name="Тёмная тема").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    dark_gradient = parent_icon.evaluate("node => getComputedStyle(node).backgroundImage")
    assert dark_gradient != light_gradient
    assert child_icon.evaluate("node => getComputedStyle(node).backgroundImage") == dark_gradient

    dialog = open_edit(page, "Питание")
    expect(dialog.locator("[name=color_id]:checked")).to_have_value("18")
    expect(dialog.locator("[name=spending_type]")).to_have_value(SpendingType.EVERYDAY)
    select_color(dialog, "01")
    dialog.locator("[name=spending_type]").select_option(SpendingType.REQUIRED)
    submit(page, dialog, 200)
    expect(parent).to_contain_text("Обязательные")
    new_gradient = parent_icon.evaluate("node => getComputedStyle(node).backgroundImage")
    assert new_gradient != dark_gradient
    assert child_icon.evaluate("node => getComputedStyle(node).backgroundImage") == new_gradient

    dialog = open_edit(page, "Продукты", child=True)
    expect(dialog.locator("[name=parent_id]")).to_be_disabled()
    expect(dialog.locator("[name=spending_type]")).to_be_disabled()
    expect(dialog.locator("[data-inherited-type]")).to_have_text("Обязательные")
    dialog.locator("[name=name]").fill("Черновик")
    select_icon(dialog, "finance-wallet")
    page.keyboard.press("Escape")
    discard = page.locator("#discard-dialog")
    expect(discard).to_be_visible()
    discard.locator("[value=confirm]").click()
    expect(dialog).to_be_hidden()
    expect(child).to_be_visible()

    dialog = open_edit(page, "Продукты", child=True)
    expect(dialog.locator("[name=icon_id]")).to_have_value("finance-card")
    dialog.locator("[name=name]").fill("Покупки")
    select_icon(dialog, "finance-wallet")
    submit(page, dialog, 200)
    edited = expense.locator(".category-child")
    expect(edited).to_contain_text("Покупки")
    result = api_draft(page, "category_edit", edited.get_attribute("data-category-id"))
    entry = result["category"]
    assert (entry["name"], entry["icon_id"]) == ("Покупки", "finance-wallet")
    assert entry["color_id"] is None and entry["spending_type"] is None
    assert result["parents"][0]["color_id"] == "01"
    assert result["parents"][0]["spending_type"] == SpendingType.REQUIRED


@pytest.mark.browser
@pytest.mark.parametrize("width, height, theme", [(390, 844, "light"), (320, 568, "dark")])
def test_mobile_category_icon_picker_fits_dialog(category_page, width, height, theme):
    page, _ = category_page
    page.set_viewport_size({"width": width, "height": height})
    page.locator(f'[data-choice="{theme}"]').click()
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    editor = open_creation(page, empty=True)
    icon = editor.locator("[data-preview-icon]").bounding_box()
    mark = editor.locator("[data-preview-placeholder]").bounding_box()
    for axis, size in (("x", "width"), ("y", "height")):
        assert mark[axis] + mark[size] / 2 == pytest.approx(icon[axis] + icon[size] / 2, abs=1)
    trigger = editor.locator(".icon-trigger")
    trigger.click()
    picker = editor.locator(".icon-picker dialog")
    group = picker.get_by_role("combobox", name="Группа иконок")
    expect(group).to_be_visible()
    for prop in ("border", "borderRadius", "boxShadow", "backgroundColor"):
        assert picker.evaluate("(el, key) => getComputedStyle(el)[key]", prop) == editor.evaluate(
            "(el, key) => getComputedStyle(el)[key]", prop
        )
    for element in (picker, group, picker.locator(".icon-list")):
        assert element.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    frame = picker.bounding_box()
    box = group.bounding_box()
    assert box["height"] == 44
    left = box["x"] - frame["x"]
    right = frame["x"] + frame["width"] - box["x"] - box["width"]
    assert left > 0 and right == pytest.approx(left, abs=1)
    if group.evaluate("el => getComputedStyle(el).appearance === 'base-select'"):
        group.click(position={"x": box["width"] - 16, "y": box["height"] / 2})
        expect(picker.locator("select:open")).to_have_count(1)
        group.locator("option", has_text="Еда и напитки").click()
    else:
        group.select_option(label="Еда и напитки")
    fruit = picker.locator('[data-icon="food-apple"]')
    expect(fruit).to_be_in_viewport()
    fruit.click()
    apply = picker.locator(".icon-apply")
    expect(apply).to_be_in_viewport(ratio=0.99)
    apply.click()
    expect(trigger).to_be_focused()
    expect(editor.locator("[name=icon_id]")).to_have_value("food-apple")


@pytest.mark.browser
@pytest.mark.parametrize("width", [320, 390])
def test_mobile_category_preview_stays_visible(category_page, width):
    page, _ = category_page
    page.set_viewport_size({"width": width, "height": 568})
    dialog = open_creation(page, empty=True)
    name = dialog.locator("[name=name]")
    name.fill("Продукты")
    name_top = name.bounding_box()["y"]
    card = dialog.locator(".category-preview-row")
    header = dialog.locator(".modal-header").bounding_box()
    top = header["y"] + header["height"] + 12
    assert card.bounding_box()["y"] == pytest.approx(top, abs=1)
    expect(card.locator("[data-preview-name]")).to_have_text("Продукты")

    select_icon(dialog, "food-apple")
    icon = card.locator("[data-preview-icon]")
    expect(icon.locator("svg")).to_be_visible()
    expect(icon.locator("path")).to_have_attribute("d", ICONS_BY_ID["food-apple"]["path"])
    expect(card).to_be_in_viewport(ratio=0.99)
    assert card.bounding_box()["y"] == pytest.approx(top, abs=1)

    dialog.locator("[name=color_id]").last.check()
    assert name.bounding_box()["y"] < name_top
    assert dialog.locator(".palette").evaluate("el => el.scrollTop > 0")
    swatch = dialog.locator("input:checked + .swatch-color")
    color = swatch.evaluate("el => getComputedStyle(el).backgroundColor")
    assert color in icon.evaluate("el => getComputedStyle(el).backgroundImage")
    expect(card).to_be_in_viewport(ratio=0.99)
    box = card.bounding_box()
    assert box["y"] == pytest.approx(top, abs=1)
    assert box["y"] + box["height"] <= swatch.bounding_box()["y"]


@pytest.mark.browser
@pytest.mark.parametrize("category_page", [True], indirect=True)
def test_duplicate_and_stale_draft_preserve_fields_on_mobile(category_page):
    page, _ = category_page
    page.set_viewport_size({"width": 390, "height": 844})
    dialog = open_creation(page)
    fill_root(dialog, "  ДОМ  ")
    original_revision = dialog.locator("[name=revision]").input_value()
    submit(page, dialog, 422)
    name = dialog.locator("[name=name]")
    expect(name).to_have_attribute("aria-invalid", "true")
    expect(name).to_have_value("  ДОМ  ")
    expect(dialog.locator("[name=color_id]:checked")).to_have_value("18")
    expect(dialog.locator("[name=icon_id]")).to_have_value("home-house")
    name.fill("Обучение")
    expect(dialog.locator('button[type="submit"]')).to_be_enabled()

    for width in (320, 390):
        page.set_viewport_size({"width": width, "height": 844})
        assert dialog.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
        expect(dialog.locator('button[type="submit"]')).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    concurrent = page.request.post(
        urljoin(page.url, reverse("category_create")),
        headers={"X-CSRFToken": dialog.locator("[name=csrfmiddlewaretoken]").input_value()},
        form={
            "kind": "root",
            "revision": original_revision,
            "name": "Другая категория",
            "icon_id": "home-house",
            "color_id": "01",
            "spending_type": SpendingType.REQUIRED,
        },
    )
    assert concurrent.status == 201
    submit(page, dialog, 409)
    expect(dialog).to_be_visible()
    expect(name).to_have_value("Обучение")
    expect(dialog.locator("[name=revision]")).to_have_value(original_revision)
    expect(dialog.locator("[role=alert]:visible").first).to_be_visible()
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    assert {item["name"] for item in api_draft(page, "category_create")["parents"]} == {
        "Дом",
        "Другая категория",
    }


@pytest.mark.browser
def test_uncertain_create_response_does_not_repeat_write(category_page):
    page, _ = category_page
    dialog = open_creation(page, empty=True)
    fill_root(dialog, "Транспорт")
    original_revision = dialog.locator("[name=revision]").input_value()
    received = []

    def lost_response(route):
        if route.request.method != "POST":
            route.continue_()
            return
        response = route.fetch()
        received.append(response.status)
        route.abort("failed")

    page.route("**/settings/categories/create/", lost_response)
    dialog.locator('button[type="submit"]').click()
    expect(dialog.locator("[role=alert]:visible").first).to_be_visible()
    expect(dialog.locator("[name=name]")).to_have_value("Транспорт")
    expect(dialog.locator("[name=revision]")).to_have_value(original_revision)
    assert received == [201]
    page.unroute("**/settings/categories/create/", lost_response)
    result = api_draft(page, "category_create")
    assert [item["name"] for item in result["parents"]] == ["Транспорт"]
    assert int(result["revision"]) == int(original_revision) + 1
