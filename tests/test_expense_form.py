from contextlib import contextmanager
from datetime import date, time, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("expense_form_example")
    client.force_login(user)
    return user


def seed(user):
    account = create_account(
        user,
        name="Карта",
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=800,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=0,
    )
    account.budget.expense_categories.create(
        name="Продукты", color_id="18", icon_id="home-house", spending_type=SpendingType.EVERYDAY
    )
    return account


@pytest.fixture
def account(owner):
    return seed(owner)


@pytest.fixture
def purchase(client, account):
    draft = client.get(reverse("expense")).json()
    return {
        "revision": draft["revision"],
        "submission_key": draft["submission_key"],
        "account_id": str(account.pk),
        "amount": "125,45",
        "category_id": str(account.budget.expense_categories.get().pk),
        "effective_date": draft["effective_date"],
        "effective_time": "23:59",
        "comment": "Обед",
    }


def test_empty_draft_is_private_and_read_only(client, owner):
    seed(create_user("other_expense_example"))
    response = client.get(reverse("expense"))
    assert response.status_code == 200 and "no-store" in response["Cache-Control"]
    draft = response.json()
    assert draft["revision"] == "0"
    assert draft["accounts"] == draft["categories"] == draft["sources"] == []
    assert draft["effective_date"] == owner.budget.local_date().isoformat()
    time.fromisoformat(draft["effective_time"])
    assert draft["submission_key"] != draft["income_key"]
    assert not owner.budget.submissions.exists()


def test_shortcuts_rank_last_90_days_then_recency_then_newest(client, account, purchase):
    root = account.budget.expense_categories.get()
    categories = [root] + [
        account.budget.expense_categories.create(name=name, parent=root, icon_id="home-house")
        for name in ("Фрукты", "Овощи", "Напитки", "Выпечка")
    ]
    url = reverse("expense")
    today = account.budget.local_date()
    for index, days in [(0, 7), (0, 10), (1, 1), (2, 2), (3, 95)]:
        payload = purchase | {
            "category_id": str(categories[index].pk),
            "effective_date": (today - timedelta(days=days)).isoformat(),
        }
        response = client.post(url, payload)
        assert response.status_code == 201
        draft = response.json()["draft"]
        purchase.update(revision=draft["revision"], submission_key=draft["submission_key"])
    assert [row["name"] for row in draft["categories"]] == [
        "Продукты",
        "Фрукты",
        "Овощи",
        "Выпечка",
        "Напитки",
    ]


def test_active_picker_and_subcategory_post(client, account, purchase):
    budget = account.budget
    parent = budget.expense_categories.get()
    child = budget.expense_categories.create(name="Фрукты", parent=parent, icon_id="home-house")
    budget.expense_categories.create(
        name="Архив",
        parent=parent,
        icon_id="home-house",
        archived_at=timezone.now(),
        archive_batch=uuid4(),
    )
    url = reverse("expense")
    draft = client.get(url).json()
    choices = {row["name"]: row for row in draft["categories"]}
    assert choices.keys() == {"Фрукты", "Продукты"}
    assert choices["Фрукты"]["parent_id"] == str(parent.pk)
    assert choices["Фрукты"]["color_id"] == parent.color_id
    payload = purchase | {"category_id": str(child.pk)}
    response = client.post(url, payload)
    assert response.status_code == 201
    refreshed = response.json()["draft"]
    assert refreshed["submission_key"] != payload["submission_key"]
    assert refreshed["accounts"][0]["balance"] == "674.55"
    movement = account.movements.get(movement_type="expense")
    assert movement.amount == Decimal("-125.45")
    assert movement.comment == "Обед" and movement.effective_time == time(23, 59)
    assert movement.expense_lines.get().category_id == child.pk
    replay = client.post(url, payload)
    assert replay.status_code == 201 and replay.json()["id"] == response.json()["id"]
    assert client.post(url, payload | {"amount": "500"}).status_code == 422
    assert account.movements.count() == 2 and budget.submissions.count() == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("amount", "0"),
        ("amount", "1,005"),
        ("amount", "-50"),
        ("category_id", ""),
        ("effective_date", "2019-12-31"),
        ("effective_time", "24:00"),
        ("submission_key", "invalid"),
        ("comment", "я" * 1001),
    ],
)
def test_invalid_draft_is_not_saved(client, account, purchase, field, value):
    result = client.post(reverse("expense"), purchase | {field: value})
    assert result.status_code == 422 and field in result.json()["errors"]
    assert account.movements.count() == 1 and not account.budget.submissions.exists()


def test_overdraft_requires_matching_confirmation(client, account, purchase):
    url = reverse("expense")
    payload = purchase | {"amount": "825"}
    warning = client.post(url, payload)
    assert warning.status_code == 409
    assert warning.json()["projected_balance"] == "-25.00"
    payload["confirmation"] = warning.json()["confirmation"]
    assert client.post(url, payload | {"amount": "890"}).status_code == 422
    assert account.movements.count() == 1
    assert client.post(url, payload).status_code == 201
    account.refresh_from_db()
    assert account.current_balance == -25


def test_missing_income_stays_after_stale_expense(client, account, purchase):
    url = reverse("expense")
    expense = purchase | {"amount": "825"}
    token = client.post(url, expense).json()["confirmation"]
    income = {
        "account_id": purchase["account_id"],
        "revision": purchase["revision"],
        "submission_key": client.get(url).json()["income_key"],
        "effective_date": purchase["effective_date"],
        "effective_time": "09:20",
        "amount": "200",
    }
    income_url = reverse("expense_income")
    assert client.post(income_url, income | {"effective_time": ""}).status_code == 422
    assert client.post(income_url, income).status_code == 201
    assert client.post(income_url, income).status_code == 201
    result = client.post(url, expense | {"confirmation": token})
    assert result.status_code == 409
    assert result.json()["draft"]["accounts"][0]["balance"] == "1000.00"
    assert account.movements.get(movement_type="income").income_source_id is None
    assert not account.movements.filter(movement_type="expense").exists()


def test_foreign_references_are_not_postable(client, account, purchase):
    foreign = seed(create_user("foreign_expense_example"))
    foreign_category = foreign.budget.expense_categories.get()
    for field, pk in (("account_id", foreign.pk), ("category_id", foreign_category.pk)):
        assert client.post(reverse("expense"), purchase | {field: pk}).status_code == 404
    assert account.movements.count() == foreign.movements.count() == 1


def test_preview_is_read_only_without_category(client, account, purchase):
    del purchase["category_id"]
    response = client.post(reverse("expense_preview"), purchase)
    assert response.status_code == 200
    assert response.json()["current_balance"] == "800.00"
    assert response.json()["projected_balance"] == "674.55"
    assert account.movements.count() == 1 and not account.budget.submissions.exists()


@pytest.mark.parametrize("route", ["expense", "expense_income", "expense_preview"])
def test_authentication_csrf_and_method(client, owner, route):
    url = reverse(route)
    strict = Client(enforce_csrf_checks=True)
    assert Client().post(url).url == f"{reverse('login')}?next={url}"
    strict.force_login(owner)
    assert strict.post(url).status_code == 403
    assert client.put(url).status_code == 405
    assert not owner.budget.submissions.exists()


@pytest.fixture
def open_expense(live_server, request, client, settings, owner):
    @contextmanager
    def open_dialog(*, mobile=False):
        if mobile:
            UserPreferences.objects.update_or_create(user=owner, defaults={"theme": "dark"})
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=request.config.getoption("--browser-channel")
            )
            width, height = (390, 844) if mobile else (1440, 900)
            page = browser.new_page(viewport={"width": width, "height": height})
            cookie = settings.SESSION_COOKIE_NAME
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            page.set_default_timeout(6000)
            page.goto(live_server.url + reverse("transactions"))
            page.locator("[data-open-expense]").click()
            dialog = page.locator("#expense-dialog")
            expect(dialog).to_be_visible()
            expect(dialog.locator("[name=amount]")).to_be_focused()
            page.evaluate("document.fonts.ready")
            assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            try:
                yield page, dialog
            finally:
                browser.close()

    return open_dialog


def button(dialog, name):
    return dialog.get_by_role("button", name=name, exact=True)


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
def test_expense_field_focus(open_expense, account, mobile):
    with open_expense(mobile=mobile) as (_, dialog):
        button(dialog, "Доп. настройки").click()
        comment = dialog.locator("[name=comment]")
        comment.focus()
        primary = "rgb(85, 232, 191)" if mobile else "rgb(0, 118, 115)"
        expect(comment).to_have_css("outline-color", primary)
        expect(comment).to_have_css("outline-width", "2px")
        expect(comment).to_have_css("outline-offset", "-2px")
        expect(comment).not_to_have_css("box-shadow", "none")
        shadow = comment.evaluate("el => getComputedStyle(el).boxShadow")
        for name in ("amount", "account_id", "effective_date", "effective_time"):
            control = dialog.locator(f"[name={name}]")
            control.focus()
            expect(control).to_have_css("outline-style", "none")
            wrapper = control.locator("..")
            expect(wrapper).to_have_css("outline-color", primary)
            expect(wrapper).to_have_css("outline-width", "2px")
            expect(wrapper).to_have_css("outline-offset", "-2px")
            expect(wrapper).to_have_css("box-shadow", shadow)


@pytest.mark.browser
def test_past_purchase_save_more_and_lost_response(open_expense, account):
    with open_expense() as (page, dialog):
        amount = dialog.locator("[name=amount]")
        amount.fill("125")
        button(dialog, "Продукты").click()
        day = dialog.locator("[name=effective_date]")
        clock = dialog.locator("[name=effective_time]")
        settings = button(dialog, "Доп. настройки")
        comment = dialog.locator("[name=comment]")
        expect(comment).to_be_hidden()
        expect(day).to_be_hidden()
        expect(clock).to_be_hidden()
        expect(day).to_have_value(day.get_attribute("max"))
        original = clock.input_value()
        time.fromisoformat(original)
        settings.click()
        expect(day).to_be_visible()
        expect(clock).to_be_visible()
        day.fill("2024-01-02")
        expect(clock).to_have_value(original)
        clock.fill("09:10")
        comment.fill("Обед")
        settings.click()
        expect(day).to_be_hidden()
        expect(clock).to_be_hidden()
        expect(comment).to_be_hidden()
        expect(comment).to_have_value("Обед")
        expect(dialog.locator("[data-projected]")).to_contain_text("675")
        button(dialog, "Сохранить и добавить ещё").click()
        expect(amount).to_have_value("")
        expect(comment).to_have_value("")
        expect(day).to_be_visible()
        expect(clock).to_be_visible()
        expect(day).to_have_value("2024-01-02")
        expect(clock).to_have_value("09:10")
        expect(dialog.locator("[name=account_id]")).to_have_value(str(account.pk))
        expect(dialog.locator("[data-current]")).to_contain_text("675")

        def lose_response(route):
            assert route.fetch().status == 201
            route.abort()

        amount.fill("125")
        button(dialog, "Продукты").click()
        comment.fill("Обед")
        page.route("**" + reverse("expense"), lose_response, times=1)
        button(dialog, "Сохранить").click()
        expect(button(dialog, "Повторить")).to_be_visible()
        expect(comment).to_have_value("Обед")
        button(dialog, "Повторить").click()
        expect(dialog).to_be_hidden()
    account.refresh_from_db()
    assert account.current_balance == 550
    assert (
        account.movements.filter(movement_type="expense", effective_time=time(9, 10)).count() == 2
    )


@pytest.mark.browser
def test_mobile_negative_purchase_needs_explicit_confirmation(open_expense, account):
    with open_expense(mobile=True) as (_, dialog):
        dialog.locator("[name=amount]").fill("900")
        button(dialog, "Продукты").click()
        expect(dialog.locator("[data-projected]")).to_contain_text("100")
        save, cancel = button(dialog, "Сохранить"), button(dialog, "Отмена")
        more = button(dialog, "Сохранить и добавить ещё")
        assert cancel.bounding_box()["x"] < save.bounding_box()["x"]
        assert more.bounding_box()["y"] > save.bounding_box()["y"]
        save.click()
        expect(button(dialog, "Добавить доход")).to_be_visible()
        button(dialog, "Подтвердить расход").click()
        expect(dialog).to_be_hidden()
    account.refresh_from_db()
    assert account.current_balance == -100


def select_style(dialog):
    dialog.locator(".icon-trigger").click()
    dialog.locator('[data-icon="finance-card"]').click()
    dialog.locator(".icon-apply").click()
    dialog.locator('[name=color_id][value="18"]').check()


@pytest.mark.browser
def test_first_account_and_category_resume_purchase(open_expense, owner):
    with open_expense() as (page, dialog):
        button(dialog, "Доп. настройки").click()
        dialog.locator("[name=effective_date]").fill("2024-01-02")
        dialog.locator("[name=amount]").fill("120")
        dialog.locator("[name=comment]").fill("Обед")
        button(dialog, "Создать первый счёт").click()
        creation = page.locator("#create-account")
        opening = creation.locator("[name=opening_date]")
        expect(opening).to_have_value("2024-01-02")
        opening.fill("2024-01-01")
        creation.locator("[name=name]").fill("Карта")
        creation.locator("[name=account_type]").select_option("debit")
        creation.locator("[name=opening_amount]").fill("200")
        select_style(creation)
        creation.locator("[type=submit]").click()
        expect(creation).to_be_hidden()
        expect(dialog.locator("[data-projected]")).to_contain_text("80")
        button(dialog, "Создать категорию").click()
        category = page.locator("#category-dialog")
        category.locator("[name=name]").fill("Продукты")
        category.locator("[name=spending_type]").select_option(SpendingType.EVERYDAY)
        select_style(category)
        category.locator("[type=submit]").click()
        expect(category).to_be_hidden()
        expect(dialog.locator("[name=comment]")).to_have_value("Обед")
        expect(dialog.locator("[name=effective_date]")).to_have_value("2024-01-02")
        button(dialog, "Сохранить").click()
        expect(dialog).to_be_hidden()
    account = owner.budget.accounts.get()
    assert account.current_balance == 80
    assert (
        account.movements.get(movement_type="expense").expense_lines.get().category.name
        == "Продукты"
    )


def add_categories(account, names):
    for name in names:
        account.budget.expense_categories.create(
            name=name, color_id="18", icon_id="home-house", spending_type=SpendingType.EVERYDAY
        )


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
def test_full_category_picker_replaces_only_last_shortcut(open_expense, account, mobile):
    add_categories(account, ["Такси", "Связь", "Спорт", "Кафе", "Одежда"])
    with open_expense(mobile=mobile) as (page, dialog):
        shortcuts = dialog.locator(".expense-tiles button")
        expect(shortcuts).to_have_count(5 if mobile else 4)
        initial = shortcuts.all_text_contents()
        all_categories = button(dialog, "Все категории")
        footer = dialog.locator(".modal-footer")
        before = dialog.bounding_box()
        actions = footer.bounding_box()
        all_categories.click()
        search = dialog.get_by_label("Поиск категории")
        expect(search).to_be_focused()
        row = all_categories.bounding_box()
        assert search.bounding_box()["y"] >= row["y"] + row["height"]
        assert dialog.bounding_box() == pytest.approx(before, abs=1)
        assert footer.bounding_box() == pytest.approx(actions, abs=1)
        all_categories.click()
        expect(search).to_be_hidden()
        all_categories.click()
        expect(search).to_be_focused()
        page.keyboard.press("Escape")
        expect(search).to_be_hidden()
        expect(dialog).to_be_visible()
        all_categories.click()
        dialog.locator("[name=amount]").click()
        expect(search).to_be_hidden()
        all_categories.click()
        results = dialog.locator(".expense-results button")
        expect(results).to_have_count(6)
        sixth = results.last.inner_text()
        assert sixth not in initial
        search.fill(sixth)
        expect(results).to_have_count(1)
        results.first.click()
        expect(search).to_be_hidden()
        expect(shortcuts).to_have_text([*initial[:-1], sixth])
        expect(shortcuts.last).to_have_attribute("aria-pressed", "true")
        page.set_viewport_size({"width": 1366 if mobile else 390, "height": 844})
        expect(shortcuts).to_have_count(4 if mobile else 5)
        expect(shortcuts.last).to_have_text(sixth)
        expect(shortcuts.last).to_have_attribute("aria-pressed", "true")
        page.set_viewport_size({"width": 390 if mobile else 1440, "height": 844})
        expect(shortcuts).to_have_text([*initial[:-1], sixth])
        all_categories.click()
        expect(search).to_have_value("")
        expect(results).to_have_count(6)
        all_categories.click()
        shortcuts.nth(2).click()
        expect(shortcuts).to_have_text(initial)
        expect(shortcuts.nth(2)).to_have_attribute("aria-pressed", "true")


def assert_mobile_category_rows(dialog, rows):
    grid = dialog.locator(".expense-tiles").bounding_box()
    tiles = dialog.locator(".expense-tiles button")
    height = 44 if rows == (1,) else tiles.first.bounding_box()["height"]
    buttons = iter(tiles.all())
    for row, count in enumerate(rows):
        tile_width = (grid["width"] - (count - 1) * 8) / count
        for column in range(count):
            tile = next(buttons)
            expect(tile).to_have_css("border-radius", "12px")
            assert tile.bounding_box() == pytest.approx(
                {
                    "x": grid["x"] + column * (tile_width + 8),
                    "y": grid["y"] + row * (height + 8),
                    "width": tile_width,
                    "height": height,
                },
                abs=1,
            )
            icon = tile.locator(".expense-icon").bounding_box()
            label = tile.locator("span:last-child").bounding_box()
            if count == 1:
                assert icon["x"] + icon["width"] < label["x"]
            else:
                assert icon["y"] + icon["height"] < label["y"]


@pytest.mark.browser
@pytest.mark.parametrize("rows", [(), (1,), (2,), (3,), (2, 2), (3, 2)])
def test_category_shortcut_layout(open_expense, owner, rows):
    count = sum(rows)
    if count:
        add_categories(seed(owner), ["Такси", "Транспорт", "Ипотека", "ЖКХ"][: count - 1])
    with open_expense() as (page, dialog):
        shortcuts = dialog.locator(".expense-tiles button")
        for width in (1440, 320, 390, 760, 761):
            page.set_viewport_size({"width": width, "height": 844})
            expect(shortcuts).to_have_count(count if width <= 760 else min(count, 4))
            section = dialog.locator(".entry-choice").bounding_box()
            picker = button(dialog, "Все категории").bounding_box()
            grid = dialog.locator(".expense-tiles").bounding_box()
            if width <= 760:
                heading = dialog.locator(".entry-choice h3").bounding_box()
                assert picker["x"] + picker["width"] == pytest.approx(
                    section["x"] + section["width"], abs=1
                )
                assert picker["y"] + picker["height"] / 2 == pytest.approx(
                    heading["y"] + heading["height"] / 2, abs=1
                )
                if count:
                    assert picker["y"] + picker["height"] <= grid["y"]
                    assert grid["width"] == pytest.approx(section["width"], abs=1)
            elif count:
                assert picker["y"] == grid["y"]
                assert picker["height"] == grid["height"] == 44
                assert picker["x"] - grid["x"] - grid["width"] == pytest.approx(8, abs=1)
                assert picker["x"] + picker["width"] == pytest.approx(
                    section["x"] + section["width"], abs=1
                )
            if not count:
                continue
            if width <= 760:
                expect(dialog.locator("[name=account_id]")).to_have_css("padding-left", "12px")
                assert_mobile_category_rows(dialog, rows)
            else:
                for tile in shortcuts.all():
                    assert tile.bounding_box()["y"] == grid["y"]
                    assert tile.locator("span:last-child").evaluate(
                        "label => label.scrollWidth <= label.clientWidth + 1"
                    )


@pytest.mark.browser
def test_short_screen_category_sheet(open_expense, account):
    with open_expense(mobile=True) as (page, dialog):
        page.set_viewport_size({"width": 390, "height": 480})
        button(dialog, "Все категории").click()
        panel = dialog.locator(".entry-picker")
        expect(dialog.get_by_label("Поиск категории")).to_be_focused()
        panel.evaluate("el => Promise.all(el.getAnimations().map(a => a.finished))")
        box = panel.bounding_box()
        assert box["y"] + box["height"] == pytest.approx(page.viewport_size["height"], abs=1)
        panel.get_by_role("button", name="Продукты", exact=True).click()
        expect(panel).to_be_hidden()
        expect(dialog.locator(".expense-tiles button")).to_have_attribute("aria-pressed", "true")


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
def test_choose_default_while_creating_expense_category(open_expense, account, owner, mobile):
    envelope = create_envelope(
        owner,
        revision=1,
        draft=EnvelopeDraft(
            name="Досуг", envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )
    with open_expense(mobile=mobile) as (page, dialog):
        dialog.locator("[name=amount]").fill("120")
        button(dialog, "Все категории").click()
        button(dialog, "Создать категорию").click()
        category = page.locator("#category-dialog")
        category.locator("[name=name]").fill("Кино")
        category.locator("[name=spending_type]").select_option(SpendingType.EVERYDAY)
        select_style(category)
        category.locator("#category-envelope").click()
        picker = page.locator("#category-envelope-picker")
        picker.get_by_text("Досуг", exact=True).click()
        button(picker, "Выбрать").click()
        category.locator("[type=submit]").click()
        expect(category).to_be_hidden()
        expect(dialog).to_be_visible()
        expect(dialog.locator("[name=amount]")).to_have_value("120")
    assert account.budget.expense_categories.get(name="Кино").default_envelope_id == envelope.pk


@pytest.mark.browser
def test_search_prefills_new_subcategory(open_expense, account):
    with open_expense() as (page, dialog):
        button(dialog, "Все категории").click()
        dialog.get_by_label("Поиск категории").fill("Фрукты")
        button(dialog, "Создать категорию").click()
        creation = page.locator("#category-dialog")
        name = creation.locator("[name=name]")
        expect(name).to_have_value("Фрукты")
        name.fill("Яблоки")
        creation.locator("[data-kind=child]").click()
        expect(name).to_have_value("Яблоки")
    assert account.budget.expense_categories.count() == 1


@pytest.mark.browser
def test_saved_missing_income_survives_discarded_purchase(open_expense, account):
    with open_expense() as (page, dialog):
        button(dialog, "Доп. настройки").click()
        dialog.locator("[name=effective_date]").fill("2024-01-02")
        dialog.locator("[name=amount]").fill("900")
        dialog.locator("[name=comment]").fill("Обед")
        button(dialog, "Продукты").click()
        button(dialog, "Сохранить").click()
        button(dialog, "Добавить доход").click()
        income = page.locator("#income-dialog")
        expect(income.locator("[name=account_id]")).to_have_value(str(account.pk))
        expect(income.locator("[name=effective_date]")).to_have_value("2024-01-02")
        expect(income.locator("[name=effective_time]")).to_have_value("")
        income.locator("[name=effective_time]").fill("09:10")
        income.locator("[name=amount]").fill("150")
        button(income, "Все источники").click()
        income.get_by_label("Поиск источника").fill("Аванс")
        button(income, "Создать источник").click()
        editor = page.locator("#source-dialog")
        expect(editor.locator("[name=name]")).to_have_value("Аванс")
        select_style(editor)
        editor.locator("[type=submit]").click()
        expect(button(income, "Аванс")).to_have_attribute("aria-pressed", "true")
        page.route(
            "**" + reverse("expense_income"),
            lambda route: route.fulfill(status=404, content_type="text/html", body="Not found"),
            times=1,
        )
        button(income, "Сохранить").click()
        expect(income.get_by_role("alert")).to_contain_text("недоступны")
        expect(income.locator("[name=amount]")).to_be_editable()
        expect(income.locator("[name=amount]")).to_have_value("150")
        button(income, "Сохранить").click()
        expect(income).to_be_hidden()
        expect(dialog.locator("[name=comment]")).to_have_value("Обед")
        expect(dialog.locator("[data-current]")).to_contain_text("950")
        expect(dialog.locator("[data-projected]")).to_contain_text("50")
        button(dialog, "Отмена").click()
        page.locator("#discard-dialog [value=confirm]").click()
        expect(dialog).to_be_hidden()
    account.refresh_from_db()
    assert account.current_balance == 950
    assert account.movements.get(movement_type="income").income_source.name == "Аванс"
    assert account.movements.get(movement_type="income").effective_time == time(9, 10)
    assert not account.movements.filter(movement_type="expense").exists()


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
def test_account_arrow_toggles_in_both_entry_forms(open_expense, account, mobile):
    with open_expense(mobile=mobile) as (page, expense):
        for dialog in (expense, page.locator("#income-dialog")):
            selector = dialog.locator("[name=account_id]")
            expect(selector).to_have_value(str(account.pk))
            expect(selector.locator("option:checked")).to_have_text(account.name)
            field = dialog.locator(".expense-account .expense-field")
            expect(field.locator("strong")).to_be_visible(visible=not mobile)
            expect(field.locator(".expense-icon")).to_be_visible(visible=not mobile)
            for value in ("current", "projected"):
                balance = dialog.locator(f".expense-preview [data-{value}]")
                expect(balance).to_be_visible()
                expect(balance).to_have_text("800 ₽")
            if selector.evaluate("el => getComputedStyle(el).appearance !== 'base-select'"):
                pytest.skip("This browser uses a system account picker")
            # The SVG ignores pointer events. Hit its center like a real mouse click.
            arrow = field.locator(":scope > svg").bounding_box()
            x = arrow["x"] + arrow["width"] / 2
            y = arrow["y"] + arrow["height"] / 2
            if mobile:
                box = field.bounding_box()
                assert arrow["width"] == arrow["height"] >= 16
                assert y == pytest.approx(box["y"] + box["height"] / 2, abs=1)
            page.mouse.click(x, y)
            expect(dialog.locator("select:open")).to_have_count(1)
            page.mouse.click(x, y)
            expect(dialog.locator("select:open")).to_have_count(0, timeout=1000)
            expect(selector).to_have_value(str(account.pk))
            if dialog is expense:
                button(expense, "Отмена").click()
                page.locator("[data-open-income]").click()


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
def test_switch_account(open_expense, account, owner, mobile):
    other = create_account(
        owner,
        name="Наличные",
        account_type="cash",
        icon_id="finance-card",
        color_id="18",
        opening_amount=200,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=account.budget.revision,
    )
    with open_expense(mobile=mobile) as (_, dialog):
        amount = dialog.locator("[name=amount]")
        picker = dialog.locator(".expense-all")
        amount.fill("150")
        field = dialog.locator(".expense-amount .expense-field").bounding_box()
        account_box = dialog.locator(".expense-account .expense-field").bounding_box()
        choice = picker.bounding_box()
        assert field["x"] + field["width"] < account_box["x"]
        assert account_box["width"] == pytest.approx(field["width"], abs=1)
        assert account_box["y"] == pytest.approx(field["y"], abs=1)
        assert choice["y"] > field["y"] + field["height"]
        button(dialog, "Продукты").click()
        expect(dialog.locator(".expense-tiles button")).to_have_count(1)
        expect(button(dialog, "Продукты")).to_have_attribute("aria-pressed", "true")
        selector = dialog.locator("[name=account_id]")
        if selector.evaluate(
            "CSS.supports('(appearance: base-select) and (anchor-scope: --account-field)')"
        ):
            expect(selector).to_have_css("appearance", "base-select")
            field = selector.locator("..")
            selector.click()
            expect(field).to_have_css("outline-width", "2px")
            expect(selector).to_have_css("outline-style", "none")
            row = field.bounding_box()
            options = selector.locator("option")
            assert options.first.bounding_box()["y"] >= row["y"] + row["height"]
            assert options.last.bounding_box()["width"] >= row["width"] * 0.95
            selector.locator("option:checked").click()
            expect(dialog.locator("select:open")).to_have_count(0, timeout=1000)
            if mobile:
                selector.click()
            else:
                field.locator("strong").click()
            assert options.first.bounding_box()["y"] >= row["y"] + row["height"]
            selector.locator(f'option[value="{other.pk}"]').click()
            expect(dialog.locator("select:open")).to_have_count(0, timeout=1000)
            expect(selector).to_have_value(str(other.pk))
        if not mobile:
            selector.evaluate("el => el.showPicker = () => el.dataset.opened = 'yes'")
            dialog.locator(".expense-account strong").click()
            expect(selector).to_have_attribute("data-opened", "yes")
        selector.select_option(str(other.pk))
        expect(dialog.locator("[data-current]")).to_contain_text("200")
        button(dialog, "Сохранить").click()
        expect(dialog).to_be_hidden()
    other.refresh_from_db()
    assert other.current_balance == 50
    assert account.movements.count() == 1
