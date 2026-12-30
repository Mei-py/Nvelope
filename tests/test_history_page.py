import os
from datetime import date, time
from io import StringIO
from pathlib import Path
from uuid import uuid4

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.reconciliation import post_reconciliation
from transactions.services import post_expense, post_income
from transactions.transfers import post_transfer

pytestmark = pytest.mark.django_db(transaction=True)
URL = "/transactions/"
RESULTS = URL + "history/"
APRIL = "2024-04"


@pytest.fixture
def owner(client):
    user = create_user("history_page")
    client.force_login(user)
    return user


def account(user, name):
    user.budget.refresh_from_db()
    return create_account(
        user,
        name=name,
        account_type="debit",
        icon_id="finance-wallet",
        color_id="18",
        opening_amount=0,
        opening_date=date(2024, 4, 1),
        creation_key=new_creation_key(),
        revision=user.budget.revision,
    )


def movement(card, amount, day, at):
    card.budget.refresh_from_db()
    return dict(
        account_id=card.pk,
        amount=amount,
        effective_date=date(2024, 4, day),
        effective_time=at,
        revision=card.budget.revision,
        submission_key=uuid4(),
    )


@pytest.fixture
def april(owner):
    card = account(owner, "Основной")
    reserve = account(owner, "Копилка")
    salary = owner.budget.income_sources.create(
        name="Зарплата", icon_id="finance-wallet", color_id="17"
    )
    post_income(owner, **movement(card, 8000, 9, time(10)), income_source_id=salary.pk)
    data = movement(card, 3000, 9, time(16, 20))
    data["source_id"] = data.pop("account_id")
    post_transfer(owner, **data, destination_id=reserve.pk, fee=50)
    for name, icon, color, price, at, comment in [
        ("Продукты", "food-cart", "42", 1500, time(18, 30), ""),
        ("Бытовая химия", "home-broom", "28", 500, time(15, 20), ""),
        ("Транспорт", "transport-bus", "26", 500, time(9, 15), "Проездной"),
    ]:
        category = owner.budget.expense_categories.create(
            name=name, color_id=color, icon_id=icon, spending_type=SpendingType.EVERYDAY
        )
        post_expense(
            owner, **movement(card, price, 10, at), category_id=category.pk, comment=comment
        )
    return card


def test_history_requires_login_csrf_and_own_account(client, owner):
    assert Client().get(URL).status_code == 302
    assert Client().post(RESULTS).status_code == 302
    assert client.get(RESULTS).status_code == 405
    guarded = Client(enforce_csrf_checks=True)
    guarded.force_login(owner)
    assert guarded.post(RESULTS, {"month": APRIL}).status_code == 403
    foreign = account(create_user("history_elsewhere"), "Скрытый")
    assert client.get(URL, {"account": foreign.pk}).status_code == 404
    assert client.post(RESULTS, {"month": APRIL, "account": foreign.pk}).status_code == 404
    empty = client.get(URL)
    assert empty.context["month"] == owner.budget.local_date().strftime("%Y-%m")
    assert not empty.context["history"].days
    assert "Скрытый" not in empty.content.decode()


def test_month_combined_filters_and_invalid_requests(client, april):
    response = client.get(URL, {"month": APRIL, "account": april.pk})
    assert "no-store" in response["Cache-Control"]
    assert response.context["history"].totals.debits == 5550
    category = april.budget.expense_categories.get(name="Транспорт")
    filters = dict(
        start="2024-04-10",
        end="2024-04-10",
        q="пРОЕзд",
        account=april.pk,
        label=f"category:{category.pk}",
        kind="expense",
        min_amount="500,00",
        max_amount="500",
    )
    for _ in range(2):
        response = client.post(RESULTS, filters)
        assert response.status_code == 200
        assert "no-store" in response["Cache-Control"]
        result = response.context["history"]
        (day,) = result.days
        (row,) = day.rows
        assert row.comment == "Проездной"
        assert result.totals.spending == 500
    for invalid in [
        {"min_amount": "501", "max_amount": "500"},
        {"start": "2024-04-10", "end": "2024-04-09"},
        {"kind": "unknown"},
    ]:
        response = client.post(RESULTS, invalid)
        assert response.status_code == 400
        assert response.json()["error"]
    response = client.post(RESULTS, {"month": APRIL, "cursor": "broken"})
    assert response.status_code == 409
    assert response.json()["code"] == "invalid_cursor"


@pytest.fixture
def history_page(live_server, request, settings, client, owner):
    if "theme" in request.fixturenames:
        theme = request.getfixturevalue("theme")
        UserPreferences.objects.update_or_create(user=owner, defaults={"theme": theme})
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        page = browser.new_page()
        cookie = settings.SESSION_COOKIE_NAME
        page.context.add_cookies(
            [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
        )
        try:
            yield page, live_server.url + URL + "?month=" + APRIL
        finally:
            browser.close()


def check_history_geometry(page, width):
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    mascot = page.locator(".history-banner img.history-mascot")
    expect(mascot).to_be_visible()
    assert mascot.get_attribute("src").split("?")[0].endswith("/transactions/21-receipt.png")
    assert mascot.evaluate("img => img.naturalWidth > 0")
    art = mascot.bounding_box()
    assert art["width"] >= 60 and art["height"] >= 60
    assert art["x"] + art["width"] <= width
    hero = page.locator(".summary-banner").bounding_box()
    summary = page.locator("[data-summary]").bounding_box()
    if width > 860:
        assert hero["height"] == summary["height"]
        assert summary["x"] + summary["width"] < hero["x"]
    else:
        assert summary["y"] - hero["y"] - hero["height"] == pytest.approx(18, abs=1)
    if width >= 1280:
        assert 260 <= hero["height"] <= 280
        assert 230 <= art["height"] <= 260
    assert art["x"] + art["width"] <= page.locator("[data-difference]").bounding_box()["x"] + 1

    def amount_edge(kind):
        return page.locator(f"[data-kind={kind}] .history-amount strong").first.evaluate(
            "node => node.getBoundingClientRect().right"
        )

    expense = amount_edge("expense")
    transfer = amount_edge("transfer")
    income = amount_edge("income")
    columns = page.locator(".history-columns")
    if width <= 800:
        expect(columns).to_be_hidden()
        assert abs(expense - income) < 2 and abs(transfer - income) < 2
    else:
        expect(columns).to_be_visible()
        expect(columns.locator("span")).to_have_text(
            ["Время", "Операция", "Счёт", "Расходы", "Доходы"]
        )
        assert expense < transfer < income
    for day in page.locator(".history-day").all():
        card = page.locator(".history-list") if width > 800 else day.locator("..")
        inset = card.evaluate("node => parseFloat(getComputedStyle(node).paddingInlineStart)")
        assert day.bounding_box()["width"] == pytest.approx(
            card.bounding_box()["width"] - 2 - 2 * inset, abs=1
        )
        net = day.locator("[data-day-net]")
        expect(net).to_be_visible()
        right = net.evaluate("node => node.getBoundingClientRect().right")
        if width <= 800:
            assert abs(right - income) < 5
        else:
            expected = expense if net.inner_text().startswith("-") else income
            assert abs(right - expected) < 2


def check_layout(page, device, theme, state):
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if folder := os.environ.get("HISTORY_SCREENSHOTS"):
        directory = Path(folder)
        directory.mkdir(parents=True, exist_ok=True)
        page.screenshot(
            path=directory / f"{device}-{theme}-{state}.png", full_page=True, animations="disabled"
        )


@pytest.mark.browser
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("device", ["desktop", "mobile"])
def test_history_layout_filters_and_reset(owner, april, history_page, theme, device):
    page, url = history_page
    if device == "mobile":
        widths, height = (320, 560, 800, 390), 844
    else:
        widths, height = (801, 860, 861, 1024, 1440), 900
    page.goto(url)
    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    rows = page.locator("[data-row]")
    expect(rows).to_have_count(5)
    expect(rows.first).to_contain_text("Продукты")
    expect(rows.nth(3)).to_contain_text("Комиссия")
    expect(page.locator(".history-day")).to_have_text(["10 апреля -2 500 ₽", "9 апреля +7 950 ₽"])
    net = page.locator(".history-day > [data-day-net]")
    expect(net).to_have_text(["-2 500 ₽", "+7 950 ₽"])
    expect(page.locator("[data-day-net].history-negative")).to_have_text("-2 500 ₽")
    expect(page.locator("[data-day-net].history-credit")).to_have_text("+7 950 ₽")
    expect(page.locator("[data-filters]")).to_be_hidden()
    for width in widths:
        page.set_viewport_size({"width": width, "height": height})
        check_history_geometry(page, width)
        assert page.locator(".history-summary dd").evaluate_all(
            "nodes => nodes.every(n => n.clientHeight < 1.5 * parseFloat(getComputedStyle(n).fontSize))"
        )
    check_layout(page, device, theme, "collapsed")
    page.locator("[data-toggle-filters]").click()
    form = page.locator("#history-form")
    if device == "mobile":
        for width in (320, 560, 390):
            page.set_viewport_size({"width": width, "height": height})
            kind, account, label, low, high, reset = [
                node.bounding_box()
                for node in form.locator("#history-filters :is(select, input, [data-reset])").all()
            ]
            assert kind["y"] == account["y"] < label["y"] < low["y"] == high["y"] < reset["y"]
            assert kind["x"] == label["x"] == low["x"] == reset["x"]
            assert account["x"] == pytest.approx(high["x"], abs=1)
            for box in (kind, account, low, high):
                assert box["width"] == pytest.approx((label["width"] - 12) / 2, abs=1)
            assert reset["width"] == label["width"]
            assert form.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    form.locator("[name=kind]").select_option("expense")
    expect(rows).to_have_count(3)
    form.locator("[name=account]").select_option(str(april.pk))
    expect(page.locator("[data-filter-count]")).to_have_text("2")
    expect(page.locator("[data-day]")).to_have_count(1)
    expect(page.locator("[data-summary]")).to_contain_text("2 500")
    expect(page.locator("[data-difference]")).to_have_text("-2 500 ₽")
    expect(net).to_have_text(["-2 500 ₽"])
    expect(page.locator(".history-columns span").last).to_have_text("Поступления")
    if device == "desktop":
        expect(page.locator(".history-columns span")).to_have_text(
            ["Время", "Операция", "Счёт", "Списания", "Поступления"]
        )
    check_layout(page, device, theme, "expanded")
    form.locator("[name=kind]").select_option("transfer")
    expect(form.locator("[name=label]")).to_be_hidden()
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text("Копилка")
    expect(rows.locator(".history-amount")).to_have_attribute("data-side", "debit")
    expect(net).to_have_text(["-3 050 ₽"])
    form.locator("[name=account]").select_option(label="Копилка")
    expect(net).to_have_text(["+3 000 ₽"])
    expect(rows.locator(".history-amount")).to_have_attribute("data-side", "credit")
    form.locator("[data-clear-choice=account]").click()
    expect(form.locator("[name=account]")).to_have_value("")
    expect(form.locator("[name=kind]")).to_have_value("transfer")
    expect(net).to_have_text(["-50 ₽"])
    page.locator("[data-reset]").click()
    expect(rows).to_have_count(5)
    expect(page.locator("[data-filter-count]")).to_be_hidden()
    form.locator("[name=q]").fill("ПРОЕЗД")
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text("Транспорт")
    expect(net).to_have_text(["-500 ₽"])
    assert page.url == url


@pytest.fixture
def reserve(april):
    return april.budget.accounts.get(name="Копилка")


@pytest.mark.browser
@pytest.mark.parametrize("width", [390, 1366])
def test_account_card_opens_current_month_with_separate_edit_and_visibility(
    reserve, live_server, history_page, width
):
    page, _ = history_page
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(live_server.url + reverse("accounts"))
    card = page.get_by_role("article").filter(has_text=reserve.name)
    check_layout(page, str(width), "accounts", "cards")
    card.get_by_role("button", name="Скрыть баланс счёта «Копилка»").click()
    expect(card).not_to_contain_text("3 000")
    card.get_by_role("button", name="Редактировать счёт «Копилка»").click()
    editor = page.locator("#create-account")
    expect(editor.locator("[name=name]")).to_have_value(reserve.name)
    page.keyboard.press("Escape")
    expect(editor).to_be_hidden()
    history = card.get_by_role("link", name="Операции по счёту «Копилка»")
    if width == 390:
        history.click()
    else:
        history.press("Enter")
    expect(page.locator("[data-period-controls]")).to_have_attribute(
        "data-current-month", reserve.budget.local_date().strftime("%Y-%m")
    )
    expect(page.locator("#history-form [name=account]")).to_have_value(str(reserve.pk))
    expect(page.locator("[data-clear-account]")).to_have_text(reserve.name)
    page.get_by_label("Предыдущий месяц", exact=True).click()
    expect(page.locator("[data-period-controls]")).not_to_have_attribute(
        "data-current-month", reserve.budget.local_date().strftime("%Y-%m")
    )
    expect(page.locator("#history-form [name=account]")).to_have_value(str(reserve.pk))


@pytest.fixture
def mapped_april(april):
    report = StringIO()
    call_command("map_expense_categories", budget=april.budget_id, stdout=report)
    digest = report.getvalue().splitlines()[-1]
    call_command("map_expense_categories", budget=april.budget_id, apply=digest)
    return april


@pytest.fixture
def posted_purchase(owner):
    card = account(owner, "Основной")
    post_income(owner, **movement(card, 1000, 9, time(10)))
    card.budget.refresh_from_db()
    envelope = create_envelope(
        owner,
        revision=card.budget.revision,
        draft=EnvelopeDraft(
            name="Продукты",
            envelope_type="everyday",
            icon_id="food-cart",
            color_id="17",
            subcategories=[dict(name="Рынки", icon_id="food-basket", archived=False)],
        ),
    )
    return post_expense(
        owner, **movement(card, 200, 10, time(15)), envelope_id=envelope.pk, use_free=True
    )


@pytest.mark.browser
def test_correction_saves_child_on_new_expense(posted_purchase, history_page):
    page, url = history_page
    page.goto(url)
    row = page.locator("[data-row][data-kind=expense]")
    row.click()
    dialog = page.locator("#operation-detail")
    choice = dialog.locator(".expense-purpose [data-choice]")
    choice.click()
    picker = dialog.locator("#correction-picker")
    child = picker.locator(".expense-results .expense-child")
    expect(child).to_contain_text("Рынки")
    expect(child).to_contain_text("Продукты")
    picker.locator("input[type=search]").fill("рын")
    expect(picker.locator(".expense-results button")).to_have_count(1)
    child.click()
    expect(choice).to_contain_text("Рынки")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    dialog.get_by_role("button", name="Подтвердить", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(row).to_contain_text("Рынки")
    row.click()
    expect(choice).to_contain_text("Рынки")


@pytest.mark.browser
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [390, 1366])
def test_history_edit_and_delete_expense_keep_account_filter(
    mapped_april, history_page, width, theme
):
    april = mapped_april
    page, url = history_page
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(f"{url}&account={april.pk}")
    rows = page.locator("[data-row]")
    purchase = rows.filter(has_text="Продукты")
    purchase.click()
    dialog = page.get_by_role("dialog")
    purpose = dialog.locator(".expense-purpose")
    expect(purpose.get_by_text("Конверт", exact=True)).to_be_visible()
    choice = purpose.locator("[data-choice]")
    expect(choice).to_contain_text("Продукты")
    choice.click()
    picker = dialog.locator("#correction-picker")
    search = picker.locator("input[type=search]")
    expect(search).to_be_focused()
    results = picker.locator(".expense-results button")
    expect(results).to_have_count(3)
    expect(results.locator("svg")).to_have_count(3)
    expect(choice).to_have_attribute("aria-expanded", "true")
    search.fill("ТРАНС")
    choice.click()
    expect(choice).to_have_attribute("aria-expanded", "false")
    expect(picker).to_be_hidden()
    expect(choice).to_contain_text("Продукты")
    choice.click()
    expect(search).to_have_value("")
    expect(results).to_have_count(3)
    search.press("Escape")
    expect(picker).to_be_hidden()
    expect(choice).to_be_focused()
    choice.click()
    expect(search).to_be_focused()
    check_layout(page, str(width), theme, "expense-purpose")
    assert picker.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    search.fill("нет такого конверта")
    expect(results).to_have_count(0)
    search.fill("ТРАНС")
    expect(results).to_have_count(1)
    results.click()
    expect(choice).to_contain_text("Транспорт")
    choice.click()
    search.fill("прод")
    search.press("Enter")
    expect(choice).to_contain_text("Продукты")
    expect(choice).to_be_focused()
    expect(dialog.locator("[name=account_id]")).to_have_value(str(april.pk))
    settings = dialog.get_by_role("button", name="Доп. настройки")
    day = dialog.locator("[name=effective_date]")
    clock = dialog.locator("[name=effective_time]")
    comment = dialog.locator("[name=comment]")
    expect(settings).to_have_attribute("aria-expanded", "false")
    for field in (day, clock, comment):
        expect(field).to_be_hidden()
    expect(dialog.locator("[data-details]")).to_be_hidden()
    check_layout(page, str(width), theme, "expense-editor")
    settings.click()
    expect(day).to_have_value("2024-04-10")
    expect(clock).to_have_value("18:30")
    comment.fill("Покупки на неделю")
    settings.click()
    dialog.locator("[name=amount]").fill("1200")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    dialog.get_by_role("button", name="Подтвердить", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(rows).to_have_count(5)
    expect(purchase).to_contain_text("1 200 ₽")
    expect(page.locator("[data-day-net]").first).to_have_text("-2 200 ₽")
    expect(page.locator("[data-summary]")).to_contain_text("2 250 ₽")
    purchase.click()
    expect(settings).to_have_attribute("aria-expanded", "true")
    expect(comment).to_be_visible()
    expect(comment).to_have_value("Покупки на неделю")
    expect(day).to_have_value("2024-04-10")
    expect(clock).to_have_value("18:30")
    day.fill("")
    settings.click()
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    expect(day).to_be_focused()
    dialog.locator("[name=amount]").fill("900")
    dialog.get_by_role("button", name="Удалить", exact=True).click()
    expect(dialog.locator("[data-deleting]")).to_contain_text("1 200 ₽")
    expect(dialog.locator("[data-months]")).to_contain_text("апрель 2024")
    check_layout(page, str(width), theme, "expense-confirmation")
    dialog.get_by_role("button", name="Отмена", exact=True).click()
    expect(dialog.locator("[name=amount]")).to_have_value("900")
    expect(purchase).to_contain_text("1 200 ₽")
    dialog.get_by_role("button", name="Удалить", exact=True).click()
    expect(dialog.locator("[data-deleting]")).to_be_visible()
    dialog.get_by_role("button", name="Удалить", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(rows).to_have_count(4)
    expect(purchase).to_have_count(0)
    expect(page.locator("[data-day-net]").first).to_have_text("-1 000 ₽")
    expect(page.locator("[data-clear-account]")).to_have_text(april.name)


@pytest.mark.browser
def test_transfer_edit_from_recipient_history_requires_overdraft_consent(reserve, history_page):
    page, url = history_page
    page.goto(f"{url}&account={reserve.pk}")
    page.locator("[data-row]").click()
    dialog = page.get_by_role("dialog")
    expect(dialog.locator("[name=destination_id]")).to_have_value(str(reserve.pk))
    expect(dialog.locator("[name=effective_date]")).to_be_hidden()
    dialog.get_by_role("button", name="Доп. настройки").click()
    expect(dialog.locator("[name=effective_time]")).to_have_value("16:20")
    expect(dialog.locator("[name=account_id] option:checked")).to_contain_text("Основной")
    dialog.locator("[name=amount]").fill("6000")
    dialog.locator("[name=fee]").fill("100")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    consent = dialog.locator("[name=confirm_overdraft]")
    expect(consent).not_to_be_checked()
    consent.check()
    dialog.get_by_role("button", name="Подтвердить", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(page.locator("[data-day-net]")).to_have_text("+6 000 ₽")
    expect(page.locator("[data-row]")).to_have_count(1)


@pytest.fixture
def adjustment(owner):
    card = account(owner, "Кошелёк")
    return post_reconciliation(
        owner,
        account_id=card.pk,
        observed_balance=100,
        revision=1,
        submission_key=uuid4(),
        adjust=True,
    ).adjustment


@pytest.mark.browser
def test_adjustment_history_edit_keeps_balance_change_out_of_income(adjustment, history_page):
    page, url = history_page
    month = adjustment.effective_date.strftime("%Y-%m")
    page.goto(url.replace(APRIL, month) + f"&account={adjustment.account_id}")
    page.locator("[data-row]").click()
    dialog = page.get_by_role("dialog")
    expect(dialog.locator("[name=comment]")).to_be_hidden()
    dialog.get_by_role("button", name="Доп. настройки").click()
    expect(dialog.locator("[name=comment]")).to_be_visible()
    expect(dialog.locator("[name=effective_date]")).to_have_count(0)
    dialog.locator("[name=amount]").fill("125")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    dialog.get_by_role("button", name="Подтвердить", exact=True).click()
    expect(page.locator("[data-day-net]")).to_have_text("+125 ₽")
    expect(page.locator("[data-summary]")).not_to_contain_text("125")
    offer = page.locator("#offer-reconciliation")
    expect(offer).to_be_visible()
    offer.get_by_role("link", name="Сверить балансы").click()
    expect(page.locator("#reconciliation-dialog")).to_be_visible()
    expect(page.locator("#reconciliation-dialog [name=account_id]")).to_have_value(
        str(adjustment.account_id)
    )


@pytest.mark.browser
def test_clear_account_only_keeps_period_search_and_other_filters(reserve, history_page):
    page, url = history_page
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{url}&account={reserve.pk}")
    form = page.locator("#history-form")
    clear = form.locator("[data-clear-account]")
    expect(clear).to_be_visible()
    expect(clear).to_have_text("Копилка")
    expect(page.locator("[data-day-net]")).to_have_text("+3 000 ₽")
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("[data-toggle-filters]").click()
    form.locator("[name=kind]").select_option("expense")
    form.locator("[name=label]").select_option(label="Транспорт")
    form.locator("[name=min_amount]").fill("500")
    form.locator("[name=max_amount]").fill("500")
    form.locator("[name=q]").fill("Проезд")
    expect(page.locator("[data-history-empty]")).to_be_visible()
    page.locator("[data-toggle-filters]").click()
    clear.press("Enter")
    expect(clear).to_be_hidden()
    expect(form.locator("[name=account]")).to_have_value("")
    expect(form.locator("[name=kind]")).to_have_value("expense")
    expect(form.locator("[name=label] option:checked")).to_have_text("Транспорт")
    expect(form.locator("[name=min_amount]")).to_have_value("500")
    expect(form.locator("[name=max_amount]")).to_have_value("500")
    expect(form.locator("[name=q]")).to_have_value("Проезд")
    expect(form.locator("[data-filter-count]")).to_have_text("3")
    expect(page.locator("[data-period-controls]")).to_have_attribute("data-current-month", APRIL)
    expect(page.locator("[data-row]")).to_have_count(1)
    expect(page.locator("[data-row]")).to_contain_text("Проездной")


@pytest.mark.browser
def test_month_and_custom_period(april, history_page):
    page, url = history_page
    page.goto(url)
    rows = page.locator("[data-row]")
    page.locator('[data-period-controls] [data-month="2024-03"]').click()
    expect(rows).to_have_count(0)
    page.locator('[data-period-controls] [data-month="2024-04"]').click()
    expect(rows).to_have_count(5)
    picker = page.locator("[data-period]")
    picker.hover()
    expect(picker).to_have_css("box-shadow", "none")
    picker.focus()
    page.keyboard.press("Tab")
    page.keyboard.press("Shift+Tab")
    expect(picker).to_be_focused()
    expect(picker).to_have_css("outline-style", "solid")
    picker.click()
    period = page.locator("#history-period")
    period.locator("[name=start]").fill("2024-04-09")
    period.locator("[name=end]").fill("2024-04-09")
    period.locator("[type=submit]").click()
    expect(rows).to_have_count(2)
    expect(rows.last).to_contain_text("Зарплата")


@pytest.fixture
def balanced_day(april, owner):
    post_income(owner, **movement(april, 2500, 10, time(20)))


@pytest.mark.browser
def test_zero_daily_net_is_visible_and_neutral(balanced_day, history_page):
    page, url = history_page
    page.goto(url)
    header = page.locator('[data-day="2024-04-10"] .history-day')
    expect(header).to_have_text("10 апреля 0 ₽")
    edges = page.locator(".history-columns span").evaluate_all(
        "nodes => nodes.slice(-2).map(node => node.getBoundingClientRect().right)"
    )
    center = header.locator("[data-day-net]").evaluate("""node => {
        const range = document.createRange();
        range.selectNodeContents(node);
        const box = range.getBoundingClientRect();
        return box.left + box.width / 2;
    }""")
    assert abs(center - sum(edges) / 2) < 2
    expect(
        header.locator("[data-day-net]:not(.history-credit):not(.history-negative)")
    ).to_be_visible()


@pytest.fixture
def many_entries(owner):
    card = account(owner, "Карта")
    for number in range(51):
        post_income(owner, **movement(card, 1, 10, time(12)), comment=f"Запись {number}")


@pytest.mark.browser
def test_load_more_continues_one_day_without_repeating_rows(many_entries, history_page):
    page, url = history_page
    page.goto(url)
    rows = page.locator("[data-row]")
    expect(rows).to_have_count(50)
    expect(page.locator("[data-day-net]")).to_have_text(["+51 ₽"])
    expect(rows.first).to_contain_text("Запись 50")
    summary = page.locator("[data-summary]").inner_text()
    assert "51" in summary
    page.locator("[data-more]").scroll_into_view_if_needed()
    position = page.evaluate("window.scrollY")
    page.locator("[data-more]").click()
    expect(rows).to_have_count(51)
    expect(page.locator("[data-day-net]")).to_have_text(["+51 ₽"])
    expect(rows.last).to_contain_text("Запись 0")
    assert abs(page.evaluate("window.scrollY") - position) < 2
    expect(page.locator("[data-day]")).to_have_count(1)
    expect(page.locator("[data-more]")).to_have_count(0)
    assert page.locator("[data-summary]").inner_text() == summary
    rows.last.click()
    dialog = page.locator("#operation-detail")
    dialog.locator("[name=amount]").fill("2")
    position = page.evaluate("window.scrollY")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    dialog.get_by_role("button", name="Подтвердить", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(rows.last).to_contain_text("2 ₽")
    expect(rows).to_have_count(51)
    expect(page.locator("[data-day-net]")).to_have_text("+52 ₽")
    assert abs(page.evaluate("window.scrollY") - position) < 2


@pytest.mark.browser
def test_history_refresh_error_hides_stale_rows_until_retry(april, history_page):
    page, url = history_page
    page.goto(url)
    page.route("**/transactions/history/", lambda route: route.abort(), times=1)
    page.locator("[data-toggle-filters]").click()
    page.locator("#history-form [name=kind]").select_option("expense")
    expect(page.locator("[data-history-error]")).to_be_visible()
    expect(page.locator("[data-results]")).to_be_hidden()
    expect(page.locator("[data-net-summary]")).to_be_hidden()
    expect(page.locator("[data-open-expense]").first).to_be_visible()
    expect(page.locator("[data-summary]")).to_be_hidden()
    page.locator("[data-retry-history]").click()
    expect(page.locator("[data-row]")).to_have_count(3)
    expect(page.locator("[data-summary]")).to_be_visible()
    expect(page.locator("[data-net-summary]")).to_be_visible()
    expect(page.locator("[data-history-error]")).to_be_hidden()


def check_dropdown_arrows(container, fields):
    for name in fields:
        select = container.locator(f"select[name={name}]")
        expect(select).to_be_enabled()
        if select.evaluate("el => getComputedStyle(el).appearance !== 'base-select'"):
            pytest.skip("This browser uses a system picker")
        previous = select.input_value()
        select.scroll_into_view_if_needed()
        box = select.bounding_box()
        arrow = {"x": box["width"] - 16, "y": box["height"] / 2}
        select.click(position=arrow)
        expect(container.locator("select:open")).to_have_count(1, timeout=1000)
        select.click(position=arrow)
        expect(container.locator("select:open")).to_have_count(0, timeout=1000)
        expect(select).to_have_value(previous)


@pytest.mark.browser
@pytest.mark.parametrize("width", [390, 1366])
def test_repeated_arrow_click_in_filters_and_movement_editors(april, history_page, width):
    page, url = history_page
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(url)
    filters = page.locator("[data-toggle-filters]")
    filters.click()
    for field in page.locator("#history-filters select").all():
        expect(field.locator("option:checked")).to_have_text("Все")
        expect(field.locator("option[value='']")).to_have_attribute("hidden", "")
        if field.evaluate("el => getComputedStyle(el).appearance === 'base-select'"):
            expect(field).to_have_css("display", "flex")
    check_dropdown_arrows(page.locator("#history-form"), ("kind", "account", "label"))
    filters.click()
    expect(page.locator("[data-filters]")).to_be_hidden()
    dialog = page.get_by_role("dialog")
    for kind, fields in [
        ("expense", ("account_id",)),
        ("income", ("account_id", "income_source_id")),
        ("transfer", ("account_id", "destination_id")),
    ]:
        page.locator(f"[data-row][data-kind={kind}]").first.click()
        check_dropdown_arrows(dialog, fields)
        dialog.locator("[data-close]").click()
        expect(dialog).to_be_hidden()


@pytest.mark.browser
def test_filter_selection_and_new_income_refresh(april, history_page):
    page, url = history_page
    page.goto(url)
    page.locator("[data-toggle-filters]").click()
    form = page.locator("#history-form")
    label = form.locator("[name=label]")
    rows = page.locator("[data-row]")
    label.select_option(label="Продукты")
    expect(rows).to_have_count(1)
    expect(label.locator("option:checked")).to_have_text("Продукты")
    form.locator("[name=min_amount]").fill("1501")
    expect(page.locator("[data-history-empty]")).to_be_visible()
    form.locator("[name=max_amount]").fill("1500")
    expect(page.locator("[data-history-error]")).to_contain_text("Минимальная")
    expect(page.locator("[data-results]")).to_be_hidden()
    expect(page.locator("[data-net-summary]")).to_be_hidden()
    expect(page.locator("[data-open-expense]").first).to_be_visible()
    expect(page.locator("[data-summary]")).to_be_hidden()
    page.locator("[data-reset]").click()
    expect(rows).to_have_count(5)
    expect(page.locator("[data-summary]")).to_be_visible()
    form.locator("[name=kind]").select_option("income")
    expect(rows).to_have_count(1)
    expect(label.locator("[data-group=category]")).to_have_count(0)
    page.locator("[data-open-income]").click()
    dialog = page.locator("#income-dialog")
    dialog.locator("[name=amount]").fill("250")
    dialog.get_by_role("button", name="Доп. настройки").click()
    dialog.locator("[name=effective_date]").fill("2024-04-11")
    dialog.get_by_role("button", name="Сохранить", exact=True).click()
    expect(dialog).to_be_hidden()
    expect(rows).to_have_count(2)
    expect(rows.first).to_contain_text("250")
    expect(form.locator("[name=kind]")).to_have_value("income")
    expect(page.locator("[data-summary]")).to_contain_text("8 250")


@pytest.fixture
def large_income(owner):
    card = account(owner, "Основной")
    post_income(owner, **movement(card, "1076100.55", 10, time(10)))


@pytest.mark.browser
def test_long_summary_amounts_clear_mascot(large_income, history_page):
    page, url = history_page
    page.goto(url)
    for width in (320, 390, 801, 1440):
        page.set_viewport_size({"width": width, "height": 844})
        page.evaluate("document.fonts.ready")
        expect(page.locator("[data-difference]")).to_contain_text("+1 076 100,55 ₽")
        assert page.locator("[data-difference], .history-summary dd").evaluate_all(
            """nodes => nodes.length === 3 && nodes.every(node =>
                node.scrollWidth <= node.clientWidth + 1 &&
                node.clientHeight < 1.5 * parseFloat(getComputedStyle(node).fontSize)
            )"""
        )
        art = page.locator(".history-mascot").bounding_box()
        assert art["x"] + art["width"] <= page.locator("[data-difference]").bounding_box()["x"] + 1
