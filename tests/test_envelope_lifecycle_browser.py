"""Archive, inspect, restore and delete envelopes through the normal owner UI."""

import os
from pathlib import Path

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from categories.archiving import archive_category, preview_category_archive
from categories.models import SpendingType
from categories.services import create_category
from envelopes.lifecycle import confirm_lifecycle, preview_lifecycle
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
SCREENS = pytest.mark.parametrize(
    ("width", "theme"), [(w, t) for w in (1440, 390) for t in ("light", "dark")]
)


@pytest.fixture
def lifecycle_page(live_server, request, settings, client, width, theme):
    user = create_user("envelope_lifecycle_browser")
    UserPreferences.objects.update_or_create(user=user, defaults={"theme": theme})
    client.force_login(user)

    def add(revision, name, favorite=False):
        return create_envelope(
            user,
            revision=revision,
            draft=EnvelopeDraft(
                name=name,
                envelope_type="everyday",
                icon_id="food-cart",
                color_id="17",
                is_favorite=favorite,
            ),
        )

    # Normally reuse an archived name so the active copy must survive restoration.
    scenario = getattr(request, "param", {})
    old = add(0, scenario.get("name", "Продукты"))
    preview = preview_lifecycle(user, old.pk, revision=1, action="archive")
    confirm_lifecycle(user, old.pk, revision=1, action="archive", confirmation=preview.confirmation)
    add(2, "Продукты")
    linked = add(3, "Досуг", favorite=True)
    category = create_category(
        user,
        revision=4,
        name="Кино",
        icon_id="food-dining",
        color_id="17",
        spending_type=SpendingType.EVERYDAY,
        envelope_choice=str(linked.pk),
    )
    if scenario.get("archived_link"):
        preview = preview_category_archive(user, category.pk, revision=5)
        archive_category(user, category.pk, revision=5, confirmation=preview.token)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            context = browser.new_context(
                viewport={"width": width, "height": 960 if width == 1440 else 844},
                reduced_motion="reduce",
            )
            page = context.new_page()
            cookie = settings.SESSION_COOKIE_NAME
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            page.goto(live_server.url + reverse("envelopes") + "?month=2026-04")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            yield page
        finally:
            browser.close()


def inspect_state(page, state, dialog=None):
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if dialog is not None:
        expect(dialog).to_be_in_viewport(ratio=0.99)
        assert dialog.locator(":scope, .modal-body:visible, .modal-footer:visible").evaluate_all(
            "nodes => nodes.every(node => node.scrollWidth <= node.clientWidth + 1)"
        )
        buttons = dialog.locator(".modal-footer .btn:visible")
        assert buttons.evaluate_all("""buttons => buttons.every((button, i) => {
            const box = button.getBoundingClientRect();
            if (box.height < 44) return false;
            if (!i) return true;
            const prev = buttons[i-1].getBoundingClientRect();
            return box.left >= prev.right + 7 || box.top >= prev.bottom + 7;
        })""")
    if folder := os.environ.get("ENVELOPE_SCREENSHOTS"):
        device = "desktop" if page.viewport_size["width"] == 1440 else "phone"
        theme = page.locator("html").get_attribute("data-theme")
        page.mouse.move(0, 0)
        page.screenshot(path=Path(folder) / f"{device}-{state}-{theme}.png", animations="disabled")


def submit(dialog):
    with dialog.page.expect_navigation():
        dialog.locator("button[type=submit]").click()


@SCREENS
@pytest.mark.parametrize("lifecycle_page", [{"archived_link": True}], indirect=True)
def test_archived_link_explains_delete_restriction(lifecycle_page, width, theme):
    page = lifecycle_page
    page.get_by_role("button", name="Открыть конверт «Досуг»").click()
    page.locator("#envelope-details [data-edit]").click()
    editor = page.locator("#envelope-editor")
    expect(editor.locator("[data-delete]")).to_be_hidden()
    expect(editor.locator("#archived-category-links")).to_have_text("В архиве: «Кино»")
    expect(editor.locator("[data-delete-hint]")).to_contain_text(
        "восстанови категории в Настройках"
    )
    editor.locator("#envelope-categories").scroll_into_view_if_needed()
    inspect_state(page, "archived-link", editor)


@SCREENS
def test_archive_linked_envelope_search_history_and_restore(lifecycle_page, width, theme):
    page = lifecycle_page
    card = page.locator("[data-envelope-card]").filter(has_text="Досуг")
    expect(card.locator(".envelope-star")).to_have_attribute("aria-pressed", "true")
    card.locator("[data-open-envelope]").click()
    details = page.locator("#envelope-details")
    dialog = page.locator("#envelope-lifecycle")
    archive = details.locator("[data-archive]")
    expect(archive).to_be_visible()
    archive.press("Enter")
    expect(dialog).to_contain_text("Досуг")
    inspect_state(page, "archive", dialog)
    page.keyboard.press("Escape")
    expect(archive).to_be_focused()
    details.locator("[data-edit]").click()
    editor = page.locator("#envelope-editor")
    expect(editor).to_be_visible()
    expect(editor.locator("[data-delete]")).to_be_hidden()
    expect(editor.locator("[data-delete-hint]")).to_be_visible()
    editor.locator("[data-archive]").click()
    submit(dialog)
    expect(card).to_have_count(0)
    link = page.get_by_role("link", name="Архив")
    expect(link).to_contain_text("2")
    link.click()
    expect(page.get_by_role("heading", name="Архив конвертов")).to_be_visible()
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    rows = page.locator(".archive-list tbody tr:visible")
    expect(rows).to_have_count(2)
    expect(rows.first).to_have_css("display", "grid" if width <= 900 else "table-row")
    expect(rows.first).to_contain_text("Досуг")
    inspect_state(page, "archive-list")
    search = page.get_by_role("searchbox")
    search.fill("нет совпадений")
    expect(rows).to_have_count(0)
    expect(page.get_by_text("Конверты не найдены")).to_be_visible()
    search.fill("дОС")
    expect(rows).to_have_count(1)
    rows.first.locator(".archive-history").click()
    expect(details).to_contain_text("Досуг")
    expect(details).to_contain_text("Движений пока нет")
    expect(
        details.locator(":is([data-edit], [data-archive], .envelope-star):visible")
    ).to_have_count(0)
    month = details.locator(".month output")
    initial_month = month.inner_text()
    details.get_by_role("button", name="Предыдущий месяц").click()
    expect(month).not_to_have_text(initial_month)
    details.get_by_role("button", name="Фильтры").click()
    filters = page.locator("#envelope-history-filters")
    filters.get_by_label("Тип движения").select_option("expense")
    filters.get_by_role("button", name="Применить").click()
    expect(details).to_contain_text("По этим фильтрам движений нет")
    inspect_state(page, "archive-history", details)
    details.locator("[data-restore]").click()
    expect(dialog.locator("button[type=submit]")).to_be_enabled()
    expect(dialog.locator("[name=name]")).to_be_hidden()
    expect(dialog).to_contain_text("Досуг")
    inspect_state(page, "restore", dialog)
    dialog.get_by_role("button", name="Отмена").click()
    expect(details).to_be_visible()
    details.locator("[data-restore]").click()
    submit(dialog)
    expect(page.locator(".archive-list tbody tr")).to_have_count(1)
    page.locator(".archive-back").click()
    expect(page.locator("form.month output")).to_have_text("Апрель 2026")
    expect(card.locator(".envelope-star")).to_have_attribute("aria-pressed", "false")
    card.locator("[data-open-envelope]").click()
    expect(details.locator("[data-balance]")).to_have_text("0 ₽")
    details.locator("[data-edit]").click()
    editor.locator("#envelope-categories").click()
    expect(page.get_by_role("checkbox", name="Кино")).not_to_be_checked()


@SCREENS
def test_restore_conflict_then_delete_only_the_unused_copy(lifecycle_page, width, theme):
    page = lifecycle_page
    page.get_by_role("link", name="Архив").click()
    page.locator(".archive-restore").click()
    dialog = page.locator("#envelope-lifecycle")
    name = dialog.locator("[name=name]")
    expect(name).to_be_visible()
    name.fill("Досуг")
    with page.expect_response(lambda response: response.status == 400):
        dialog.locator("button[type=submit]").click()
    expect(dialog).to_contain_text("уже существует")
    expect(name).to_have_value("Досуг")
    name.fill("Продукты для дома")
    inspect_state(page, "restore-conflict", dialog)
    submit(dialog)
    expect(page.get_by_text("Здесь будут храниться архивные конверты")).to_be_visible()
    inspect_state(page, "archive-empty")
    page.locator(".archive-back").click()
    copy = page.get_by_role("button", name="Открыть конверт «Продукты для дома»", exact=True)
    copy.click()
    page.locator("#envelope-details [data-edit]").click()
    editor = page.locator("#envelope-editor")
    remove = editor.locator("[data-delete]")
    remove.click()
    expect(dialog.locator("button[type=submit]")).to_be_enabled()
    expect(dialog).to_contain_text("Продукты для дома")
    expect(dialog.locator("button[type=submit].btn-delete")).to_be_visible()
    inspect_state(page, "delete", dialog)
    dialog.get_by_role("button", name="Отмена").click()
    expect(editor).to_be_visible()
    expect(editor.locator("[name=name]")).to_have_value("Продукты для дома")
    remove.click()
    submit(dialog)
    expect(copy).to_have_count(0)
    expect(
        page.get_by_role("button", name="Открыть конверт «Продукты»", exact=True)
    ).to_be_visible()
    expect(page.get_by_role("link", name="Архив")).to_contain_text("0")


@pytest.mark.parametrize(("width", "theme"), [(320, "dark")])
def test_archive_cancel_keeps_draft_and_stale_preview_cannot_commit(lifecycle_page, width, theme):
    page = lifecycle_page
    active = page.locator("[data-envelope-card]").filter(has_text="Продукты")
    active.locator("[data-open-envelope]").click()
    page.locator("#envelope-details [data-edit]").click()
    editor = page.locator("#envelope-editor")
    title = editor.locator("[name=name]")
    title.fill("Продукты на неделю")
    archive = editor.locator("[data-archive]")
    archive.click()
    dialog = page.locator("#envelope-lifecycle")
    expect(dialog.locator("[data-unsaved]")).to_be_visible()
    dialog.get_by_role("button", name="Отмена").click()
    expect(title).to_have_value("Продукты на неделю")
    page.set_viewport_size({"width": 667, "height": 320})
    archive.click()
    expect(dialog.locator("[data-unsaved]")).to_be_visible()
    other = page.context.new_page()
    other.goto(page.url)
    star = (
        other.locator("[data-envelope-card]").filter(has_text="Продукты").locator(".envelope-star")
    )
    star.click()
    expect(star).to_have_attribute("aria-pressed", "true")
    with page.expect_response(lambda response: response.status == 409):
        dialog.locator("button[type=submit]").click()
    expect(dialog).to_be_visible()
    page.reload()
    expect(active).to_be_visible()
    expect(page.get_by_role("link", name="Архив")).to_contain_text("1")


@pytest.mark.parametrize(("width", "theme"), [(320, "light"), (320, "dark")])
@pytest.mark.parametrize("lifecycle_page", [{"name": "Я" * 100}], indirect=True)
def test_long_archived_name_keeps_restore_reachable(lifecycle_page, width, theme):
    page = lifecycle_page
    page.get_by_role("link", name="Архив").click()
    row = page.locator(".archive-list tbody tr")
    expect(row).to_contain_text("Я" * 100)
    date = row.locator("time").bounding_box()
    restore = row.locator(".archive-restore").bounding_box()
    assert date["y"] + date["height"] <= restore["y"]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    row.locator(".archive-restore").click()
    dialog = page.locator("#envelope-lifecycle")
    expect(dialog.locator("button[type=submit]")).to_be_enabled()
    inspect_state(page, "restore-long", dialog)
    submit(dialog)
    page.locator(".archive-back").click()
    expect(page.locator("[data-envelope-card]").filter(has_text="Я" * 100)).to_be_visible()
