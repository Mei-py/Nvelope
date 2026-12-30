from urllib.parse import urljoin

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from categories.models import IncomeSource


@pytest.fixture
def action_page(live_server, request, client, settings):
    owner = create_user("archive_browser_example")
    income = IncomeSource.objects.create(
        budget=owner.budget,
        name="Подработка",
        icon_id="finance-wallet",
        color_id="01",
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
            page.evaluate("document.fonts.ready")
            yield page, income.pk
        finally:
            browser.close()


def action_dialog(page):
    return page.locator("#catalogue-action-dialog")


def archive(page):
    return page.locator("#income-archive")


def open_archive(page):
    details = archive(page)
    if details.get_attribute("open") is None:
        details.locator("summary").click()
    expect(details).to_have_attribute("open", "")
    return details


def archive_row(page, pk):
    selector = "data-archived-source-id"
    return archive(page).locator(f"[{selector}='{pk}']")


def active_row(page, pk):
    selector = "data-source-id"
    return page.locator(f"[{selector}='{pk}']")


def revision(page):
    result = page.request.get(urljoin(page.url, reverse("source_create")))
    assert result.status == 200
    return result.json()["revision"]


def click_post(page, locator, action_name, pk, *, status=200):
    url = reverse(action_name, args=[pk])
    with page.expect_response(
        lambda response: response.url.endswith(url) and response.request.method == "POST"
    ) as result:
        locator.click()
    assert result.value.status == status
    return result.value


def submit_action(page, action, pk, label, *, status=200):
    dialog = action_dialog(page)
    submit = dialog.get_by_role("button", name=label, exact=True)
    expect(submit).to_be_enabled()
    return click_post(page, submit, action, pk, status=status)


def open_source_edit(page, name):
    page.get_by_role("button", name=f"Редактировать источник «{name}»", exact=True).click()
    dialog = page.locator("#source-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.locator("[name=name]")).to_have_value(name)
    return dialog


@pytest.mark.browser
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_source_footer_matches_home_actions(action_page, live_server, theme):
    page, *_ = action_page
    if theme == "dark":
        with page.expect_response(live_server.url + reverse("set_theme")):
            page.locator('[data-choice="dark"]').click()

    def appearance(button):
        return button.evaluate(
            """button => {
                const style = getComputedStyle(button);
                return [style.background, style.color, style.border, style.borderRadius];
            }"""
        )

    page.goto(live_server.url + reverse("index"))
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    home = page.locator(".home-actions")
    expect(home.locator("[data-open-expense]")).to_have_css("border-radius", "30px")
    primary = appearance(home.locator("[data-open-expense]"))
    secondary = appearance(home.locator("[data-open-income]"))

    page.goto(live_server.url + reverse("settings"))
    expect(page.locator(".settings-profile-actions")).to_have_css("gap", "8px")
    editor = open_source_edit(page, "Подработка")
    expect(editor.locator(".category-name .control")).to_have_css("margin-top", "6px")
    expect(editor.locator(".category-fields")).to_have_css("row-gap", "12px")
    footer = editor.locator(".modal-footer")
    actions = footer.get_by_role("button")
    expect(actions).to_have_text(["В архив", "Отмена", "Сохранить"])
    for width in (1366, 620, 390, 365, 320):
        page.set_viewport_size({"width": width, "height": 768})
        assert [appearance(button) for button in actions.all()] == [secondary, secondary, primary]
        assert editor.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        expect(footer).to_be_in_viewport(ratio=0.99)
        boxes = [button.bounding_box() for button in actions.all()]
        assert all(box["height"] == 44 for box in boxes)
        left, right = boxes[-2:]
        assert left["y"] == right["y"]
        assert right["x"] - left["x"] - left["width"] == pytest.approx(8, abs=1)
        if width == 1366:
            assert all(box["width"] == 132 for box in boxes)
            assert boxes[0]["y"] == boxes[2]["y"]
            assert boxes[0]["x"] + boxes[0]["width"] < boxes[1]["x"]

    page.set_viewport_size({"width": 427, "height": 240})
    for control in (editor.locator("[name=name]"), actions.last, actions.first):
        control.scroll_into_view_if_needed()
        expect(control).to_be_in_viewport(ratio=0.99)


@pytest.mark.browser
def test_source_archive_restore_and_mobile_archive_controls(action_page):
    page, income = action_page
    row = active_row(page, income)
    light_gradient = row.locator(".catalogue-icon").evaluate(
        "el => getComputedStyle(el).backgroundImage"
    )
    editor = open_source_edit(page, "Подработка")
    expect(editor.locator('.modal-footer [data-source-action="archive"]')).to_be_visible()
    click_post(page, editor.locator('[data-source-action="archive"]'), "source_archive", income)
    expect(action_dialog(page)).to_contain_text("Подработка")
    submit_action(page, "source_archive", income, "В архив")
    expect(active_row(page, income)).to_have_count(0)
    expect(archive(page).locator("summary")).to_contain_text("Архив (1)")
    open_archive(page)
    source_row = archive_row(page, income)
    expect(source_row).to_be_visible()
    expect(source_row.locator("button")).to_have_count(1)
    assert (
        source_row.locator(".catalogue-icon").evaluate("el => getComputedStyle(el).backgroundImage")
        == light_gradient
    )
    for theme in ("dark", "light"):
        page.locator(f'[data-choice="{theme}"]').click()
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        for width in (320, 390):
            page.set_viewport_size({"width": width, "height": 844})
            overflow = page.locator(
                "html, .settings-grid, .settings-grid .card, #income-archive"
            ).evaluate_all(
                "elements => elements.filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.className || el.tagName)"
            )
            assert not overflow, (theme, width, overflow)
            for button in page.locator("#income-archive button:visible").all():
                box = button.bounding_box()
                assert box["height"] >= 43, (theme, width, box)
    click_post(
        page,
        source_row.get_by_role("button", name="Восстановить «Подработка»"),
        "source_restore",
        income,
    )
    dialog = action_dialog(page)
    expect(dialog).to_be_visible()
    assert dialog.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
    expect(dialog.locator('button[type="submit"]')).to_be_in_viewport()
    submit_action(page, "source_restore", income, "Восстановить")
    restored = active_row(page, income)
    expect(restored).to_be_visible()
    assert (
        restored.locator(".catalogue-icon").evaluate("el => getComputedStyle(el).backgroundImage")
        == light_gradient
    )
    expect(archive(page).locator("summary")).to_contain_text("Архив (0)")


@pytest.mark.browser
def test_uncertain_confirm_response_is_never_replayed(action_page):
    page, income = action_page
    editor = open_source_edit(page, "Подработка")
    click_post(page, editor.locator('[data-source-action="archive"]'), "source_archive", income)
    dialog = action_dialog(page)
    expect(dialog).to_be_visible()
    before = int(revision(page))
    result_status = []
    url = f"**{reverse('source_archive', args=[income])}"

    def lose_response(route):
        if route.request.method != "POST":
            route.continue_()
            return
        response = route.fetch()
        result_status.append(response.status)
        route.abort("failed")

    page.route(url, lose_response)
    dialog.get_by_role("button", name="В архив", exact=True).click()
    recovery = page.locator("#catalogue-recovery-dialog")
    expect(recovery).to_be_visible()
    assert result_status == [200]
    assert int(revision(page)) == before + 1
    page.unroute(url, lose_response)
    page.reload()
    expect(active_row(page, income)).to_have_count(0)
    expect(archive(page).locator("summary")).to_contain_text("Архив (1)")
    open_archive(page)
    expect(archive_row(page, income)).to_be_visible()
