"""Exercise the envelope editor, details, linked categories and lifecycle actions."""

import os
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from categories.models import SpendingType
from categories.services import create_category
from envelopes import history
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
SCREENS = pytest.mark.parametrize(
    ("width", "theme"), [(w, t) for w in (1440, 390) for t in ("light", "dark")]
)
CARD = "[data-envelope-card]"
STAR = f"{CARD} .envelope-star"
WARNING = "В избранном уже 6 конвертов. Сначала сними одну звёздочку."


@pytest.fixture
def editor_page(live_server, request, settings, client):
    owner = create_user("envelope_editor_example")
    client.force_login(owner)
    # Link scenarios use two envelopes. Numeric parameters seed favorite slots.
    if getattr(request, "param", None) in ("links", "linked"):
        for revision, name in enumerate(("Продукты", "Досуг")):
            envelope = create_envelope(
                owner,
                revision=revision,
                draft=EnvelopeDraft(
                    name=name, envelope_type="everyday", icon_id="food-cart", color_id="17"
                ),
            )
        parent = create_category(
            owner,
            revision=2,
            name="Питание",
            icon_id="food-basket",
            color_id="17",
            spending_type=SpendingType.EVERYDAY,
            envelope_choice=str(envelope.pk) if request.param == "linked" else "",
        )
        for revision, name in enumerate(("Рынки", "Кафе и рестораны"), 3):
            create_category(
                owner, revision=revision, name=name, icon_id="food-dining", parent_id=parent.pk
            )
    elif hasattr(request, "param"):
        names = ("Ипотека", "ЖКХ", "Продукты", "Кафе и рестораны", "Подарки", "Такси", "Здоровье")
        for revision, name in enumerate(names):
            create_envelope(
                owner,
                revision=revision,
                draft=EnvelopeDraft(
                    name=name,
                    envelope_type="everyday",
                    icon_id="health-cross" if name == "Здоровье" else "food-cart",
                    color_id="04" if name == "Здоровье" else "17",
                    is_favorite=revision < request.param,
                ),
            )

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            context = browser.new_context(reduced_motion="reduce")
            page = context.new_page()
            cookie = settings.SESSION_COOKIE_NAME
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            page.goto(live_server.url + reverse("envelopes") + "?month=2026-04")
            yield page
        finally:
            browser.close()


def configure(page, width, theme):
    page.set_viewport_size({"width": width, "height": 960 if width == 1440 else 844})
    if theme == "dark":
        with page.expect_response("**/preferences/theme/"):
            page.locator("[data-choice=dark]").click()
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    page.evaluate("document.fonts.ready")


def capture(page, state):
    if folder := os.environ.get("ENVELOPE_SCREENSHOTS"):
        device = "desktop" if page.viewport_size["width"] == 1440 else "phone"
        theme = page.locator("html").get_attribute("data-theme")
        page.screenshot(path=Path(folder) / f"{device}-{state}-{theme}.png", animations="disabled")


def check_dialog(dialog):
    expect(dialog).to_be_in_viewport(ratio=0.99)
    assert dialog.locator(":scope, .modal-body:visible, .modal-footer:visible").evaluate_all(
        "nodes => nodes.every(node => node.scrollWidth <= node.clientWidth + 1)"
    )


@SCREENS
@pytest.mark.parametrize("editor_page", ["linked"], indirect=True)
def test_history_period_filters_and_reopen(editor_page, width, theme):
    page = editor_page
    configure(page, width, theme)
    original = page.url
    details = page.locator("#envelope-details")
    panel = details.locator(".envelope-history")
    month = panel.locator(".month output")
    empty = panel.locator(".envelope-empty strong")
    trigger = panel.get_by_role("button", name="Фильтры")
    filters = page.locator("#envelope-history-filters")
    kind = filters.get_by_label("Тип движения")
    category = filters.get_by_label("Категория")

    def request(control, **expected):
        expect(control).to_be_enabled()
        with page.expect_response("**/envelopes/*/history/**") as response:
            control.press("Enter")
        assert response.value.status == 200
        assert parse_qs(urlsplit(response.value.url).query) == {
            key: [value] for key, value in expected.items()
        }

    cards = page.locator(CARD).locator("[data-open-envelope]")
    request(cards.first, month="2026-04")
    expect(month).to_have_text("Апрель 2026")
    expect(empty).to_have_text("Движений пока нет")
    check_dialog(details)
    capture(page, "history")
    request(panel.get_by_role("button", name="Предыдущий месяц"), month="2026-03")
    expect(month).to_have_text("Март 2026")
    expect(details.locator("[data-secondary-label]")).to_have_text("Потрачено за март")
    trigger.press("Enter")
    expect(kind).to_be_focused()
    kind.select_option("expense")
    child_id = category.select_option(label="↳ Рынки")[0]
    check_dialog(filters)
    capture(page, "history-filters")
    chosen = {"type": "expense", "category": child_id}
    request(filters.get_by_role("button", name="Применить"), month="2026-03", **chosen)
    expect(trigger).to_be_focused()
    expect(empty).to_have_text("По этим фильтрам движений нет")
    expect(details.locator("[data-balance]")).to_have_text("0 ₽")
    capture(page, "history-filtered")
    request(panel.get_by_role("button", name="Следующий месяц"), month="2026-04", **chosen)
    expect(month).to_have_text("Апрель 2026")
    trigger.click()
    expect(category).to_have_value(child_id)
    kind.select_option("allocation")
    page.keyboard.press("Escape")
    expect(trigger).to_be_focused()
    trigger.click()
    expect(kind).to_have_value("expense")
    request(filters.get_by_role("button", name="Сбросить"), month="2026-04")
    expect(empty).to_have_text("Движений пока нет")

    trigger.click()
    kind.select_option("reallocation")
    request(filters.get_by_role("button", name="Применить"), month="2026-04", type="reallocation")
    request(
        panel.get_by_role("button", name="Следующий месяц"), month="2026-05", type="reallocation"
    )
    expect(month).to_have_text("Май 2026")
    page.keyboard.press("Escape")
    expect(details).to_be_hidden()
    assert page.url == original
    expect(page.locator("form.month output")).to_have_text("Апрель 2026")
    request(cards.last, month="2026-04")
    expect(month).to_have_text("Апрель 2026")
    expect(empty).to_have_text("Движений пока нет")


@pytest.mark.parametrize("editor_page", ["linked"], indirect=True)
def test_history_renders_signed_amounts_and_filtered_rows(editor_page, monkeypatch):
    def sample(envelope, first):
        return history.MonthHistory(
            opening_balance=Decimal("100.01"),
            spent=Decimal("1250.25"),
            movements=(
                history.Movement(
                    date(2026, 4, 17), "expense", "Рынки <овощи>", Decimal("-1250.25")
                ),
                history.Movement(date(2026, 4, 10), "allocation", "Пополнение", Decimal("1150.24")),
            ),
        )

    monkeypatch.setattr(history, "read_month", sample)
    page = editor_page
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator(CARD).first.locator("[data-open-envelope]").click()
    details = page.locator("#envelope-details")
    rows = details.locator(".envelope-movements li")
    expect(rows).to_have_count(3)
    expect(rows.first).to_contain_text("Рынки <овощи>")
    expect(rows.last).to_contain_text("На начало месяца")
    expect(rows.locator("b")).to_have_text(["−1 250,25 ₽", "+1 150,24 ₽", "100,01 ₽"])
    check_dialog(details)
    details.get_by_role("button", name="Фильтры").click()
    filters = page.locator("#envelope-history-filters")
    filters.get_by_label("Тип движения").select_option("allocation")
    filters.get_by_role("button", name="Применить").click()
    expect(rows).to_have_count(1)
    expect(rows).to_contain_text("Пополнение")
    expect(details.locator("[data-secondary-value]")).to_have_text("1 250,25 ₽")


@pytest.mark.parametrize("editor_page", ["linked"], indirect=True)
def test_history_retry_and_short_window(editor_page):
    page = editor_page
    page.set_viewport_size({"width": 320, "height": 568})
    page.route("**/envelopes/*/history/**", lambda route: route.abort(), times=1)
    page.locator(CARD).first.locator("[data-open-envelope]").click()
    details = page.locator("#envelope-details")
    retry = details.get_by_role("button", name="Повторить")
    expect(retry).to_be_visible()
    check_dialog(details)
    retry.click()
    expect(details.locator(".envelope-empty strong")).to_have_text("Движений пока нет")
    expect(retry).to_be_hidden()
    page.set_viewport_size({"width": 667, "height": 320})
    details.get_by_role("button", name="Фильтры").click()
    filters = page.locator("#envelope-history-filters")
    check_dialog(filters)
    filters.get_by_label("Тип движения").select_option("expense")
    filters.get_by_role("button", name="Применить").click()
    expect(details.locator(".envelope-empty strong")).to_have_text("По этим фильтрам движений нет")
    details.locator("[data-edit]").click()
    expect(page.locator("#envelope-editor")).to_be_visible()


@SCREENS
@pytest.mark.parametrize("editor_page", ["links"], indirect=True)
def test_link_categories_and_reassign_in_settings(editor_page, live_server, width, theme):
    page = editor_page
    configure(page, width, theme)
    page.locator(CARD).filter(has_text="Продукты").locator("[data-open-envelope]").click()
    page.locator("#envelope-details [data-edit]").click()
    editor = page.locator("#envelope-editor")
    editor.locator("#envelope-categories").click()
    picker = page.locator("#envelope-category-picker")
    expect(picker).to_be_visible()
    picker.get_by_role("checkbox", name="Питание", exact=True).click()
    market = picker.get_by_role("checkbox", name="Рынки", exact=True)
    expect(market).to_be_checked()
    picker.get_by_role("checkbox", name="Кафе и рестораны", exact=True).click()
    check_dialog(picker)
    capture(page, "links")
    picker.get_by_role("button", name="Применить").click()
    with page.expect_navigation():
        editor.locator("[type=submit]").click()
    page.goto(live_server.url + reverse("settings"))
    edit = page.get_by_role("button", name="Редактировать категорию «Питание»", exact=True)
    edit.click()
    category = page.locator("#category-dialog")
    field = category.locator("#category-envelope")
    expect(field).to_contain_text("Продукты")
    field.click()
    choices = page.locator("#category-envelope-picker")
    choices.get_by_text("Досуг", exact=True).click()
    check_dialog(choices)
    capture(page, "defaults")
    choices.get_by_role("button", name="Выбрать").click()
    save = category.locator("button[type=submit]")
    save.click()
    confirm = page.locator("#category-envelope-confirm")
    expect(confirm).to_contain_text("Рынки")
    check_dialog(confirm)
    capture(page, "reassign")
    confirm.get_by_role("button", name="Отмена").click()
    expect(field).to_contain_text("Досуг")
    save.click()
    with page.expect_navigation():
        confirm.get_by_role("button", name="Сменить конверт").click()
    edit.click()
    expect(field).to_contain_text("Досуг")
    page.keyboard.press("Escape")
    page.get_by_role("button", name="Редактировать подкатегорию «Кафе и рестораны»").click()
    expect(field).to_contain_text("Без конверта")
    field.click()
    choices.get_by_role("searchbox").fill("Дос")
    choices.locator('input[value="inherit"]').check()
    choices.get_by_role("button", name="Выбрать").click()
    expect(category.locator("#category-envelope-hint")).to_contain_text("Наследуется")
    save.click()
    expect(confirm).to_contain_text("Без конверта")
    with page.expect_navigation():
        confirm.get_by_role("button", name="Сменить конверт").click()
    page.get_by_role("button", name="Редактировать подкатегорию «Кафе и рестораны»").click()
    expect(field).to_contain_text("Досуг")
    expect(category.locator("#category-envelope-hint")).to_contain_text("Наследуется")


@SCREENS
@pytest.mark.parametrize("editor_page", ["linked"], indirect=True)
def test_reassign_one_child_from_envelope_editor(editor_page, width, theme):
    page = editor_page
    configure(page, width, theme)
    card = page.locator(CARD).filter(has_text="Продукты")
    editor = page.locator("#envelope-editor")
    picker = page.locator("#envelope-category-picker")

    def open_links():
        card.locator("[data-open-envelope]").click()
        page.locator("#envelope-details [data-edit]").click()
        editor.locator("#envelope-categories").click()

    open_links()
    search = picker.get_by_role("searchbox")
    expect(search).to_be_focused()
    search.fill("рынк")
    child = picker.get_by_role("checkbox", name="Рынки")
    child.check()
    picker.get_by_role("button", name="Применить").click()
    editor.locator("[type=submit]").click()
    confirm = page.locator("#envelope-reassign")
    expect(confirm).to_contain_text("Досуг")
    expect(confirm).to_contain_text("Рынки")
    expect(confirm).not_to_contain_text("Кафе")
    check_dialog(confirm)
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    capture(page, "change")
    with page.expect_navigation():
        confirm.get_by_role("button", name="Сменить конверт").click()
    open_links()
    expect(child).to_be_checked()
    expect(picker.get_by_role("checkbox", name="Кафе и рестораны")).not_to_be_checked()


def editor_styles(editor):
    expect(editor).to_be_visible()
    editor.page.evaluate("document.fonts.ready")
    return editor.evaluate("""dialog => {
        function styles(selector, ...keys) {
            const css = getComputedStyle(dialog.querySelector(selector));
            return keys.map(key => css[key]);
        }
        return {
            width: dialog.clientWidth,
            title: styles(".modal-header h2", "font", "letterSpacing"),
            footer: styles(".modal-footer", "padding", "gap"),
            action: styles(".modal-footer .btn", "minHeight", "borderRadius", "fontWeight"),
            name: styles("[name=name]", "height", "borderRadius", "font"),
            palette: styles(".palette", "gridTemplateColumns", "rowGap", "maxHeight"),
        };
    }""")


def choose_icon(editor):
    editor.locator(".icon-trigger").click()
    expect(editor.locator(".icon-choice")).to_have_count(482)
    expect(editor.locator(".icon-list section")).to_have_count(15)
    editor.locator("[data-icon=food-dining]").click()
    editor.locator(".icon-apply").click()
    expect(editor.locator(".icon-trigger")).to_contain_text("Ресторан")


def appearance(card):
    return card.evaluate("""card => ({
        glyph: card.querySelector(".envelope-glyph path").getAttribute("d"),
        colors: [...card.querySelectorAll(".envelope-paper stop")].map(s => getComputedStyle(s).stopColor),
        proportions: getComputedStyle(card.querySelector(".envelope-icon")).aspectRatio
    })""")


@SCREENS
def test_grocery_envelope_acceptance(editor_page, width, theme):
    page = editor_page
    configure(page, width, theme)
    page.locator("[data-create-envelope=everyday]").click()
    editor = page.locator("#envelope-editor")
    editor.locator("[name=name]").fill("Продукты")
    editor.locator(".icon-trigger").click()
    editor.locator("[data-icon=food-cart]").click()
    editor.locator(".icon-apply").click()
    editor.locator('[name=color_id][value="17"]').check()
    preview = appearance(editor.locator(".envelope-card"))
    save = editor.locator("[type=submit]")
    save.click()
    card = page.locator(CARD)
    expect(card).to_contain_text("Продукты")
    assert appearance(card) == preview
    card.locator("[data-open-envelope]").click()
    page.locator("#envelope-details [data-edit]").click()
    editor.locator("[name=description]").fill("Покупки на неделю")
    editor.locator('[name=color_id][value="22"]').check()
    edited = appearance(editor.locator(".envelope-card"))
    with page.expect_navigation():
        save.click()
    assert appearance(card) == edited and edited != preview
    star = card.locator(".envelope-star")
    star.click()
    expect(star).to_have_attribute("aria-pressed", "true")
    page.locator("[data-panel-toggle=filters]").click()
    page.locator("[data-favorite-filter]").check()
    page.locator("[data-search]").fill("проду")
    expect(page.locator("[data-result-count]")).to_have_text("1")
    expect(card).to_be_visible()
    card.locator("[data-open-envelope]").click()
    details = page.locator("#envelope-details")
    expect(details.locator("[data-description]")).to_have_text("Покупки на неделю")
    expect(details.locator("[data-balance]")).to_have_text("0 ₽")
    capture(page, "groceries")


@SCREENS
def test_group_creation_preview_and_saved_details(editor_page, live_server, width, theme):
    page = editor_page
    configure(page, width, theme)
    url = page.url
    # Load the reference independently and wait for the shared dialog handler.
    accounts = page.context.new_page()
    accounts.set_viewport_size(page.viewport_size)
    accounts.goto(live_server.url + reverse("accounts"))
    expect(accounts.locator("html")).to_have_attribute("data-theme", theme)
    trigger = accounts.get_by_role("button", name="Создать счёт", exact=True)
    expect(trigger).to_have_attribute("aria-haspopup", "dialog")
    accounts.evaluate("document.fonts.ready")
    trigger.click()
    reference = editor_styles(accounts.locator("#create-account"))
    accounts.close()

    editor = page.locator("#envelope-editor")
    name = editor.locator("[name=name]")
    kind = editor.locator("[name=envelope_type]")
    save = editor.locator("[type=submit]")
    preview = editor.locator(".live-preview .envelope-card")
    page.locator(".summary-actions [data-create-envelope]").press("Enter")
    expect(name).to_be_focused()
    expect(kind).to_have_value("")
    expect(save).to_be_disabled()
    expect(editor.locator("[data-missing]")).to_be_visible()
    check_dialog(editor)
    assert editor_styles(editor) == reference
    capture(page, "open")
    page.keyboard.press("Escape")
    expect(editor).to_be_hidden()

    page.locator("[data-create-envelope=discretionary]").click()
    expect(kind).to_have_value("discretionary")
    if width == 390:
        kind.press("Tab")
        expect(editor.locator(".icon-trigger")).to_be_focused()
    expect(name).to_have_value("")
    expect(editor.locator("[name=icon_id]")).to_have_value("")
    expect(editor.locator("[name=color_id]")).to_have_count(80)
    expect(editor.locator("[name=color_id]:checked")).to_have_count(0)
    expect(editor.locator("[name=is_favorite]")).not_to_be_checked()
    name.fill("Кафе и рестораны")
    expect(preview).to_contain_text("Кафе и рестораны")
    initial = appearance(preview)
    # Exercise both orders on both devices, checking the intermediate preview too.
    order = ("icon", "color") if theme == "light" else ("color", "icon")
    for choice in order:
        expect(save).to_be_disabled()
        if choice == "icon":
            choose_icon(editor)
        else:
            editor.locator('[name=color_id][value="22"]').check()
        expect(preview).to_be_in_viewport(ratio=0.99)
        current = appearance(preview)
        assert (current["glyph"] != initial["glyph"]) == (choice == "icon")
        assert (current["colors"] != initial["colors"]) == (choice == "color")
        initial = current
    expect(save).to_be_enabled()
    expect(editor.locator("[data-fund]")).to_be_disabled()
    page.mouse.move(0, 0)
    capture(page, "create")
    editor.locator("[name=is_favorite]").check()
    editor.locator("[name=description]").fill("Семейные обеды <вместе>")
    expect(preview).to_be_in_viewport(ratio=0.99)
    if width == 390:
        capture(page, "create-more")
    save.click()

    card = page.locator(f"[data-envelope-group=discretionary] {CARD}")
    expect(card).to_have_count(1)
    expect(card).to_contain_text("Потрачено 0 ₽")
    expect(card.locator(".envelope-star")).to_have_attribute("aria-pressed", "true")
    assert appearance(card) == initial
    assert page.url == url
    card.locator("[data-open-envelope]").press("Enter")
    details = page.locator("#envelope-details")
    check_dialog(details)
    expect(details.locator("[data-name]")).to_have_text("Кафе и рестораны")
    expect(details.locator("[data-kind]")).to_have_text("Свободный конверт")
    expect(details.locator("[data-description]")).to_have_text("Семейные обеды <вместе>")
    expect(details.locator("[data-balance]")).to_have_text("0 ₽")
    expect(details.locator("[data-secondary-label]")).to_have_text("Потрачено за апрель")
    expect(details.locator("[data-secondary-value]")).to_have_text("0 ₽")
    expect(details).to_contain_text("Движений пока нет")
    expect(details.get_by_role("button", name="В архив")).to_be_enabled()
    for action in ("Пополнить", "Перераспределить", "Добавить расход"):
        expect(details.get_by_role("button", name=action)).to_be_disabled()
    capture(page, "details")
    details.locator("[data-edit]").click()
    expect(name).to_have_value("Кафе и рестораны")
    expect(editor.locator("[name=is_favorite]")).to_be_checked()
    assert editor_styles(editor) == reference
    assert appearance(preview) == initial
    page.keyboard.press("Escape")
    expect(editor).to_be_hidden()
    expect(details).to_be_visible()
    page.keyboard.press("Escape")
    expect(card.locator("[data-open-envelope]")).to_be_focused()


@SCREENS
@pytest.mark.parametrize("editor_page", [0], indirect=True)
def test_edit_goal_cancel_then_confirm_type_change(editor_page, width, theme):
    page = editor_page
    configure(page, width, theme)
    original = page.locator(CARD).filter(has_text="Здоровье")
    original.locator("[data-open-envelope]").click()
    details = page.locator("#envelope-details")
    details.locator("[data-edit]").click()
    editor = page.locator("#envelope-editor")
    check_dialog(editor)
    expect(editor.locator("[name=name]")).to_have_value("Здоровье")
    expect(editor.locator("[data-manage] [data-archive]")).to_be_enabled()
    expect(editor.locator("[data-manage] [data-delete]")).to_be_enabled()
    capture(page, "edit")
    kind = editor.locator("[name=envelope_type]")
    target = editor.locator("[name=target_amount]")
    deadline = editor.locator("[name=deadline]")
    save = editor.locator("[type=submit]")
    kind.select_option("reserve")
    expect(target).to_be_visible()
    expect(deadline).to_be_hidden()
    expect(save).to_be_enabled()
    kind.select_option("savings")
    expect(save).to_be_disabled()
    target.fill("20 000,01")
    deadline.fill("2032-04-30")
    expect(editor.locator(".live-preview")).to_contain_text("20 000,01 ₽")
    save.click()
    change = page.locator("#envelope-change-type")
    check_dialog(change)
    expect(change.locator("[data-before]")).to_have_text("Повседневный")
    expect(change.locator("[data-after]")).to_have_text("Накопительный")
    expect(change.locator("[data-balance]")).to_have_text("0 ₽")
    expect(change.locator("[data-target]")).to_contain_text("20 000,01 ₽")
    expect(change.locator("[data-goal-progress]")).to_contain_text("0%")
    capture(page, "type")
    change.get_by_role("button", name="Отмена").click()
    expect(change).to_be_hidden()
    expect(kind).to_have_value("savings")
    expect(deadline).to_have_value("2032-04-30")
    expect(page.locator(f"[data-envelope-group=everyday] {CARD}")).to_have_count(7)
    editor.locator("[name=name]").fill("Медицина")
    save.click()
    change.locator("[data-confirm-type]").click()
    saved = page.locator(f"[data-envelope-group=savings] {CARD}")
    expect(saved).to_contain_text("Медицина")
    expect(saved).to_contain_text("20 000,01 ₽")
    expect(original).to_have_count(0)
    saved.locator("[data-open-envelope]").click()
    expect(details.locator("[data-goal-progress]")).to_contain_text("0%")
    expect(page.locator(".toast:visible")).to_have_count(0)
    expect(details.locator("[data-secondary-value]")).to_have_text("20 000,01 ₽")
    capture(page, "goal")
    details.locator("[data-edit]").click()
    expect(deadline).to_have_value("2032-04-30")


@SCREENS
@pytest.mark.parametrize("editor_page", [6], indirect=True)
def test_duplicate_keeps_draft_until_discard_is_confirmed(editor_page, width, theme):
    page = editor_page
    configure(page, width, theme)
    add = page.locator("[data-create-envelope=everyday]")
    add.click()
    editor = page.locator("#envelope-editor")
    name = editor.locator("[name=name]")
    choose_icon(editor)
    color = editor.locator('[name=color_id][value="32"]')
    color.check()
    name.fill("  кАфе   и рестораны ")
    expect(name).to_have_attribute("aria-invalid", "true")
    expect(editor.locator(".errorlist")).to_be_visible()
    expect(editor.locator("[type=submit]")).to_be_disabled()
    expect(editor.locator("[data-fund]")).to_be_disabled()
    expect(editor.locator("[name=envelope_type]")).to_have_value("everyday")
    expect(color).to_be_checked()
    capture(page, "duplicate")
    name.fill("Кафе у дома")
    expect(editor.locator("[type=submit]")).to_be_enabled()
    page.keyboard.press("Escape")
    discard = page.locator("#discard-dialog")
    check_dialog(discard)
    capture(page, "discard")
    discard.locator("[value=cancel]").click()
    expect(name).to_have_value("Кафе у дома")
    expect(editor.locator("[name=icon_id]")).to_have_value("food-dining")
    expect(color).to_be_checked()
    editor.locator(".modal-header [data-close]").click()
    discard.locator("[value=confirm]").click()
    expect(editor).to_be_hidden()
    expect(page.locator(CARD)).to_have_count(7)
    add.click()
    expect(name).to_have_value("")
    expect(editor.locator("[name=icon_id]")).to_have_value("")
    expect(color).not_to_be_checked()


@SCREENS
@pytest.mark.parametrize("editor_page", [6], indirect=True)
def test_star_limit_on_card_details_and_editor_then_free_a_slot(editor_page, width, theme):
    page = editor_page
    configure(page, width, theme)
    notice = page.locator("#envelope-notice[role=status]")
    seventh = page.locator(CARD).last
    star = seventh.locator(".envelope-star")
    star.focus()
    before = page.evaluate("window.scrollY")
    star.press("Space")
    expect(notice).to_contain_text(WARNING)
    expect(star).to_be_focused()
    expect(star).to_have_attribute("aria-pressed", "false")
    expect(page.locator(f"{STAR}[aria-pressed=true]")).to_have_count(6)
    expect(page.locator("dialog[open]")).to_have_count(0)
    assert page.evaluate("window.scrollY") == before
    if width == 390:
        box = notice.bounding_box()
        assert box["y"] + box["height"] <= page.locator("nav").bounding_box()["y"]
    capture(page, "favorite")
    notice.locator("button").click()
    expect(notice).to_be_hidden()

    seventh.locator("[data-open-envelope]").click()
    details = page.locator("#envelope-details")
    detail_star = details.locator(".envelope-star")
    detail_star.click()
    expect(notice).to_be_visible()
    expect(detail_star).to_have_attribute("aria-pressed", "false")
    notice.locator("button").click()
    details.locator("[data-edit]").click()
    editor = page.locator("#envelope-editor")
    editor.locator("[name=name]").fill("Врач")
    switch = editor.locator("[name=is_favorite]")
    switch.click()
    expect(notice).to_be_visible()
    expect(switch).not_to_be_checked()
    expect(editor.locator("[name=name]")).to_have_value("Врач")
    if width == 390 and theme == "light":
        expect(notice).to_be_hidden(timeout=4500)
    else:
        notice.locator("button").click()
    page.keyboard.press("Escape")
    page.locator("#discard-dialog [value=confirm]").click()
    expect(details).to_be_visible()
    page.keyboard.press("Escape")

    first = page.locator(STAR).first
    first.click()
    expect(first).to_have_attribute("aria-pressed", "false")
    seventh.locator("[data-open-envelope]").click()
    detail_star.click()
    expect(detail_star).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("Escape")
    expect(star).to_have_attribute("aria-pressed", "true")
    page.locator("[data-panel-toggle=filters]").click()
    page.locator("[data-favorite-filter]").check()
    expect(page.locator("[data-result-count]")).to_have_text("6")
    star.click()
    expect(seventh).to_be_hidden()
    expect(page.locator("[data-result-count]")).to_have_text("5")
    page.reload()
    expect(page.locator(f"{STAR}[aria-pressed=true]")).to_have_count(5)
    expect(star).to_have_attribute("aria-pressed", "false")


@pytest.mark.parametrize("editor_page", [5], indirect=True)
def test_two_tabs_compete_for_last_slot_without_losing_draft(editor_page):
    page = editor_page
    other = page.context.new_page()
    other.goto(page.url)
    other.locator("[data-open-envelope]").last.click()
    other.locator("#envelope-details [data-edit]").click()
    editor = other.locator("#envelope-editor")
    editor.locator("[name=name]").fill("Терапевт")
    editor.locator("[name=is_favorite]").check()
    sixth = page.locator(STAR).nth(5)
    sixth.click()
    expect(sixth).to_have_attribute("aria-pressed", "true")
    with other.expect_response(lambda response: response.status == 409):
        editor.locator("[type=submit]").click()
    expect(editor.locator("[role=alert]")).to_be_visible()
    expect(editor.locator("[name=name]")).to_have_value("Терапевт")
    page.reload()
    expect(page.locator(f"{STAR}[aria-pressed=true]")).to_have_count(6)
    expect(page.locator(CARD).last).to_contain_text("Здоровье")
    expect(page.locator(STAR).last).to_have_attribute("aria-pressed", "false")


@pytest.mark.parametrize("editor_page", [0], indirect=True)
def test_ordinary_edit_survives_a_failed_request_and_saves_once(editor_page):
    page = editor_page
    card = page.locator(CARD).last
    card.locator("[data-open-envelope]").click()
    page.locator("#envelope-details [data-edit]").click()
    editor = page.locator("#envelope-editor")
    editor.locator("[name=name]").fill("Врач")
    editor.locator("[name=is_favorite]").check()
    choose_icon(editor)
    editor.locator('[name=color_id][value="45"]').check()
    preview = appearance(editor.locator(".envelope-card"))
    page.route("**/envelopes/*/edit/", lambda route: route.abort(), times=1)
    save = editor.locator("[type=submit]")
    save.click()
    expect(editor.locator("[role=alert]")).to_be_visible()
    expect(editor.locator("[name=name]")).to_have_value("Врач")
    expect(editor.locator("[name=is_favorite]")).to_be_checked()
    expect(card).to_contain_text("Здоровье")
    save.click()
    expect(card).to_contain_text("Врач")
    expect(page.locator(CARD)).to_have_count(7)
    expect(card.locator(".envelope-star")).to_have_attribute("aria-pressed", "true")
    assert appearance(card) == preview


@pytest.mark.parametrize(("width", "height"), [(667, 320), (320, 568)])
def test_short_editors_keep_long_text_and_actions_reachable(editor_page, width, height):
    page = editor_page
    page.set_viewport_size({"width": width, "height": height})
    page.locator("[data-create-envelope=reserve]").click()
    editor = page.locator("#envelope-editor")
    long_name = "Я" * 100
    editor.locator("[name=name]").fill(long_name)
    editor.locator("[name=target_amount]").fill("9999999999,99")
    choose_icon(editor)
    editor.locator('[name=color_id][value="80"]').check()
    editor.locator("[name=description]").fill("Ж" * 1000)
    check_dialog(editor)
    editor.locator("[type=submit]").click()
    card = page.locator(CARD)
    expect(card).to_contain_text("9 999 999 999,99 ₽")
    card.locator("[data-open-envelope]").click()
    details = page.locator("#envelope-details")
    expect(details.locator("[data-name]")).to_have_text(long_name)
    check_dialog(details)
    details.locator("[data-edit]").click()
    expect(editor.locator("[name=description]")).to_have_value("Ж" * 1000)
    editor.locator(".modal-footer [data-close]").click()
    expect(details).to_be_visible()


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("editor_page", [0], indirect=True)
def test_editor_breakpoints_and_switching_back_to_spending(editor_page, theme):
    page = editor_page
    configure(page, 1366, theme)
    original = page.locator(CARD).last
    original.locator("[data-open-envelope]").click()
    details = page.locator("#envelope-details")
    details.locator(".envelope-star").click()
    expect(details.locator(".envelope-star")).to_have_attribute("aria-pressed", "true")
    details.locator("[data-edit]").click()
    editor = page.locator("#envelope-editor")
    expect(editor.locator("[name=is_favorite]")).to_be_checked()
    kind = editor.locator("[name=envelope_type]")
    kind.select_option("savings")
    target = editor.locator("[name=target_amount]")
    save = editor.locator("[type=submit]")
    target.fill("0,001")
    expect(save).to_be_disabled()
    target.fill("9999999999,99")
    editor.locator("[name=deadline]").fill("2035-09-30")
    editor.locator("[name=name]").fill("Я" * 100)
    for width in (1366, 1140, 1139, 861, 860, 761, 760, 621, 620, 390, 320, 667):
        page.set_viewport_size({"width": width, "height": 320 if width == 667 else 768})
        check_dialog(editor)
        preview = editor.locator(".envelope-card")
        assert preview.evaluate("n => n.scrollWidth <= n.clientWidth + 1"), width
        if width <= 760:
            editor.locator("[name=description]").scroll_into_view_if_needed()
            expect(preview).to_be_in_viewport(ratio=0.99)
        else:
            name_top = editor.locator("[name=name]").bounding_box()["y"]
            icon_top = editor.locator(".icon-trigger").bounding_box()["y"]
            assert abs(name_top - icon_top) <= 1, width
    kind.select_option("reserve")
    expect(editor.locator("[name=deadline]")).to_be_disabled()
    target.fill("")
    expect(save).to_be_enabled()
    expect(editor.locator(".envelope-target")).to_be_hidden()
    expect(editor.locator(".live-preview p")).to_have_text("Потрачено 0 ₽")
    expect(editor.locator(".live-preview p")).to_be_visible()
    kind.select_option("everyday")
    expect(target).to_be_disabled()
    save.click()
    expect(page.locator(CARD).last).to_contain_text("Я" * 100)
    expect(page.locator(STAR).last).to_have_attribute("aria-pressed", "true")
