import re
from pathlib import Path

import pytest
from django import forms
from django.template import Context, Template
from playwright.sync_api import expect, sync_playwright

from shared.palette import COLORS, PaletteField


class ColorForm(forms.Form):
    color = PaletteField(label="Цвет")


@pytest.mark.browser
def test_palette_dialog_has_one_shared_validation_error(live_server, request):
    html = Template("""
        {% load static %}
        <!doctype html>
        <html lang="ru" data-theme="light">
        <link rel="stylesheet" href="{% static 'shared/theme.css' %}">
        {{ form.media }}
        <button data-open-dialog="colors">Палитра</button>
        <dialog class="modal" id="colors">
          <form data-save method="post" action="/test-color/" novalidate>
            <div class="modal-body">
              <p role="alert" hidden></p>
              <fieldset class="field"><legend>Цвет</legend>{{ form.color }}</fieldset>
            </div>
            <button type="submit">Сохранить</button>
            <button type="button" data-close>Закрыть</button>
          </form>
        </dialog>
        <script src="{% static 'shared/dialogs.js' %}"></script>
        </html>
    """).render(Context({"form": ColorForm()}))
    message = "Выберите цвет."

    def reject_color(route):
        assert route.request.method == "POST"
        route.fulfill(status=422, json={"errors": {"color": [{"message": message}]}})

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page()
            page.goto(live_server.url + "/login/")
            page.route("**/test-color/", reject_color)
            page.set_content(html)
            page.get_by_role("button", name="Палитра").click()
            page.get_by_role("button", name="Сохранить").click()
            error = page.locator("#colors .errorlist")
            expect(error).to_have_count(1)
            expect(error).to_have_text(message)
            error_id = error.get_attribute("id")
            assert error_id
            linked = page.locator(f'input[type=radio][aria-describedby~="{error_id}"]')
            expect(linked).to_have_count(80)
            expect(linked.first).to_be_focused()
            page.get_by_role("button", name="Закрыть").click()
            expect(page.locator("dialog")).to_be_hidden()
            expect(error).to_have_count(0)
            expect(linked).to_have_count(0)
            expect(page.locator('[aria-invalid="true"]')).to_have_count(0)
        finally:
            browser.close()


def palette_html(theme="light", initial=None):
    form = ColorForm(initial={"color": initial})
    return Template("""
        {% load static %}
        <!doctype html>
        <html lang="ru" data-theme="{{ theme }}">
        <link rel="stylesheet" href="{% static 'shared/theme.css' %}">
        {{ form.media }}
        <style>
          body { background:var(--surface); color:var(--text); font:16px var(--font-ui);
                 max-width:540px; padding:24px 12px; margin:auto }
        </style>
        <body><form>{{ form.color }}</form></body></html>
    """).render(Context({"theme": theme, "form": form}))


def test_palette_matches_approved_order_and_shades():
    spec = Path(__file__).resolve().parents[1] / "docs/design/envelope-palette.md"
    text = spec.read_text(encoding="utf-8")
    order = text.split("```")[1].split()
    assert sorted(order) == [f"{number:02}" for number in range(1, 81)]
    assert [color["id"] for color in COLORS] == order
    rows = {}
    for line in text.splitlines():
        if re.match(r"^\| \d\d ", line):
            parts = [item.strip() for item in line.split("|")]
            rows[parts[1]] = parts
    for color in COLORS:
        row = rows[color["id"]]
        assert color["name"] == row[2]
        for theme, shades in zip(("light", "dark"), row[3:5], strict=True):
            assert [
                color[theme][key].upper() for key in ("flap", "front", "shadow")
            ] == shades.split(" · ")


def test_palette_validates_stable_id():
    for invalid in ("", "1", "00", "81", "#DC6054", "Coral"):
        assert not ColorForm({"color": invalid}).is_valid()
    for color in COLORS:
        form = ColorForm({"color": color["id"]})
        assert form.is_valid()
        assert form.cleaned_data["color"] == color["id"]


@pytest.mark.browser
def test_palette_keyboard_hover_and_theme(live_server, request):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page()
            page.goto(live_server.url + "/login/")
            page.set_content(palette_html())
            radios = page.get_by_role("radio")
            expect(radios).to_have_count(80)
            assert radios.evaluate_all("els => els.map(el => el.value)") == [
                c["id"] for c in COLORS
            ]
            checked = page.locator("input:checked")
            expect(checked).to_have_count(0)
            grid = page.locator(".palette")
            assert (
                len(grid.evaluate("el => getComputedStyle(el).gridTemplateColumns").split()) == 10
            )
            names = page.locator(".swatch-name")
            expect(names.first).to_have_css("opacity", "0")
            page.keyboard.press("Tab")
            expect(radios.first).to_be_focused()
            expect(names.first).to_have_css("opacity", "1")
            expect(names.first).to_have_text(COLORS[0]["name"])
            page.keyboard.press("ArrowRight")
            expect(checked).to_have_value(COLORS[1]["id"])
            page.locator(".swatch").last.hover()
            expect(names.last).to_have_css("opacity", "1")
            expect(names.last).to_have_text(COLORS[-1]["name"])
            page.set_viewport_size({"width": 320, "height": 640})
            page.set_content(palette_html(initial="01"))
            assert len(grid.evaluate("el => getComputedStyle(el).gridTemplateColumns").split()) == 6
            expect(radios.nth(23)).to_be_in_viewport()
            expect(radios.nth(24)).not_to_be_in_viewport()
            assert grid.evaluate("el => el.scrollWidth === el.clientWidth")
            grid.evaluate("el => el.scrollTop = el.scrollHeight")
            expect(radios.last).to_be_in_viewport()
            expect(checked).to_have_value("01")
            radios.last.click()
            page.set_content(palette_html(initial=COLORS[-1]["id"]))
            expect(radios.last).to_be_in_viewport()
            page.set_content(palette_html(initial="01"))
            for theme in ("light", "dark"):
                page.locator("html").evaluate("(el,t) => el.dataset.theme=t", theme)
                expect(checked).to_have_value("01")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                actual = page.locator(".swatch-color").evaluate_all(
                    "els=>els.map(el=>getComputedStyle(el).backgroundColor)"
                )
                assert actual == [
                    f"rgb{tuple(bytes.fromhex(c[theme]['front'][1:]))}" for c in COLORS
                ]
        finally:
            browser.close()
