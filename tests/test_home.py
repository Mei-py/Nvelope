import os
from datetime import date, time
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from django.test import Client
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from accounts.selectors import account_overview
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from envelopes.models import EnvelopeType
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.services import post_expense, post_income
from transactions.transfers import post_transfer

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("home_example")
    client.force_login(user)
    return user


def seed(user, *, included=True, name="Карта", revision=0, amount=500, kind="debit"):
    return create_account(
        user,
        name=name,
        account_type=kind,
        icon_id="finance-card",
        color_id="18",
        opening_amount=amount,
        opening_date=date(2023, 1, 1),
        include_in_total=included,
        creation_key=new_creation_key(),
        revision=revision,
    )


def entry(account, day, amount, hour=12):
    account.budget.refresh_from_db()
    return {
        "account_id": account.pk,
        "amount": amount,
        "effective_date": day,
        "effective_time": time(hour, 30),
        "revision": account.budget.revision,
        "submission_key": uuid4(),
    }


@pytest.fixture
def account(owner):
    account = seed(owner)
    account.budget.expense_categories.create(
        name="Продукты", color_id="18", icon_id="home-house", spending_type=SpendingType.EVERYDAY
    )
    return account


def test_empty_home_is_private(client, owner):
    url = reverse("index")
    assert Client().get(url).url == f"{reverse('login')}?next={url}"
    stranger = create_user("other_home_example")
    foreign = seed(stranger)
    post_income(stranger, **entry(foreign, foreign.budget.local_date(), 250), comment="Чужой доход")
    create_envelope(
        stranger,
        revision=2,
        draft=EnvelopeDraft(
            name="Чужой конверт",
            envelope_type="everyday",
            icon_id="food-cart",
            color_id="44",
            is_favorite=True,
        ),
    )
    response = client.get(url, {"user_id": stranger.pk})
    assert "no-store" in response.headers["Cache-Control"]
    home = response.context["home"]
    assert home["month"] == owner.budget.local_date().strftime("%Y-%m")
    assert not home["has_accounts"] and not home["recent"]
    assert home["total"] == home["income"] == home["spending"] == home["difference"] == 0
    assert "Чужой доход" not in response.content.decode()
    assert "Чужой конверт" not in response.content.decode()
    assert not response.context["active_envelopes"]
    assert list(response.context["favorite_slots"]) == [None] * 6


@pytest.mark.parametrize("month", ["2024-00", "2024-13", "0000-01", "2024-1", "invalid"])
def test_invalid_month(client, owner, month):
    assert client.get(reverse("index"), {"month": month}).status_code == 404


def test_month_summary_includes_all_entries_and_only_five_recent(client, owner, account):
    source = account.budget.income_sources.create(
        name="Аванс", icon_id="finance-card", color_id="18"
    )
    january = date(2024, 1, 1)
    post_income(owner, **entry(account, date(2023, 12, 31), 10))
    for hour in range(8, 12):
        post_income(owner, **entry(account, january, hour, hour))
    post_income(owner, **entry(account, january, 15, 11), income_source_id=source.pk)
    post_expense(
        owner,
        **entry(account, date(2024, 1, 31), "80.25", 7),
        category_id=account.budget.expense_categories.get().pk,
    )
    receipt = entry(account, date(2024, 2, 1), 100)
    post_income(owner, **receipt)
    post_income(owner, **receipt)  # Retry after losing the original response.
    home = client.get("/", {"month": "2024-01"}).context["home"]
    assert home["month_label"] == "Январь 2024"
    assert home["income"] == 53
    assert home["spending"] == Decimal("80.25")
    assert home["difference"] == Decimal("-27.25")
    assert [(row["name"], row["amount"]) for row in home["recent"]] == [
        ("Продукты", Decimal("-80.25")),
        ("Аванс", 15),
        ("Доход", 11),
        ("Доход", 10),
        ("Доход", 9),
    ]
    february = client.get("/", {"month": "2024-02"}).context["home"]
    assert len(february["recent"]) == 1
    assert february["income"] == february["difference"] == 100
    assert february["total"] == home["total"] == Decimal("582.75")
    history = client.get(reverse("transactions"), {"month": home["month"]})
    assert history.context["month"] == "2024-01"


@pytest.mark.parametrize("fee", [None, Decimal("10.25")])
def test_home_transfer_is_one_event_and_only_fee_is_spending(client, owner, account, fee):
    other = seed(owner, name="Для покупок", revision=1)
    day = date(2024, 1, 15)
    data = entry(account, day, 100)
    data["source_id"] = data.pop("account_id")
    post_transfer(owner, **data, destination_id=other.pk, fee=fee, comment="Покупки")
    summary = client.get("/", {"month": "2024-01"}).context["home"]
    assert summary["total"] == 1000 - (fee or 0)
    assert summary["income"] == 0
    assert summary["spending"] == (fee or 0)
    assert summary["difference"] == -(fee or 0)
    (row,) = summary["recent"]
    assert row["name"] == "Карта → Для покупок"
    assert (row["amount"], row["fee"], row["comment"]) == (100, fee, "Покупки")

    for hour in range(13, 18):
        post_income(owner, **entry(account, day, 20, hour))
    summary = client.get("/", {"month": "2024-01"}).context["home"]
    assert [item["name"] for item in summary["recent"]] == ["Доход"] * 5
    assert summary["income"] == 100
    assert summary["spending"] == (fee or 0)
    assert summary["difference"] == 100 - (fee or 0)
    february = client.get("/", {"month": "2024-02"}).context["home"]
    assert not february["recent"]
    assert february["spending"] == 0
    assert february["total"] == summary["total"]


def test_transfer_to_savings_preserves_budget_except_for_fee(client, owner):
    source = seed(owner, amount=45_000)
    target = seed(owner, name="Резерв", revision=1, amount=8_000, kind="savings")
    data = entry(source, date(2024, 1, 15), 10_000)
    data["source_id"] = data.pop("account_id")
    post_transfer(owner, **data, destination_id=target.pk, fee=100)

    totals = account_overview(owner).totals
    home = client.get("/", {"month": "2024-01"}).context["home"]
    assert home["total"] == totals.total == 52_900
    assert totals.budget == 52_900
    assert home["spending"] == 100
    assert home["income"] == 0


def test_home_retries_when_a_write_splits_the_read(client, owner, account, monkeypatch):
    from transactions import home

    original = home.home_activity

    def commit_income(budget, first, last):
        result = original(budget, first, last)
        monkeypatch.setattr(home, "home_activity", original)
        post_income(owner, **entry(account, date(2024, 1, 1), 100))
        return result

    monkeypatch.setattr(home, "home_activity", commit_income)
    summary = client.get("/", {"month": "2024-01"}).context["home"]
    assert summary["total"] == 600
    assert summary["income"] == 100
    assert len(summary["recent"]) == 1


def test_hidden_balance_still_has_account_and_monthly_activity(client, owner):
    account = seed(owner, included=False)
    post_income(owner, **entry(account, date(2024, 1, 1), 100))
    home = client.get("/", {"month": "2024-01"}).context["home"]
    assert home["has_accounts"]
    assert home["total"] == 0
    assert home["income"] == 100


@pytest.fixture
def home_page(live_server, request, settings, owner, client):
    mobile = request.param in ("mobile", "mobile-light")
    if request.param in ("mobile", "desktop-dark"):
        UserPreferences.objects.update_or_create(user=owner, defaults={"theme": "dark"})
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        width, height = (390, 844) if mobile else (1366, 768)
        page = browser.new_page(viewport={"width": width, "height": height})
        cookie = settings.SESSION_COOKIE_NAME
        page.context.add_cookies(
            [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
        )
        try:
            page.goto(live_server.url + "/")
            yield page
        finally:
            browser.close()


@pytest.fixture(params=[None, "star", "subcategory"])
def pin_first(request, owner):
    if request.param:
        create_envelope(
            owner,
            revision=0,
            draft=EnvelopeDraft(
                name="Транспорт",
                envelope_type="everyday",
                icon_id="transport-bus",
                color_id="35",
            ),
        )
    return request.param


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["desktop"], indirect=True)
def test_create_first_account_directly(pin_first, home_page):
    page = home_page
    if pin_first:
        page.locator("[data-slot-open]").first.click()
        page.locator("[data-favorite-row]").click()
        expect(page.locator("[data-slot-open]").first).to_contain_text("Транспорт")
    if pin_first == "subcategory":
        page.locator("[data-slot-open]").first.click()
        details = page.locator("#envelope-details")
        details.locator("[data-child-add]").click()
        details.locator("#subcategory-name").fill("Автобус")
        picker = details.locator("[data-child-picker]")
        picker.locator(".icon-trigger").click()
        picker.locator("[data-icon=transport-bus]").click()
        picker.locator(".icon-apply").click()
        details.locator("[data-child-apply]").click()
        expect(details.locator(".subcategory-row")).to_contain_text("Автобус")
        page.keyboard.press("Escape")
        expect(details).to_be_hidden()
    expect(page.locator("[data-home-favorites] [data-slot-open]")).to_have_count(6)
    for key in ("savings", "warnings", "payments"):
        expect(page.locator(f'[data-home-placeholder="{key}"]')).to_be_visible()
    expect(page.locator('img[src*="18-savings.png"]')).to_be_visible()
    page.locator("[data-home-account]").click()
    editor = page.locator("#create-account")
    expect(editor.locator("form")).to_have_attribute(
        "data-revision", page.locator("[data-home-favorites]").get_attribute("data-revision")
    )
    editor.locator("[name=name]").fill("Карта")
    editor.locator("[name=account_type]").select_option("debit")
    editor.locator("[name=opening_amount]").fill("500")
    editor.locator(".icon-trigger").click()
    editor.locator('[data-icon="finance-card"]').click()
    editor.locator(".icon-apply").click()
    editor.locator('[name=color_id][value="18"]').check()
    editor.locator("[type=submit]").click()
    expect(page.locator("[data-home-total]")).to_contain_text("500")
    expect(page.locator("[data-home-account]")).to_be_hidden()
    expect(page.locator("[data-home-operation]")).to_have_count(0)
    expect(page.locator(".home-actions [data-open-transfer]")).to_be_disabled()


@pytest.fixture
def two_accounts(owner, account):
    account.budget.refresh_from_db()
    seed(owner, name="Второй счёт", revision=account.budget.revision)


@pytest.mark.browser
@pytest.mark.parametrize(
    "home_page, expected_gap, expected_rows",
    [("mobile", 18, 2), ("desktop", 32, 1)],
    indirect=["home_page"],
)
def test_home_actions_and_warnings(two_accounts, home_page, expected_gap, expected_rows):
    actions = home_page.locator(".home-actions")
    expect(actions.get_by_role("button", name="Перевод")).to_be_enabled()
    expect(actions.get_by_role("button", name="Распределить")).to_be_enabled()
    warnings = home_page.locator('[data-home-placeholder="warnings"]')
    payments = home_page.locator('[data-home-placeholder="payments"]')
    expect(warnings).to_be_visible()
    expect(payments).to_be_visible()
    home_page.evaluate("document.fonts.ready")
    box = warnings.bounding_box()
    gap = payments.bounding_box()["y"] - (box["y"] + box["height"])
    assert gap == expected_gap
    buttons = actions.get_by_role("button").all()
    rows = {button.bounding_box()["y"] for button in buttons}
    assert len(rows) == expected_rows

    # The clip must start at the painted edge of the square PNG, even on wide cards.
    image = home_page.locator(".home-balance img")
    for width in (320, 390, 860, 861, 1139, 1140, 1366, 1630):
        home_page.set_viewport_size({"width": width, "height": 844})
        art = image.bounding_box()
        banner = home_page.locator(".home-balance").bounding_box()
        assert art["width"] == pytest.approx(min(art["height"], banner["width"] * 0.47), abs=1)
        expect(image).to_have_css("clip-path", "inset(0px 0px 0px 1%)")


@pytest.fixture
def groceries(owner, account):
    return create_envelope(
        owner,
        revision=account.budget.revision,
        draft=EnvelopeDraft(
            name="Продукты",
            icon_id="home-house",
            color_id="01",
            envelope_type=EnvelopeType.EVERYDAY,
        ),
    )


def test_favorites_keep_current_balances_in_past_month(client, owner, account, groceries):
    endpoint = reverse("envelope_favorite", args=[groceries.pk])
    pin = {"revision": 2, "is_favorite": "true", "target_slot": 4}
    assert client.post(endpoint, pin).status_code == 200
    post_expense(
        owner,
        **entry(account, date(2024, 5, 1), "125.50"),
        envelope_id=groceries.pk,
        defer_coverage=True,
    )
    response = client.get("/", {"month": "2023-12"})
    assert response.context["home"]["spending"] == 0
    slots = response.context["favorite_slots"]
    assert [card.id if card else None for card in slots] == [None] * 3 + [groceries.pk, None, None]
    assert slots[3].balance == Decimal("-125.50")


def capture_favorites(page, state):
    if folder := os.environ.get("HOME_FAVORITES_SCREENSHOTS"):
        theme = page.locator("html").get_attribute("data-theme")
        filename = f"{page.viewport_size['width']}-{theme}-{state}.png"
        page.screenshot(path=Path(folder) / filename, animations="disabled")


def envelope_artwork(card):
    return card.evaluate("""card => {
        const icon = getComputedStyle(card.querySelector(".envelope-icon"));
        const star = card.querySelector(".envelope-star svg");
        const style = getComputedStyle(star);
        return {
            colors: ["--flap", "--front", "--shadow"].map(key => icon.getPropertyValue(key)),
            glyph: [...card.querySelectorAll(".envelope-glyph path")].map(p => p.getAttribute("d")),
            star: [star.querySelector("path").getAttribute("d"), style.fill, style.stroke]
        };
    }""")


def assert_unique_ids(page):
    duplicates = page.locator("[id]").evaluate_all(
        "els => els.map(el => el.id).filter((id, i, ids) => id && ids.indexOf(id) !== i)"
    )
    assert not duplicates


@pytest.mark.browser
@pytest.mark.parametrize(
    "home_page", ["desktop", "desktop-dark", "mobile-light", "mobile"], indirect=True
)
def test_home_targeted_favorite_and_details(groceries, home_page):
    page = home_page
    grid = page.locator("[data-home-favorites]")
    tiles = grid.locator("[data-slot-open]")
    page.evaluate("document.fonts.ready")
    expect(tiles).to_have_count(6)
    assert_unique_ids(page)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert len({tile.bounding_box()["y"] for tile in tiles.all()}) == (
        3 if page.viewport_size["width"] == 390 else 1
    )
    target = grid.locator('[data-slot="4"]')
    target.locator("[data-slot-open]").press("Enter")
    picker = page.locator("dialog[data-favorite-picker]")
    search = picker.locator("[type=search]")
    search.fill("путешествия")
    rows = picker.locator("[data-favorite-row]")
    expect(rows.filter(visible=True)).to_have_count(0)
    search.fill("РОДУ")
    expect(rows.filter(visible=True)).to_have_count(1)
    capture_favorites(page, "picker")
    rows.filter(visible=True).press("Enter")
    expect(picker).to_be_hidden()
    expect(target).to_contain_text("Продукты")
    expect(target).to_contain_text("0 ₽")
    expect(grid.locator("[data-slot-star]:visible")).to_have_count(1)
    assert_unique_ids(page)
    artwork = envelope_artwork(target)
    page.reload()
    expect(target).to_contain_text("Продукты")
    assert_unique_ids(page)
    assert envelope_artwork(target) == artwork
    home = page.url
    grid.get_by_role("link").click()
    card = page.locator(f'[data-envelope-card="{groceries.pk}"]')
    expect(card).to_be_visible()
    assert envelope_artwork(card) == artwork
    page.goto(home)
    grid.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
    capture_favorites(page, "grid")
    tiles.nth(1).click()
    expect(picker).to_be_visible()
    expect(rows.filter(visible=True)).to_have_count(0)
    page.keyboard.press("Escape")
    target.locator("[data-slot-open]").click()
    details = page.locator("#envelope-details")
    expect(details.locator("[data-name]").first).to_have_text("Продукты")
    expect(details.locator("[data-top-up]")).to_be_enabled()
    expect(details.locator("[data-add-expense]")).to_be_visible()
    expect(details.locator("[data-add-expense]")).to_have_attribute(
        "href", reverse("transactions") + f"?expense_envelope={groceries.pk}"
    )
    capture_favorites(page, "details")
    page.keyboard.press("Escape")
    target.locator("[data-slot-star]").click()
    expect(grid.locator("[data-slot-star]:visible")).to_have_count(0)
    grid.locator("[data-manage-favorites]").click()
    rows.filter(has_text="Продукты").click()
    expect(grid.locator('[data-slot="1"]')).to_contain_text("Продукты")
    page.keyboard.press("Escape")
    tiles.first.click()
    destination = page.url.rstrip("/") + reverse("allocation") + f"?envelope={groceries.pk}"
    details.locator("[data-top-up]").click()
    expect(page).to_have_url(destination)
    assert not page.page_errors()


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["desktop", "mobile"], indirect=True)
def test_favorite_cross_page_archive_and_restore(groceries, home_page):
    page = home_page
    home = page.url
    panel = page.locator("[data-home-favorites]")
    fourth = panel.locator('[data-slot="4"]')
    fourth.locator("[data-slot-open]").click()
    page.locator("[data-favorite-row]").click()
    expect(fourth).to_contain_text(groceries.name)
    panel.get_by_role("link").click()
    card = page.locator("[data-envelope-card]").filter(has_text=groceries.name)
    star = card.locator(".envelope-star")
    expect(star).to_have_attribute("aria-pressed", "true")
    star.click()
    expect(star).to_have_attribute("aria-pressed", "false")
    star.click()
    expect(star).to_have_attribute("aria-pressed", "true")
    page.goto(home)
    first = panel.locator('[data-slot="1"]')
    expect(first).to_contain_text(groceries.name)
    expect(fourth.locator("[data-slot-star]")).to_be_hidden()
    first.locator("[data-slot-open]").click()
    page.locator("#envelope-details [data-archive]").click()
    confirm = page.locator("#envelope-lifecycle button[type=submit]")
    with page.expect_navigation():
        confirm.click()
    expect(panel.locator("[data-slot-star]:visible")).to_have_count(0)
    expect(page.locator("[data-favorite-row]")).to_have_count(0)
    panel.get_by_role("link").click()
    page.get_by_role("link", name="Архив").click()
    page.locator(".archive-restore").click()
    with page.expect_navigation():
        confirm.click()
    page.goto(home)
    expect(panel.locator("[data-slot-star]:visible")).to_have_count(0)
    fourth.locator("[data-slot-open]").click()
    expect(page.locator("[data-favorite-row]")).to_contain_text(groceries.name)
    assert not page.page_errors()


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["desktop"], indirect=True)
def test_favorite_cross_page_pending_details(groceries, home_page):
    page = home_page
    panel = page.locator("[data-home-favorites]")
    tiles = panel.locator("[data-slot-open]")
    tiles.first.click()
    picker = page.locator("[data-favorite-picker]")
    picker.locator("[data-favorite-row]").click()
    expect(tiles.first).to_contain_text(groceries.name)
    expect(tiles.first).to_have_accessible_description("0 ₽")
    endpoint = "**" + reverse("envelope_details", args=[groceries.pk])
    pending = []
    page.route(endpoint, pending.append, times=1)
    with page.expect_request(endpoint):
        tiles.first.click()
    expect(panel).to_have_attribute("aria-busy", "true")
    tiles.nth(1).click()
    expect(picker).to_be_hidden()
    panel.locator("[data-manage-favorites]").click()
    expect(picker).to_be_hidden()
    pending.pop().continue_()
    details = page.locator("#envelope-details")
    expect(details).to_be_visible()
    expect(details.locator("[data-name]").first).to_have_text(groceries.name)
    assert not [error.stack for error in page.page_errors()]


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["desktop"], indirect=True)
def test_favorite_cross_page_cancelled_income(groceries, home_page):
    page = home_page
    tile = page.locator("[data-slot-open]").first
    tile.click()
    page.locator("[data-favorite-row]").click()
    expect(tile).to_contain_text(groceries.name)
    page.locator("[data-open-income]").click()
    income = page.locator("#income-dialog")
    income.locator("[name=amount]").fill("250")
    income.get_by_role("button", name="Все источники").click()
    income.get_by_label("Поиск источника").fill("Премия")
    income.get_by_role("button", name="Создать источник").click()
    source = page.locator("#source-dialog")
    source.locator(".icon-trigger").click()
    source.locator('[data-icon="finance-card"]').click()
    source.locator(".icon-apply").click()
    source.locator('[name=color_id][value="18"]').check()
    source.locator("[type=submit]").click()
    expect(income.get_by_role("button", name="Премия")).to_have_attribute("aria-pressed", "true")
    income.get_by_role("button", name="Отмена").click()
    with page.expect_navigation():
        page.locator("#discard-dialog [value=confirm]").click()
    expect(page.locator("[data-home-total]")).to_contain_text("500 ₽")
    tile.click()
    details = page.locator("#envelope-details")
    expect(details).to_be_visible()
    expect(details.locator("[data-name]").first).to_have_text(groceries.name)
    assert not [error.stack for error in page.page_errors()]


@pytest.fixture
def full_grid(owner, allocate):
    account = seed(owner, amount=100_000)
    cards = []
    for i, (name, icon, color) in enumerate(
        [
            ("Продукты", "food-cart", "54"),
            ("Транспорт", "transport-bus", "35"),
            ("Досуг", "transport-ticket", "04"),
            ("Здоровье", "health-heart", "19"),
            ("Дом и бытовые покупки", "home-house", "44"),
            ("Отпуск", "transport-plane", "68"),
            ("Подарки", "gifts-gift", "09"),
        ]
    ):
        cards.append(
            create_envelope(
                owner,
                revision=i + 1,
                draft=EnvelopeDraft(
                    name=name,
                    icon_id=icon,
                    color_id=color,
                    envelope_type="everyday",
                    is_favorite=i < 6,
                ),
            )
        )
    for card, amount in zip(cards, [15000, 5000, 0, 0, 6000, 32000, 0], strict=True):
        if amount:
            allocate(card, amount)
    post_expense(
        owner,
        **entry(account, date(2024, 5, 1), 500),
        envelope_id=cards[2].pk,
        defer_coverage=True,
    )
    return cards


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["desktop", "mobile"], indirect=True)
def test_full_home_favorites_warning_and_reallocation(full_grid, home_page):
    page = home_page
    panel = page.locator("[data-home-favorites]")
    page.evaluate("document.fonts.ready")
    panel.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
    expect(panel.locator(".favorite-deficit")).to_contain_text("500")
    expect(panel.locator("[data-slot-star]:visible")).to_have_count(6)
    capture_favorites(page, "full")
    panel.locator("[data-manage-favorites]").click()
    picker = page.locator("[data-favorite-picker]")
    picker.locator("[data-favorite-row]").filter(has_text="Подарки").click()
    expect(picker.locator("[role=alert]")).to_contain_text("Сначала сними одну звёздочку")
    capture_favorites(page, "limit")
    page.keyboard.press("Escape")
    expect(panel.locator("[data-slot-open] b")).to_have_text([card.name for card in full_grid[:6]])
    panel.locator("[data-slot-open]").first.click()
    page.locator("#envelope-details [data-reallocate]").click()
    expect(page.locator("#move-source")).to_contain_text("Продукты")
    page.locator("#move-add").click()
    page.locator(f'#move-picker button[data-id="{full_grid[1].pk}"]').click()
    page.locator("[data-move-row] input").fill("1000")
    page.locator("#move-save").click()
    expect(panel.locator('[data-slot="1"]')).to_contain_text("14 000 ₽")
    expect(panel.locator('[data-slot="2"]')).to_contain_text("6 000 ₽")
    assert not page.page_errors()


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["desktop", "mobile"], indirect=True)
def test_create_from_home_slot(home_page):
    page = home_page
    grid = page.locator("[data-home-favorites]")
    target = grid.locator('[data-slot="4"]')
    editor = page.locator("#home-envelope-editor")
    switch = editor.locator("[name=is_favorite]")
    for name in ("", "Досуг", "Отпуск"):
        target.locator("[data-slot-open]").click()
        page.locator("[data-favorite-picker] [data-create-envelope]").click()
        expect(switch).to_be_checked()
        if not name:
            page.keyboard.press("Escape")
            expect(editor).to_be_hidden()
            expect(grid.locator("[data-slot-star]:visible")).to_have_count(0)
            continue
        editor.locator("[name=name]").fill(name)
        editor.locator("[name=envelope_type]").select_option("everyday")
        editor.locator(".icon-trigger").click()
        editor.locator("[data-icon=food-dining]").click()
        editor.locator(".icon-apply").click()
        editor.locator('[name=color_id][value="22"]').check()
        if name == "Досуг":
            switch.uncheck()
        capture_favorites(page, "create-" + ("on" if name == "Отпуск" else "off"))
        editor.locator("[type=submit]").click()
        expect(editor).to_be_hidden()
        if name == "Досуг":
            expect(grid.locator("[data-slot-star]:visible")).to_have_count(0)
    expect(target).to_contain_text("Отпуск")
    expect(grid.locator("[data-slot-star]:visible")).to_have_count(1)
    grid.get_by_role("link", name="Все конверты").click()
    for name, state in (("Досуг", "false"), ("Отпуск", "true")):
        card = page.locator("[data-envelope-card]").filter(has_text=name)
        expect(card.locator(".envelope-star")).to_have_attribute("aria-pressed", state)


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["desktop", "mobile"], indirect=True)
def test_favorite_cross_page_purchase(full_grid, home_page):
    page = home_page
    home = page.url
    first = page.locator('[data-home-favorites] [data-slot="1"]')
    first.locator("[data-slot-open]").click()
    page.locator("#envelope-details [data-add-expense]").click()
    dialog = page.locator("#expense-dialog")
    expect(dialog.locator("[data-choice]")).to_contain_text(full_grid[0].name)
    dialog.locator("[name=amount]").fill("125")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    expect(dialog).to_be_hidden()
    page.goto(home)
    expect(first).to_contain_text("14 875 ₽")
    expect(page.locator("[data-home-total]")).to_contain_text("99 375 ₽")
    assert not page.page_errors()


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["mobile", "desktop"], indirect=True)
def test_home_refresh_details_and_month_navigation(groceries, home_page):
    page = home_page
    page.goto(page.url + "?month=2023-12")
    month = page.locator("form.month")
    month.get_by_label("Следующий месяц", exact=True).click()
    expect(month.locator("output")).to_have_text("Январь 2024")
    page.locator("[data-open-income]").first.click()
    dialog = page.locator("#income-dialog")
    dialog.locator("[name=amount]").fill("200")
    dialog.get_by_role("button", name="Доп. настройки").click()
    dialog.locator("[name=effective_date]").fill("2024-01-02")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    expect(page.locator("[data-home-income]")).to_contain_text("200")
    expect(page.locator("[data-home-total]")).to_contain_text("700")

    page.locator("[data-open-expense]").first.click()
    dialog = page.locator("#expense-dialog")
    dialog.locator("[name=amount]").fill("125")
    dialog.locator(".expense-results button").first.click()
    dialog.get_by_role("button", name="Доп. настройки").click()
    dialog.locator("[name=effective_date]").fill("2024-01-03")
    dialog.locator("[name=effective_time]").fill("11:30")
    dialog.locator("[name=comment]").fill("Обед")
    dialog.locator("[data-use-free]").check()
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    expect(page.locator("[data-home-spending]")).to_contain_text("125")
    expect(page.locator("[data-home-difference]")).to_contain_text("75")
    expect(page.locator("[data-home-total]")).to_contain_text("575")
    expect(page.locator(".toast [role=status]")).to_have_text("Расход сохранён")
    rows = page.locator("[data-home-operation]")
    expect(rows).to_have_count(2)
    expect(rows.last).to_contain_text("Доход")
    expect(rows.first).to_contain_text("Продукты")
    expect(rows.first).to_contain_text("125")
    for text in ("Карта", "11:30", "Обед"):
        expect(rows.first).not_to_contain_text(text)
    rows.first.click()
    details = page.locator("[data-home-details]:visible")
    for text in ("Карта", "11:30", "Обед", "2024"):
        expect(details).to_contain_text(text)
    for text in ("Редактировать", "Удалить"):
        expect(details.get_by_role("button", name=text, exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    expect(details).to_be_hidden()
    expect(page.get_by_role("link", name="Все операции")).to_have_attribute(
        "href", reverse("transactions") + "?month=2024-01"
    )
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    month.get_by_label("Предыдущий месяц", exact=True).click()
    expect(month.locator("output")).to_have_text("Декабрь 2023")
    expect(rows).to_have_count(0)
    expect(page.locator("[data-home-total]")).to_contain_text("575")
    month.get_by_label("Следующий месяц", exact=True).click()
    expect(rows).to_have_count(2)
    page.get_by_role("link", name="Все операции").click()
    expect(page.locator("[data-period-controls]")).to_have_attribute(
        "data-current-month", "2024-01"
    )
    expect(page.locator("#history-form [name=account]")).to_have_value("")
    expect(page.locator("[data-row]")).to_have_count(2)
    expect(page.locator("[data-row]").first).to_contain_text("Обед")


@pytest.fixture
def january_income(owner, account):
    return post_income(owner, **entry(account, date(2024, 1, 15), 200))


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["mobile"], indirect=True)
def test_home_edit_then_delete_preserves_month_and_refreshes_summary(january_income, home_page):
    page = home_page
    page.goto(page.url + "?month=2024-01")
    row = page.locator("[data-home-operation]")
    row.click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_role("button", name="Редактировать", exact=True).click()
    expect(dialog.locator("[name=comment]")).to_be_hidden()
    dialog.get_by_role("button", name="Доп. настройки").click()
    expect(dialog.locator("[name=effective_date]")).to_be_visible()
    dialog.locator("[name=comment]").fill("Премия за январь")
    dialog.get_by_role("button", name="Доп. настройки").click()
    dialog.locator("[name=amount]").fill("350")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    dialog.get_by_role("button", name="Подтвердить", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(row).to_have_count(1)
    expect(row).to_contain_text("350")
    expect(page.locator("[data-home-total]")).to_contain_text("850")
    expect(page.locator("[data-home-income]")).to_contain_text("350")
    row.click()
    dialog.get_by_role("button", name="Редактировать", exact=True).click()
    expect(dialog.locator("[name=comment]")).to_be_visible()
    expect(dialog.locator("[name=comment]")).to_have_value("Премия за январь")
    dialog.get_by_role("button", name="Удалить", exact=True).click()
    expect(dialog.locator("[data-deleting]")).to_be_visible()
    dialog.get_by_role("button", name="Удалить", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(row).to_have_count(0)
    expect(page.locator("form.month output")).to_have_text("Январь 2024")
    expect(page.locator("[data-home-total]")).to_contain_text("500")
    expect(page.locator("[data-home-income]")).to_have_text("0 ₽")
