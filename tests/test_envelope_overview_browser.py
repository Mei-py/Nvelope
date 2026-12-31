import os
from datetime import date, time
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key
from envelopes import funding
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.services import post_expense, preview_expense

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
CARD = "[data-envelope-card]"
GROUP = "[data-envelope-group]"
WIDTHS = (1440, 1366, 1140, 1139, 861, 860, 761, 760, 667, 390, 320)
# D363–365 examples. No funding records exist in block 1.
EXAMPLES = (
    ("required", "Ипотека", "home-house", "56", True, None),
    ("required", "ЖКХ", "home-tap", "59", False, None),
    ("required", "Интернет", "home-wifi", "27", False, None),
    ("everyday", "Продукты", "food-cart", "44", True, None),
    ("everyday", "Обслуживание автомобиля", "transport-car", "60", False, None),
    ("everyday", "Здоровье", "health-cross", "51", False, None),
    ("discretionary", "Досуг", "hobbies-popcorn", "33", False, None),
    ("discretionary", "Подарки", "gifts-gift", "62", True, None),
    ("discretionary", "Кофе с собой", "food-coffee", "53", False, None),
    ("savings", "Отпуск", "travel-island", "57", True, 60_000),
    ("savings", "Квартира", "home-key", "22", False, 2_500_000),
    ("reserve", "Подушка безопасности", "finance-insurance", "16", False, 180_000),
    ("reserve", "Ремонт", "home-hammer", "43", False, None),
)


@pytest.fixture
def owner(client):
    user = create_user("envelope_layout_example")
    client.force_login(user)
    return user


@pytest.fixture
def overview_page(live_server, request, settings, client, owner):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(reduced_motion="reduce")
            cookie = settings.SESSION_COOKIE_NAME
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            yield page, live_server.url + reverse("envelopes") + "?month=2026-04"
        finally:
            browser.close()


def populate(owner):
    for revision, (kind, name, icon, color, favorite, target) in enumerate(EXAMPLES):
        create_envelope(
            owner,
            revision=revision,
            draft=EnvelopeDraft(
                name=name,
                envelope_type=kind,
                icon_id=icon,
                color_id=color,
                is_favorite=favorite,
                target_amount=target,
            ),
        )


def resize(page, width):
    height = {1440: 960, 667: 320, 390: 844, 320: 568}.get(width, 768)
    page.set_viewport_size({"width": width, "height": height})
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width


def shared_styles(page):
    return page.evaluate("""() => {
        function styles(selector, ...keys) {
            const css = getComputedStyle(document.querySelector(selector));
            return keys.map(key => css[key]);
        }
        return {
            heading: styles("h1", "font", "lineHeight"),
            card: styles(".summary-banner", "border", "borderRadius", "boxShadow", "background"),
            title: styles(".summary-details h2", "fontSize", "fontWeight", "lineHeight"),
            layout: styles(".summary-grid", "rowGap", "columnGap"),
            action: styles(".summary-actions .btn", "minHeight", "borderRadius", "fontWeight"),
        };
    }""")


def capture(page, theme, state):
    if not (folder := os.environ.get("ENVELOPE_SCREENSHOTS")):
        return
    directory = Path(folder)
    directory.mkdir(parents=True, exist_ok=True)
    view = page.viewport_size
    device = "phone" if view["width"] == 390 else "desktop"
    # Keep the fixed phone navigation at the bottom of the full-page capture.
    page.evaluate("window.scrollTo(0, 0)")
    page.set_viewport_size(
        {**view, "height": page.evaluate("document.documentElement.scrollHeight")}
    )
    page.screenshot(
        path=directory / f"{device}-{state}-{theme}.png", full_page=True, animations="disabled"
    )
    page.set_viewport_size(view)


def check_layout(page, width, filled):
    cards = page.locator(CARD)
    assert page.locator('[data-panel-toggle="groups"]').is_visible() == (width < 1140)
    assert page.locator("nav").evaluate("n => getComputedStyle(n).position === 'fixed'") == (
        width < 1140
    )
    assert page.locator(
        ".summary-actions button, [data-fold-group], [data-envelope-card]"
    ).evaluate_all("nodes => nodes.every(node => node.scrollWidth <= node.clientWidth + 1)"), width
    if width <= 390:
        amounts = page.locator(".summary-details dd")
        expect(amounts).to_have_count(3)
        assert len({amount.bounding_box()["y"] for amount in amounts.all()}) == 1
        if width == 390 and filled:
            first = cards.first.bounding_box()
            assert first["y"] + first["height"] <= page.locator("nav").bounding_box()["y"]
    if width >= 1140 and filled:
        row = page.locator('[data-envelope-group="required"] [data-envelope-card]')
        boxes = [card.bounding_box() for card in row.all()]
        assert len(boxes) == 3 and len({box["y"] for box in boxes}) == 1
        assert max(box["width"] for box in boxes) - min(box["width"] for box in boxes) <= 1


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("filled", [False, True])
def test_overview_matches_home_in_empty_and_populated_budgets(
    request, owner, live_server, theme, filled
):
    UserPreferences.objects.update_or_create(user=owner, defaults={"theme": theme})
    if filled:
        populate(owner)
    page, url = request.getfixturevalue("overview_page")
    page.goto(live_server.url + reverse("index"))
    reference = {}
    for width in (1440, 390):
        resize(page, width)
        reference[width] = shared_styles(page)
    page.get_by_role("link", name="Конверты", exact=True).click()
    expect(page.locator("nav [aria-current=page]")).to_have_text("Конверты")
    page.goto(url)
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    expect(page.locator("form.month output")).to_have_text("Апрель 2026")
    mascot = page.locator('.summary-balance img[src*="baksik-calculator"]')
    expect(mascot).to_be_visible()
    assert mascot.evaluate("img => img.naturalWidth > 0")
    expect(page.locator(GROUP)).to_have_count(5)
    expect(page.locator(CARD)).to_have_count(len(EXAMPLES) if filled else 0)
    expect(page.locator(".summary-actions [data-create-envelope]")).to_be_enabled()
    expect(page.locator(".summary-actions button:disabled")).to_have_count(2)
    archive = page.get_by_role("link", name="Архив")
    expect(archive).to_have_attribute("href", reverse("envelope_archive") + "?month=2026-04")
    expect(archive).to_contain_text("0")
    if filled:
        reserve = page.locator('[data-envelope-group="reserve"]')
        expect(reserve.locator("progress")).to_have_count(1)
        expect(reserve.locator("article p")).to_have_text("Потрачено 0 ₽")
        expect(page.locator(f"{CARD} .envelope-star:enabled")).to_have_count(len(EXAMPLES))
        expect(page.locator(f"{CARD} [data-open-envelope]:enabled")).to_have_count(len(EXAMPLES))
        expect(page.locator(f"{CARD} h3[title='Продукты']")).to_be_visible()
        expect(page.locator(CARD).first).to_contain_text("Потрачено 0 ₽")
    else:
        expect(page.get_by_text("Конвертов пока нет")).to_be_visible()
        expect(page.locator(f"{GROUP} [data-create-envelope]:enabled")).to_have_count(5)
        expect(page.locator("[data-group-total]")).to_have_text(["0 ₽"] * 5)
        for control in (
            "[data-search]",
            "[data-panel-toggle=filters]",
            "[data-panel-toggle=sort]",
        ):
            expect(page.locator(control)).to_be_disabled()
    for width in WIDTHS:
        resize(page, width)
        check_layout(page, width, filled)
        if width in (320, 390, 1140, 1366, 1440):
            menu = page.locator("[data-panel-toggle=groups]")
            if width < 1140:
                menu.click()
            counts = page.locator("[data-pick-group]:visible .count")
            expect(counts).to_have_text(["13", "3", "3", "3", "2", "2"] if filled else ["0"] * 6)
            assert counts.evaluate_all(
                "ns => ns.every(n => n.parentElement.scrollWidth <= n.parentElement.clientWidth)"
            )
            if (
                filled
                and width in (390, 1440)
                and (folder := os.environ.get("ENVELOPE_SCREENSHOTS"))
            ):
                page.locator(".group-choices:visible").screenshot(
                    path=Path(folder) / f"groups-{width}-{theme}.png"
                )
            if width < 1140:
                page.keyboard.press("Escape")
                page.evaluate("window.scrollTo(0, 0)")
        if width in reference:
            assert shared_styles(page) == reference[width]
            capture(page, theme, "filled" if filled else "empty")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("overdraft", [False, True])
def test_allocation_warning_beside_baksik_clears_after_income(
    request, owner, allocate, live_server, theme, overdraft
):
    UserPreferences.objects.update_or_create(user=owner, defaults={"theme": theme})
    populate(owner)
    budget = owner.budget
    for kind, name, amount in (("debit", "Карта", 10000), ("savings", "Накопительный", 40000)):
        budget.refresh_from_db()
        create_account(
            owner,
            revision=budget.revision,
            name=name,
            account_type=kind,
            icon_id="finance-card",
            color_id="18",
            opening_amount=amount,
            opening_date=date(2020, 1, 1),
            creation_key=new_creation_key(),
        )
    allocate(budget.envelopes.get(name="Отпуск"), 30000)
    budget.refresh_from_db()
    account = budget.accounts.get(account_type="debit" if overdraft else "savings")
    purchase = dict(
        account_id=account.pk,
        envelope_id=budget.envelopes.get(name="Продукты").pk,
        amount=15000 if overdraft else 25000,
        defer_coverage=True,
        effective_date=budget.local_date(),
        effective_time=time(10),
        submission_key=uuid4(),
        revision=budget.revision,
    )
    confirmation = preview_expense(owner, **purchase).confirmation
    assert bool(confirmation) is overdraft
    post_expense(owner, **purchase, confirmation=confirmation)

    page, url = request.getfixturevalue("overview_page")
    page.goto(url)
    warning = page.locator(".envelope-summary .summary-balance[data-allocation-warning]")
    expect(page.locator("[data-allocation-warning]")).to_have_count(1)
    expect(warning.locator("img")).to_be_visible()
    link = warning.get_by_role("link")
    if overdraft:
        expect(warning).to_contain_text("На счёте «Карта» -5 000 ₽")
        expect(warning).not_to_contain_text("не хватает")
        expect(link).to_have_attribute("href", f"{reverse('transactions')}?account={account.pk}")
    else:
        expect(warning.locator("h2")).to_have_text("Не хватает 5 000 ₽")
        expect(warning).to_contain_text("В конвертах 30 000 ₽, на счетах 25 000 ₽")
        expect(link).to_have_attribute("href", reverse("accounts"))
    for width in (1440, 667, 390, 320):
        resize(page, width)
        link.focus()
        expect(link).to_be_focused()
        assert warning.evaluate("""el => {
            const image = el.querySelector('img').getBoundingClientRect();
            return [...el.querySelectorAll('h2, p, a')].every(node =>
                node.getBoundingClientRect().right <= image.left + 1);
        }""")
    page.goto(live_server.url + reverse("transactions"))
    page.locator("[data-open-income]").click()
    dialog = page.locator("#income-dialog")
    dialog.locator("[name=account_id]").select_option(str(account.pk))
    dialog.locator("[name=amount]").fill("5000")
    dialog.locator("[type=submit]").click()
    expect(dialog).to_be_hidden()
    page.goto(url)
    expect(page.locator("[data-allocation-warning]")).to_have_count(0)
    expect(page.locator(".summary-balance img")).to_be_visible()


def open_panel(page, panel):
    toggle = page.locator(f"[data-panel-toggle={panel}]")
    if toggle.get_attribute("aria-expanded") == "false":
        toggle.click()
    expect(page.locator(f"[data-panel={panel}]")).to_be_visible()


def test_filter_search_sort_and_reset(request, owner):
    populate(owner)
    page, url = request.getfixturevalue("overview_page")
    page.goto(url)
    resize(page, 1366)
    names = page.locator("[data-envelope-card]:visible h3")
    required = page.locator("[data-envelope-group=required] h3")
    page.locator("[data-pick-group=required]:visible").click()
    expect(names).to_have_text(["Ипотека", "ЖКХ", "Интернет"])
    for order, expected in (
        ("name-asc", ["ЖКХ", "Интернет", "Ипотека"]),
        ("name-desc", ["Ипотека", "Интернет", "ЖКХ"]),
        ("default", ["Ипотека", "ЖКХ", "Интернет"]),
    ):
        open_panel(page, "sort")
        page.locator("[data-sort]").select_option(order)
        expect(required).to_have_text(expected)
    # All real balances are still zero. Ties must not make any cards disappear.
    for order in ("balance-asc", "balance-desc"):
        open_panel(page, "sort")
        page.locator("[data-sort]").select_option(order)
        expect(names).to_have_count(3)
    open_panel(page, "filters")
    expect(page.locator("[data-type-filter]")).to_have_value("required")
    page.locator("[data-type-filter]").select_option("everyday")
    expect(page.locator("[data-pick-group=everyday]:visible")).to_have_attribute(
        "aria-pressed", "true"
    )
    page.locator("[data-favorite-filter]").check()
    page.locator("[data-balance-filter]").select_option("zero")
    expect(names).to_have_text(["Продукты"])
    expect(page.locator("[data-result-count]")).to_have_text("1")
    page.locator("[data-search]").fill("пРОд")
    expect(names).to_have_text(["Продукты"])
    page.locator("[data-search]").fill("Здоровье")
    expect(page.locator("[data-no-results]")).to_be_visible()
    page.locator("[data-no-results] [data-reset]").click()
    expect(names).to_have_count(len(EXAMPLES))
    expect(page.locator("[data-search]")).to_have_value("")
    for status in ("negative", "positive"):
        open_panel(page, "filters")
        page.locator("[data-balance-filter]").select_option(status)
        expect(page.locator("[data-no-results]")).to_be_visible()
        page.locator("[data-panel=filters] [data-reset]").click()
        expect(names).to_have_count(len(EXAMPLES))


def test_balance_filters_and_order_use_signed_kopecks(request, owner, monkeypatch):
    # Exercise nonzero display values without creating allocations before block 3.
    populate(owner)
    amounts = {"Ипотека": "1200.01", "ЖКХ": "-0.01", "Интернет": "1200.00"}

    def balances(budget):
        return {
            env.pk: Decimal(amounts[env.name]) for env in budget.envelopes.filter(name__in=amounts)
        }

    monkeypatch.setattr(funding, "balances", balances)
    page, url = request.getfixturevalue("overview_page")
    page.goto(url)
    resize(page, 390)
    open_panel(page, "filters")
    page.locator("[data-type-filter]").select_option("required")
    names = page.locator("[data-envelope-card]:visible h3")
    page.locator("[data-balance-filter]").select_option("negative")
    expect(names).to_have_text(["ЖКХ"])
    page.locator("[data-balance-filter]").select_option("positive")
    expect(names).to_have_text(["Ипотека", "Интернет"])
    page.locator("[data-balance-filter]").select_option("all")
    open_panel(page, "sort")
    page.locator("[data-sort]").select_option("balance-asc")
    expect(names).to_have_text(["ЖКХ", "Интернет", "Ипотека"])
    page.locator("[data-sort]").select_option("balance-desc")
    expect(names).to_have_text(["Ипотека", "Интернет", "ЖКХ"])
    assert page.url == url
    page.get_by_role("button", name="Следующий месяц").click()
    expect(page.locator("form.month output")).to_have_text("Май 2026")
    page.get_by_role("button", name="Предыдущий месяц").click()
    expect(page.locator("form.month output")).to_have_text("Апрель 2026")


def test_keyboard_folding_and_phone_group_menu(request, owner):
    populate(owner)
    page, url = request.getfixturevalue("overview_page")
    page.goto(url)
    resize(page, 390)
    group = page.locator("[data-envelope-group=required]")
    toggle = group.locator("[data-fold-group]")
    toggle.press("Space")
    expect(toggle).to_be_focused()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(group.locator("[data-group-body]")).to_be_hidden()
    expect(group.locator("[data-group-count]")).to_have_text("3")
    expect(group.locator("[data-group-total]")).to_have_text("0 ₽")
    toggle.press("Enter")
    fold = page.locator("[data-fold-all]:visible")
    fold.click()
    expect(page.locator("[data-group-body]:visible")).to_have_count(0)
    expect(fold).to_have_accessible_name("Развернуть все")
    fold.click()
    expect(page.locator("[data-group-body]:visible")).to_have_count(5)
    resize(page, 667)
    menu = page.locator("[data-panel-toggle=groups]")
    menu.press("Enter")
    expect(page.locator("[data-panel=groups]")).to_be_visible()
    page.keyboard.press("Escape")
    expect(menu).to_be_focused()
    expect(menu).to_have_attribute("aria-expanded", "false")
    menu.click()
    page.locator("[data-pick-group=reserve]:visible").click()
    expect(page.locator("[data-current-group]")).to_have_text("Резервные")
    expect(page.locator(f"{CARD}:visible")).to_have_count(2)
    open_panel(page, "filters")
    page.locator("[data-type-filter]").select_option("required")
    menu.press("Enter")
    picker = page.locator("[data-panel=groups]")
    selected = picker.locator("[aria-pressed=true]")
    expect(selected).to_be_focused()
    bounds = picker.bounding_box()
    option = selected.bounding_box()
    assert bounds["y"] <= option["y"]
    assert option["y"] + option["height"] <= bounds["y"] + bounds["height"]
    assert bounds["y"] + bounds["height"] <= page.locator("nav").bounding_box()["y"]
    picker.locator("[data-pick-group=reserve]").click()
    resize(page, 1366)
    expect(page.locator("[data-pick-group=reserve]:visible")).to_have_attribute(
        "aria-pressed", "true"
    )
    page.locator("[data-pick-group=all]:visible").click()
    fold.click()
    expect(page.locator("[data-group-body]:visible")).to_have_count(0)
    page.reload()
    expect(page.locator("[data-group-body]:visible")).to_have_count(5)


def test_long_names_and_kopecks(request, owner):
    name = "Я" * 100
    create_envelope(
        owner,
        revision=0,
        draft=EnvelopeDraft(
            name=name,
            envelope_type="savings",
            icon_id="travel-island",
            color_id="57",
            target_amount="9999999999.99",
        ),
    )
    page, url = request.getfixturevalue("overview_page")
    page.goto(url)
    page.locator("[data-pick-group=savings]:visible").click()
    page.evaluate("window.scrollTo(0, 0)")
    card = page.locator(CARD)
    expect(card).to_contain_text("9 999 999 999,99 ₽")
    expect(card.locator("h3")).to_have_attribute("title", name)
    colors = []
    for theme in ("light", "dark"):
        if theme == "dark":
            with page.expect_response("**/preferences/theme/"):
                page.locator("[data-choice=dark]").click()
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
        colors.append(
            card.locator(".envelope-paper stop").first.evaluate(
                "n => getComputedStyle(n).stopColor"
            )
        )
        for width in WIDTHS:
            resize(page, width)
            if width == 390:
                first = card.bounding_box()
                assert first["y"] + first["height"] <= page.locator("nav").bounding_box()["y"]
            assert card.evaluate("node => node.scrollWidth <= node.clientWidth + 1"), width
            assert card.locator("progress").bounding_box()["width"] >= 8, width
            assert card.locator(".envelope-target span").evaluate(
                "n => n.scrollWidth <= n.clientWidth + 1"
            ), width
            assert card.locator("h3").evaluate(
                "n => n.clientHeight <= 2 * parseFloat(getComputedStyle(n).lineHeight) + 1"
            ), width
    assert colors[0] != colors[1]
