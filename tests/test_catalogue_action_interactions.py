from urllib.parse import urljoin
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from categories.models import ExpenseCategory, IncomeSource, SpendingType


@pytest.fixture
def action_page(live_server, request, client, settings):
    owner = create_user("archive_browser_example")
    root = ExpenseCategory.objects.create(
        budget=owner.budget,
        name="Дом",
        icon_id="home-house",
        color_id="18",
        spending_type=SpendingType.EVERYDAY,
    )
    child = ExpenseCategory.objects.create(
        budget=owner.budget,
        name="Ремонт",
        parent=root,
        icon_id="finance-card",
    )
    earlier = ExpenseCategory.objects.create(
        budget=owner.budget,
        name="Посуда",
        parent=root,
        icon_id="finance-wallet",
        archived_at=timezone.now(),
        archive_batch=uuid4(),
    )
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
            yield page, root.pk, child.pk, earlier.pk, income.pk
        finally:
            browser.close()


def action_dialog(page):
    return page.locator("#catalogue-action-dialog")


def archive(page, source=False):
    return page.locator("#income-archive" if source else "#category-archive")


def open_archive(page, source=False):
    details = archive(page, source)
    if details.get_attribute("open") is None:
        details.locator("summary").click()
    expect(details).to_have_attribute("open", "")
    return details


def archive_row(page, pk, *, source=False):
    selector = "data-archived-source-id" if source else "data-archived-category-id"
    return archive(page, source).locator(f"[{selector}='{pk}']")


def active_row(page, pk, *, source=False):
    selector = "data-source-id" if source else "data-category-id"
    return page.locator(f"[{selector}='{pk}']")


def revision(page):
    result = page.request.get(urljoin(page.url, reverse("category_create")))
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


def open_category_edit(page, name, *, child=False):
    label = ("Редактировать подкатегорию" if child else "Редактировать категорию") + f" «{name}»"
    page.get_by_role("button", name=label, exact=True).click()
    dialog = page.locator("#category-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.locator("[name=name]")).to_have_value(name)
    return dialog


def open_source_edit(page, name):
    page.get_by_role("button", name=f"Редактировать источник «{name}»", exact=True).click()
    dialog = page.locator("#source-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.locator("[name=name]")).to_have_value(name)
    return dialog


def cancel_action(page):
    dialog = action_dialog(page)
    dialog.get_by_role("button", name="Отмена", exact=True).click()
    expect(dialog).to_be_hidden()


def create_conflict_category(page, name):
    response = page.request.post(
        urljoin(page.url, reverse("category_create")),
        headers={
            "X-CSRFToken": page.locator("#category-form [name=csrfmiddlewaretoken]").input_value()
        },
        form={
            "kind": "root",
            "revision": revision(page),
            "name": name,
            "icon_id": "home-house",
            "color_id": "22",
            "spending_type": "required",
        },
    )
    assert response.status == 201
    return response.json()["category_id"]


@pytest.mark.browser
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_category_footer_matches_home_actions(action_page, live_server, theme):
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
    disabled = appearance(home.get_by_role("button", name="Распределить"))

    page.goto(live_server.url + reverse("settings"))
    expect(page.locator(".settings-profile-actions")).to_have_css("gap", "8px")
    editor = open_category_edit(page, "Дом")
    expect(editor.locator(".category-name .control")).to_have_css("margin-top", "6px")
    expect(editor.locator(".category-fields")).to_have_css("row-gap", "12px")
    footer = editor.locator(".modal-footer")
    actions = footer.get_by_role("button")
    expect(actions).to_have_text(["В архив", "Удалить", "Отмена", "Сохранить"])
    expect(actions.nth(1)).to_be_disabled()
    hint = footer.locator("[data-delete-hint]")
    expect(hint).to_be_visible()
    for width in (1366, 620, 390, 365, 320):
        page.set_viewport_size({"width": width, "height": 768})
        assert [appearance(button) for button in actions.all()] == [
            secondary,
            disabled,
            secondary,
            primary,
        ]
        assert editor.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        expect(footer).to_be_in_viewport(ratio=0.99)
        boxes = [button.bounding_box() for button in actions.all()]
        assert all(box["height"] == 44 for box in boxes)
        for left, right in (boxes[:2], boxes[2:]):
            assert left["y"] == right["y"]
            assert right["x"] - left["x"] - left["width"] == pytest.approx(8, abs=1)
        if width == 1366:
            assert all(box["width"] == 132 for box in boxes)
            assert boxes[0]["y"] == boxes[2]["y"]
            assert boxes[1]["x"] + boxes[1]["width"] < boxes[2]["x"]
            assert hint.bounding_box()["y"] >= boxes[0]["y"] + boxes[0]["height"]
        else:
            note = hint.bounding_box()
            assert all(box["width"] == pytest.approx((note["width"] - 8) / 2) for box in boxes)
            assert note["y"] - boxes[0]["y"] - boxes[0]["height"] == pytest.approx(8)
            assert boxes[2]["y"] - note["y"] - note["height"] == pytest.approx(8)
            assert actions.evaluate_all("nodes => nodes.every(n => n.scrollWidth <= n.clientWidth)")

    page.set_viewport_size({"width": 427, "height": 240})
    for control in (editor.locator("[name=name]"), actions.last, actions.first):
        control.scroll_into_view_if_needed()
        expect(control).to_be_in_viewport(ratio=0.99)


@pytest.mark.browser
def test_branch_archive_confirm_cancel_dirty_restore_conflicts_and_delete(action_page):
    page, root, child, earlier, _ = action_page
    expect(archive(page).locator("summary")).to_contain_text("Архив (1)")
    before = revision(page)
    editor = open_category_edit(page, "Дом")
    expect(editor.locator('[data-category-action="delete"]')).to_be_disabled()
    editor.locator("[name=name]").fill("Черновик дома")
    editor.locator('[data-category-action="archive"]').click()
    discard = page.locator("#discard-dialog")
    expect(discard).to_be_visible()
    discard.locator("[value=cancel]").click()
    expect(editor).to_be_visible()
    expect(editor.locator("[name=name]")).to_have_value("Черновик дома")
    assert revision(page) == before

    editor.locator('[data-category-action="archive"]').click()
    expect(discard).to_be_visible()
    click_post(page, discard.locator("[value=confirm]"), "category_archive", root)
    dialog = action_dialog(page)
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text("Дом")
    expect(dialog).to_contain_text("Ремонт")
    expect(dialog).not_to_contain_text("Черновик дома")
    cancel_action(page)
    assert revision(page) == before
    if editor.is_visible():
        editor.get_by_role("button", name="Отмена", exact=True).click()
        expect(editor).to_be_hidden()

    editor = open_category_edit(page, "Дом")
    click_post(page, editor.locator('[data-category-action="archive"]'), "category_archive", root)
    expect(dialog).to_be_visible()
    submit_action(page, "category_archive", root, "В архив")
    expect(active_row(page, root)).to_have_count(0)
    expect(active_row(page, child)).to_have_count(0)
    expect(archive(page).locator("summary")).to_contain_text("Архив (3)")
    open_archive(page)
    expect(archive_row(page, root)).to_be_visible()
    expect(archive_row(page, child)).to_be_visible()
    expect(archive_row(page, earlier)).to_be_visible()
    expect(
        archive_row(page, child).get_by_role("button", name="Восстановить «Ремонт»")
    ).to_be_disabled()
    expect(archive_row(page, root).get_by_role("button", name="Удалить «Дом»")).to_be_disabled()

    create_conflict_category(page, "Дом")
    create_conflict_category(page, "Ремонт")
    page.reload()
    open_archive(page)
    before = revision(page)
    click_post(
        page,
        archive_row(page, root).get_by_role("button", name="Восстановить «Дом»"),
        "category_restore",
        root,
        status=422,
    )
    expect(dialog).to_be_visible()
    root_name = dialog.locator(f'[name="names.{root}"]')
    child_name = dialog.locator(f'[name="names.{child}"]')
    expect(root_name).to_be_visible()
    expect(child_name).to_be_visible()
    root_name.fill("Новый дом")
    child_name.fill("Ремонт дома")
    submit_action(page, "category_restore", root, "Продолжить")
    expect(dialog).to_contain_text("Новый дом")
    expect(dialog).to_contain_text("Ремонт дома")
    assert revision(page) == before
    submit_action(page, "category_restore", root, "Восстановить")
    expect(active_row(page, root)).to_contain_text("Новый дом")
    expect(active_row(page, child)).to_contain_text("Ремонт дома")
    expect(archive(page).locator("summary")).to_contain_text("Архив (1)")
    open_archive(page)
    expect(archive_row(page, earlier)).to_be_visible()
    expect(
        archive_row(page, earlier).get_by_role("button", name="Восстановить «Посуда»")
    ).to_be_enabled()
    click_post(
        page,
        archive_row(page, earlier).get_by_role("button", name="Удалить «Посуда»"),
        "category_delete",
        earlier,
    )
    expect(dialog).to_contain_text("Посуда")
    submit_action(page, "category_delete", earlier, "Удалить")
    expect(archive(page).locator("summary")).to_contain_text("Архив (0)")
    expect(archive_row(page, earlier)).to_have_count(0)
    expect(active_row(page, root)).to_be_visible()
    expect(active_row(page, child)).to_be_visible()


@pytest.mark.browser
def test_source_archive_restore_and_mobile_archive_controls(action_page):
    page, root, child, earlier, income = action_page
    row = active_row(page, income, source=True)
    light_gradient = row.locator(".catalogue-icon").evaluate(
        "el => getComputedStyle(el).backgroundImage"
    )
    editor = open_source_edit(page, "Подработка")
    expect(editor.locator('.modal-footer [data-source-action="archive"]')).to_be_visible()
    click_post(page, editor.locator('[data-source-action="archive"]'), "source_archive", income)
    expect(action_dialog(page)).to_contain_text("Подработка")
    submit_action(page, "source_archive", income, "В архив")
    expect(active_row(page, income, source=True)).to_have_count(0)
    expect(archive(page, True).locator("summary")).to_contain_text("Архив (1)")
    open_archive(page)
    open_archive(page, True)
    source_row = archive_row(page, income, source=True)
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
                "html, .settings-grid, .settings-grid .card, #category-archive, #income-archive"
            ).evaluate_all(
                "elements => elements.filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.className || el.tagName)"
            )
            assert not overflow, (theme, width, overflow)
            for button in page.locator(
                "#category-archive button:visible, #income-archive button:visible"
            ).all():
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
    restored = active_row(page, income, source=True)
    expect(restored).to_be_visible()
    assert (
        restored.locator(".catalogue-icon").evaluate("el => getComputedStyle(el).backgroundImage")
        == light_gradient
    )
    expect(archive(page, True).locator("summary")).to_contain_text("Архив (0)")
    expect(active_row(page, root)).to_be_visible()
    expect(active_row(page, child)).to_be_visible()
    open_archive(page)
    expect(archive_row(page, earlier)).to_be_visible()


@pytest.mark.browser
def test_uncertain_confirm_response_is_never_replayed(action_page):
    page, _, _, _, income = action_page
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
    expect(active_row(page, income, source=True)).to_have_count(0)
    expect(archive(page, True).locator("summary")).to_contain_text("Архив (1)")
    open_archive(page, True)
    expect(archive_row(page, income, source=True)).to_be_visible()
