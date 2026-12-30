from datetime import date, time
from decimal import Decimal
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


def seed(user, *, included=True, name="Карта", revision=0, amount=500, in_budget=True):
    return create_account(
        user,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=amount,
        opening_date=date(2023, 1, 1),
        include_in_total=included,
        include_in_budget=in_budget,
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
    response = client.get(url, {"user_id": stranger.pk})
    assert "no-store" in response.headers["Cache-Control"]
    home = response.context["home"]
    assert home["month"] == owner.budget.local_date().strftime("%Y-%m")
    assert not home["has_accounts"] and not home["recent"]
    assert home["total"] == home["income"] == home["spending"] == home["difference"] == 0
    assert "Чужой доход" not in response.content.decode()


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


def test_transfer_to_excluded_account_reduces_budget_but_only_fee_is_spending(client, owner):
    source = seed(owner, amount=45_000)
    target = seed(owner, name="Резерв", revision=1, amount=8_000, in_budget=False)
    data = entry(source, date(2024, 1, 15), 10_000)
    data["source_id"] = data.pop("account_id")
    post_transfer(owner, **data, destination_id=target.pk, fee=100)

    totals = account_overview(owner).totals
    home = client.get("/", {"month": "2024-01"}).context["home"]
    assert home["total"] == totals.total == 52_900
    assert totals.budget == 34_900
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
    mobile = request.param == "mobile"
    if mobile:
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


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["desktop"], indirect=True)
def test_create_first_account_directly(home_page):
    page = home_page
    for key in ("envelopes", "savings", "warnings", "payments"):
        expect(page.locator(f'[data-home-placeholder="{key}"]')).to_be_visible()
    expect(page.locator('img[src*="18-savings.png"]')).to_be_visible()
    page.locator("[data-home-account]").click()
    editor = page.locator("#create-account")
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
    expect(actions.get_by_role("button", name="Распределить")).to_be_disabled()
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


@pytest.mark.browser
@pytest.mark.parametrize("home_page", ["mobile", "desktop"], indirect=True)
def test_home_refresh_details_and_month_navigation(groceries, home_page):
    page = home_page
    page.goto(page.url + "?month=2023-12")
    page.get_by_label("Следующий месяц", exact=True).click()
    expect(page.get_by_text("Январь 2024", exact=True)).to_be_visible()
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
    dialog.locator("[name=use_free]").check()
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
    page.get_by_label("Предыдущий месяц", exact=True).click()
    expect(page.get_by_text("Декабрь 2023", exact=True)).to_be_visible()
    expect(rows).to_have_count(0)
    expect(page.locator("[data-home-total]")).to_contain_text("575")
    page.get_by_label("Следующий месяц", exact=True).click()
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
    expect(page.locator(".month output")).to_have_text("Январь 2024")
    expect(page.locator("[data-home-total]")).to_contain_text("500")
    expect(page.locator("[data-home-income]")).to_have_text("0 ₽")
