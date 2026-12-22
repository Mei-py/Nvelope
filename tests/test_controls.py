import pytest
from django import forms
from django.template import Context, Template
from playwright.sync_api import expect, sync_playwright


class SampleForm(forms.Form):
    title = forms.CharField(label="Название")
    amount = forms.DecimalField(
        label="Сумма", localize=True, widget=forms.TextInput(attrs={"inputmode": "decimal"})
    )
    account = forms.ChoiceField(
        label="Счёт", choices=[("card", "Основная карта"), ("cash", "Наличные")]
    )
    date = forms.DateField(
        label="Дата", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
    )
    search = forms.CharField(
        label="Поиск",
        required=False,
        widget=forms.TextInput(attrs={"type": "search", "placeholder": "Найти операцию"}),
    )
    invalid = forms.CharField(
        label="Комментарий", error_messages={"required": "Введите комментарий"}
    )


def controls_html(theme):
    form = SampleForm(
        {"title": "Продукты", "amount": "12500,00", "date": "2026-04-15", "account": "card"}
    )
    return Template("""
        {% load static %}
        <!doctype html>
        <html lang="ru" data-theme="{{ theme }}">
        <link rel="stylesheet" href="{% static 'shared/theme.css' %}">
        <link rel="stylesheet" href="{% static 'shared/controls.css' %}">
        <style>
          body { background:var(--surface); color:var(--text); font:16px var(--font-ui);
                 max-width:640px; padding:16px; margin:auto }
          section { display:flex; flex-wrap:wrap; gap:12px; margin:16px 0 }
          .field { flex:1 1 240px; min-width:0 }
        </style>
        <body>
          {% include "shared/icons.html" %}
          <section>
            <button class="btn">Сохранить</button>
            <button class="btn btn-secondary">Отмена</button>
            <button class="btn btn-danger">
              <svg aria-hidden="true"><use href="#delete-icon"/></svg>Удалить
            </button>
            <button class="btn" disabled>Далее</button>
          </section>
          <section>
            {% include "shared/field.html" with field=form.title %}
            {% include "shared/field.html" with field=form.amount money=True %}
            {% include "shared/field.html" with field=form.account icon="accounts" %}
            {% include "shared/field.html" with field=form.date %}
            {% include "shared/field.html" with field=form.search icon="search-icon" %}
            {% include "shared/field.html" with field=form.invalid %}
          </section>
          <section>
            <label class="choice"><input type="checkbox" checked>Включить в бюджет</label>
            <label class="choice"><input type="radio" name="type" checked>Доход</label>
            <label class="choice"><input type="radio" name="type">Расход</label>
            <label class="choice"><input type="checkbox" role="switch">Напоминания</label>
          </section>
        </body></html>
    """).render(Context({"theme": theme, "form": form}))


@pytest.mark.browser
def test_shared_controls(live_server, request):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page()
            page.goto(live_server.url + "/login/")
            for theme, width in [("light", 900), ("dark", 320)]:
                page.set_viewport_size({"width": width, "height": 720})
                page.set_content(controls_html(theme))
                expect(page.get_by_text("Далее")).to_be_disabled()
                expect(page.get_by_label("Сумма")).to_have_css("text-align", "right")
                expect(page.get_by_text("₽", exact=True)).to_be_visible()
                expect(page.get_by_label("Сумма")).not_to_have_attribute("aria-invalid", "true")
                page.get_by_label("Счёт").select_option("cash")
                expect(page.get_by_label("Счёт")).to_have_value("cash")
                expect(page.get_by_label("Дата")).to_have_value("2026-04-15")
                page.get_by_role("searchbox").fill("Кино")
                error = page.get_by_label("Комментарий")
                expect(error).to_have_attribute("aria-invalid", "true")
                expect(error).to_have_accessible_description("Введите комментарий")
                page.get_by_role("checkbox").press("Space")
                expect(page.get_by_role("checkbox")).not_to_be_checked()
                page.get_by_label("Доход").press("ArrowRight")
                expect(page.get_by_label("Расход")).to_be_checked()
                page.get_by_role("switch").press("Space")
                expect(page.get_by_role("switch")).to_be_checked()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        finally:
            browser.close()
