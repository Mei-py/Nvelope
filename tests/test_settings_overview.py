import re
from html import unescape
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from categories.models import ExpenseCategory, IncomeSource, SpendingType
from shared.icons import ICONS_BY_ID


def category(owner, name, **overrides):
    return ExpenseCategory.objects.create(
        **(
            {
                "budget": owner.budget,
                "name": name,
                "icon_id": "home-house",
                "color_id": "18",
                "spending_type": SpendingType.EVERYDAY,
            }
            | overrides
        )
    )


def child(parent, name, **overrides):
    return ExpenseCategory.objects.create(
        **(
            {
                "budget": parent.budget,
                "parent": parent,
                "name": name,
                "icon_id": "finance-card",
            }
            | overrides
        )
    )


def source(owner, name, **overrides):
    return IncomeSource.objects.create(
        **(
            {
                "budget": owner.budget,
                "name": name,
                "icon_id": "finance-wallet",
                "color_id": "01",
            }
            | overrides
        )
    )


def visible_text(response):
    return " ".join(unescape(strip_tags(response.content.decode().replace(">", "> "))).split())


@pytest.mark.django_db
def test_empty_settings_excludes_foreign_catalogues_and_archive_counts(client):
    foreign = create_user("foreign_settings_example")
    root = category(foreign, "Чужая категория")
    child(root, "Чужая подкатегория")
    category(foreign, "Чужой архив", archived_at=timezone.now(), archive_batch=uuid4())
    other_source = source(foreign, "Чужой источник")
    source(foreign, "Чужой архивный источник", archived_at=timezone.now())

    owner = create_user("empty_settings_example")
    client.force_login(owner)
    response = client.get(
        reverse("settings"),
        {
            "user_id": foreign.pk,
            "budget_id": foreign.budget.pk,
            "category_id": root.pk,
            "source_id": other_source.pk,
        },
    )
    assert response.status_code == 200
    text = visible_text(response)
    for label in ("Профиль", "Бюджет", "Категории расходов", "Источники доходов"):
        assert label in text
    assert "Категорий пока нет" in text
    assert "Источников пока нет" in text
    assert text.count("Архив (0)") == 2
    assert owner.username in text
    assert foreign.username not in text
    assert "Чужая" not in text and "Чужой" not in text


@pytest.mark.django_db
@pytest.mark.parametrize("populated", ["categories", "sources"])
def test_each_catalogue_has_an_independent_empty_state(client, populated):
    owner = create_user("independent_settings_example")
    if populated == "categories":
        category(owner, "Одна категория")
    else:
        source(owner, "Один источник")

    client.force_login(owner)
    response = client.get(reverse("settings"))
    assert response.status_code == 200
    text = visible_text(response)
    assert ("Категорий пока нет" in text) == (populated == "sources")
    assert ("Источников пока нет" in text) == (populated == "categories")
    assert ("Одна категория" in text) == (populated == "categories")
    assert ("Один источник" in text) == (populated == "sources")


@pytest.mark.django_db
def test_filled_settings_groups_owned_active_entries_and_counts_all_archives(client):
    owner = create_user("filled_settings_example")
    root = category(owner, "Дом <b>тест</b>")
    active_child = child(root, "Ремонт <i>тест</i>")
    active_source = source(owner, "Премия <em>тест</em>")
    child(root, "Архивный ребёнок", archived_at=timezone.now(), archive_batch=uuid4())
    timestamp = timezone.now()
    batch = uuid4()
    archived = category(owner, "Архивный родитель", archived_at=timestamp, archive_batch=batch)
    child(archived, "Архивная ветка", archived_at=timestamp, archive_batch=batch)
    source(owner, "Архивный доход", archived_at=timestamp)

    other = create_user("other_settings_example")
    other_root = category(other, "Скрытый родитель")
    child(other_root, "Скрытый ребёнок")
    source(other, "Скрытый источник")
    category(other, "Чужой архив", archived_at=timestamp, archive_batch=uuid4())
    source(other, "Чужой архивный доход", archived_at=timestamp)

    revision = owner.budget.revision
    client.force_login(owner)
    response = client.get(reverse("settings"), {"budget_id": other.budget.pk})
    assert response.status_code == 200
    html = response.content.decode()
    text = visible_text(response)
    for name in (root.name, active_child.name, active_source.name):
        assert name in text
        assert name not in html
    assert "Дом &lt;b&gt;тест&lt;/b&gt;" in html
    assert "Ремонт &lt;i&gt;тест&lt;/i&gt;" in html
    assert "Премия &lt;em&gt;тест&lt;/em&gt;" in html
    assert "Архив (3)" in text and "Архив (1)" in text
    assert "Повседневные" in text
    assert "Категорий пока нет" not in text and "Источников пока нет" not in text
    for name in (
        "Архивный ребёнок",
        "Архивный родитель",
        "Архивная ветка",
        "Архивный доход",
    ):
        assert name in html
    for name in (
        "Скрытый родитель",
        "Скрытый ребёнок",
        "Скрытый источник",
        "Чужой архив",
        "Чужой архивный доход",
    ):
        assert name not in html

    groups = list(response.context["category_groups"])
    assert len(groups) == 1
    assert groups[0].category == root
    assert tuple(groups[0].children) == (active_child,)
    assert list(response.context["income_sources"]) == [active_source]
    owner.budget.refresh_from_db()
    assert owner.budget.revision == revision


@pytest.fixture
def settings_page(live_server, request, client, settings):
    owner = create_user("browser_settings_example")
    root = category(owner, "Категория" * 10)
    item = child(root, "Подкатегория" * 8)
    income = source(owner, "Источник" * 12)
    client.force_login(owner)
    key = settings.SESSION_COOKIE_NAME
    cookie = {"name": key, "value": client.cookies[key].value, "url": live_server.url + "/"}

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.context.add_cookies([cookie])
            page.goto(live_server.url + "/settings/")
            page.evaluate("document.fonts.ready")
            yield page, root, item, income
        finally:
            browser.close()


@pytest.mark.browser
def test_collapsible_branch_and_inherited_color_follow_theme(settings_page):
    page, root, item, income = settings_page
    root_row = page.locator(f".category-root[data-category-id='{root.pk}']")
    child_row = page.locator(f".category-child[data-category-id='{item.pk}']")
    source_row = page.locator(f".income-row[data-source-id='{income.pk}']")
    root_icon = root_row.locator(".catalogue-icon")
    child_icon = child_row.locator(".catalogue-icon")
    source_icon = source_row.locator(".catalogue-icon")

    expect(root_row).to_be_visible()
    expect(child_row).to_be_visible()
    expect(source_row).to_be_visible()
    expect(root_icon.locator("path")).to_have_attribute("d", ICONS_BY_ID[root.icon_id]["path"])
    expect(child_icon.locator("path")).to_have_attribute("d", ICONS_BY_ID[item.icon_id]["path"])
    expect(source_icon.locator("path")).to_have_attribute("d", ICONS_BY_ID[income.icon_id]["path"])

    light_root = root_icon.evaluate("el => getComputedStyle(el).backgroundImage")
    light_source = source_icon.evaluate("el => getComputedStyle(el).backgroundImage")
    assert "linear-gradient" in light_root
    assert light_root == child_icon.evaluate("el => getComputedStyle(el).backgroundImage")
    page.get_by_role("button", name="Тёмная тема").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    dark_root = root_icon.evaluate("el => getComputedStyle(el).backgroundImage")
    dark_source = source_icon.evaluate("el => getComputedStyle(el).backgroundImage")
    assert dark_root != light_root and dark_source != light_source
    assert dark_root == child_icon.evaluate("el => getComputedStyle(el).backgroundImage")

    root_row.press("Enter")
    expect(child_row).to_be_hidden()
    expect(root_row).to_be_focused()
    root_row.press("Enter")
    expect(child_row).to_be_visible()


@pytest.mark.browser
def test_settings_controls_and_long_names_fit_narrow_viewports(settings_page):
    page, *_ = settings_page
    expect(page.get_by_role("link", name="Изменить пароль")).to_be_visible()
    expect(page.get_by_role("button", name="Выйти")).to_be_visible()
    mascot = page.locator(".settings-mascot")
    expect(mascot).to_have_attribute("src", re.compile(r"14-correction\.png"))
    assert mascot.evaluate("image => image.naturalWidth > 0")
    expect(page.locator(".settings-profile-actions .btn-quick")).to_have_count(2)
    expect(page.locator(".catalogue-archive").filter(has_text="Архив (0)")).to_have_count(2)
    for control in page.locator(".catalogue-archive").filter(has_text="Архив (0)").all():
        expect(control).to_be_enabled()
    for width in (320, 390, 1140, 1440, 1630):
        page.set_viewport_size({"width": width, "height": 844})
        for theme in ("light", "dark"):
            page.locator(f'[data-choice="{theme}"]').click()
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            for icon in page.locator(".catalogue-row .catalogue-icon").all():
                expect(icon).to_have_css("background-image", re.compile("linear-gradient.*"))
            identity = page.locator(".category-root .catalogue-identity")
            name = identity.locator("strong").bounding_box()
            spending = identity.locator(".catalogue-spending-type").bounding_box()
            assert spending["x"] == name["x"]
            assert spending["y"] >= name["y"] + name["height"]
            overflow = page.locator(
                "html, .settings-grid, .settings-grid .card, .catalogue-row"
            ).evaluate_all(
                """elements => elements.filter(el => el.scrollWidth > el.clientWidth + 1)
                    .map(el => el.className || el.tagName)"""
            )
            assert not overflow, (width, theme, overflow)

        password, logout = page.locator(".settings-profile-actions .btn").all()
        assert password.bounding_box()["width"] == pytest.approx(
            logout.bounding_box()["width"], abs=1
        )
        assert password.bounding_box()["height"] == logout.bounding_box()["height"]
        for row in page.locator(".settings-profile .settings-values > div").all():
            label = row.locator("dt").bounding_box()
            value = row.locator("dd").bounding_box()
            if width >= 1440:
                assert 0 < value["x"] - label["x"] - label["width"] <= 16
                assert value["x"] < mascot.bounding_box()["x"]
            elif width <= 390:
                assert label["x"] == value["x"]
                assert 0 <= value["y"] - label["y"] - label["height"] <= 4
            assert value["x"] + value["width"] < mascot.bounding_box()["x"]
        if width < 1000:
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            archive = page.locator("#income-archive .catalogue-archive")
            nav = page.get_by_role("navigation", name="Основная навигация")
            archive_box, nav_box = archive.bounding_box(), nav.bounding_box()
            assert 0 <= archive_box["y"]
            assert archive_box["y"] + archive_box["height"] <= nav_box["y"] + 1
