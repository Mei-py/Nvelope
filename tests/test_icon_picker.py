import json
from pathlib import Path

import pytest
from django import forms
from django.template import Context, Template
from playwright.sync_api import expect, sync_playwright

from shared.icons import GROUPS, IconField


class IconForm(forms.Form):
    icon = IconField(label="Иконка")


def test_approved_catalog_and_stable_ids():
    review = Path(__file__).resolve().parents[1] / "docs/design/icon-picker-review.html"
    approved = json.loads(
        review.read_text(encoding="utf-8").split("const groups=")[1].split(";")[0]
    )
    assert len(GROUPS) == 15
    ids = []
    for group, (name, icons) in zip(GROUPS, approved, strict=True):
        assert group["name"] == name
        assert [[i["name"], i["path"], i["id"]] for i in group["icons"]] == icons
        ids.extend(i["id"] for i in group["icons"])
    assert len(ids) == len(set(ids)) == 482
    field = IconField()
    for value in ids:
        assert field.clean(value) == value


@pytest.mark.parametrize("value", ["", "Дом", "1", "home-unknown", "<svg>"])
def test_invalid_icon(value):
    assert not IconForm({"icon": value}).is_valid()


def picker_html(theme):
    return Template("""
        {% load static %}
        <!doctype html>
        <html lang="ru" data-theme="{{ theme }}">
        <link rel="stylesheet" href="{% static 'shared/theme.css' %}">
        {{ form.media }}
        <body><form>{{ form.icon }}</form></body></html>
    """).render(Context({"theme": theme, "form": IconForm()}))


@pytest.mark.browser
@pytest.mark.parametrize(("width", "columns"), [(1280, 8), (801, 8), (390, 5), (320, 5)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_picker(live_server, request, width, columns, theme):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(viewport={"width": width, "height": 720})
            page.goto(live_server.url + "/login/")
            page.set_content(picker_html(theme))
            trigger = page.locator(".icon-trigger")
            saved = page.locator('input[type="hidden"][name="icon"]')
            trigger.click()
            dialog = page.get_by_role("dialog")
            choices = dialog.locator("button.icon-choice[data-icon]")
            selected = dialog.locator('.icon-choice[aria-pressed="true"]')
            confirm = dialog.get_by_role("button", name="Выбрать", exact=True)
            expect(dialog.locator("input[type=search]")).to_have_count(0)
            expect(choices).to_have_count(482)
            expect(selected).to_have_count(0)
            expect(choices.first).to_have_accessible_name(GROUPS[0]["icons"][0]["name"])
            grid = dialog.locator(".icon-grid").first
            assert (
                len(grid.evaluate("el => getComputedStyle(el).gridTemplateColumns").split())
                == columns
            )
            choices.first.press("ArrowRight")
            expect(choices.nth(1)).to_be_focused()
            page.keyboard.press("ArrowDown")
            expect(choices.nth(columns + 1)).to_be_focused()
            nav = dialog.locator(".icon-groups button")
            dropdown = dialog.locator("select")
            section = nav.first if columns == 8 else dropdown
            expect(section).to_have_css("font-size", "16px")
            assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth")
            if columns == 8:
                assert nav.evaluate_all(
                    "items => items.every(el => el.scrollWidth <= el.clientWidth)"
                )
            names = [g["name"] for g in GROUPS]

            def jump(index):
                if columns == 8:
                    expect(nav).to_have_text(names)
                    nav.nth(index).click()
                else:
                    expect(dropdown.locator("option")).to_have_text(names)
                    dropdown.select_option(index=index)

            jump(14)
            expect(dialog.locator("h3").last).to_be_in_viewport()
            choices.last.scroll_into_view_if_needed()
            expect(dialog.locator("h2")).to_be_in_viewport()
            expect(nav.last if columns == 8 else dropdown).to_be_in_viewport()
            expect(choices.first).not_to_be_in_viewport()
            expect(confirm).to_be_in_viewport()
            choices.last.click()
            expect(saved).to_have_value("")
            confirm.click()
            last = GROUPS[-1]["icons"][-1]["id"]
            expect(saved).to_have_value(last)
            expect(trigger).to_be_focused()
            for cancel in ("Отмена", "Escape"):
                trigger.click()
                expect(selected).to_have_attribute("data-icon", last)
                expect(selected).to_be_in_viewport()
                jump(0)
                expect(choices.first).to_be_in_viewport()
                choices.first.click()
                expect(choices.first).to_have_attribute("aria-pressed", "true")
                if cancel == "Escape":
                    page.keyboard.press(cancel)
                else:
                    dialog.get_by_role("button", name=cancel).click()
                expect(dialog).not_to_be_visible()
                expect(saved).to_have_value(last)
        finally:
            browser.close()


@pytest.mark.browser
def test_picker_inside_edit_dialog(live_server, request):
    html = Template("""
        {% load static %}
        <!doctype html>
        <link rel="stylesheet" href="{% static 'shared/theme.css' %}">
        <link rel="stylesheet" href="{% static 'shared/dialogs.css' %}">
        {{ form.media }}
        <button data-open-dialog="edit">Edit</button>
        <dialog class="modal" id="edit">
          <form data-save>
            <div class="modal-body">{{ form.icon }}<p role="alert" hidden></p></div>
            <button type="submit" aria-label="Save">Save</button>
          </form>
        </dialog>
        <dialog id="discard-dialog"><form method="dialog">
          <button value="confirm">Discard</button>
        </form></dialog>
        <script src="{% static 'shared/dialogs.js' %}"></script>
    """).render(Context({"form": IconForm(initial={"icon": "home-house"})}))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(viewport={"width": 390, "height": 720})
            page.goto(live_server.url + "/login/")
            page.set_content(html)
            trigger = page.locator(".icon-trigger")
            page.get_by_text("Edit", exact=True).click()
            trigger.click()
            page.locator("select").select_option(index=2)
            page.keyboard.press("Escape")
            page.keyboard.press("Escape")
            expect(page.locator("#edit")).not_to_be_visible()
            page.get_by_text("Edit", exact=True).click()
            trigger.click()
            page.locator(".icon-choice").nth(1).click()
            page.locator(".icon-apply").click()
            page.keyboard.press("Escape")
            page.get_by_text("Discard").click()
            expect(page.locator("#edit")).not_to_be_visible()
            expect(page.locator("input[name=icon]")).to_have_value("home-house")
            expect(trigger).to_have_attribute("value", "home-house")
            expect(trigger).to_have_text("Дом")
        finally:
            browser.close()
