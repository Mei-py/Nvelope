from contextlib import contextmanager
from datetime import date, time
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key
from envelopes import funding
from envelopes.models import EnvelopeType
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
    create_envelope(
        user,
        revision=1,
        draft=EnvelopeDraft(
            name="Продукты",
            color_id="18",
            icon_id="home-house",
            envelope_type=EnvelopeType.EVERYDAY,
        ),
    )
    account.budget.refresh_from_db()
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
        "use_free": "1",
        "envelope_id": str(account.budget.envelopes.get().pk),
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
    assert draft["accounts"] == draft["envelopes"] == draft["sources"] == []
    assert draft["effective_date"] == owner.budget.local_date().isoformat()
    time.fromisoformat(draft["effective_time"])
    assert draft["submission_key"] != draft["income_key"]
    assert not owner.budget.submissions.exists()


def test_active_picker_and_subcategory_post(client, account, purchase):
    budget = account.budget
    parent = budget.envelopes.get()
    child = parent.subcategories.create(name="Фрукты", icon_id="home-house")
    parent.subcategories.create(name="Архив", icon_id="home-house", archived_at=timezone.now())
    url = reverse("expense")
    draft = client.get(url).json()
    (envelope,) = draft["envelopes"]
    assert envelope["name"] == parent.name
    assert envelope["subcategories"] == [
        {"id": str(child.pk), "name": "Фрукты", "icon_id": child.icon_id}
    ]
    payload = purchase | {"subcategory_id": str(child.pk)}
    response = client.post(url, payload)
    assert response.status_code == 201
    refreshed = response.json()["draft"]
    assert refreshed["submission_key"] != payload["submission_key"]
    assert refreshed["accounts"][0]["balance"] == "674.55"
    movement = account.movements.get(movement_type="expense")
    assert movement.amount == Decimal("-125.45")
    assert movement.comment == "Обед" and movement.effective_time == time(23, 59)
    assert movement.expense_lines.get().subcategory_id == child.pk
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
        ("envelope_id", ""),
        ("effective_date", "2019-12-31"),
        ("effective_time", "24:00"),
        ("submission_key", "invalid"),
        ("comment", "я" * 1001),
    ],
)
def test_invalid_draft_is_not_saved(client, account, purchase, field, value):
    result = client.post(reverse("expense"), purchase | {field: value})
    assert result.status_code == 422 and result.json()["errors"]
    if field != "envelope_id":
        assert field in result.json()["errors"]
    assert account.movements.count() == 1 and not account.budget.submissions.exists()


@pytest.mark.parametrize(
    ("free", "later", "addition", "after", "gap"),
    [(1000, False, 1000, 0, 0), (200, False, 200, -800, 800), (200, True, 0, -1000, 800)],
)
def test_purchase_from_hidden_savings_matches_preview_and_retries(
    client, owner, account, purchase, allocate, free, later, addition, after, gap
):
    groceries = account.budget.envelopes.get()
    savings = create_account(
        owner,
        revision=2,
        name="Накопительный",
        account_type="savings",
        icon_id="finance-card",
        color_id="18",
        include_in_total=False,
        opening_amount=2000,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
    )
    # A pre-upgrade savings account may still carry the retired flag.
    type(savings).objects.filter(pk=savings.pk).update(include_in_budget=False)
    reserve = create_envelope(
        owner,
        revision=3,
        draft=EnvelopeDraft(
            name="Резерв", envelope_type=EnvelopeType.RESERVE, icon_id="home-house", color_id="18"
        ),
    )
    allocate(groceries, 500)
    allocate(reserve, 2300 - free)
    url = reverse("expense")
    payload = purchase | {
        "revision": client.get(url).json()["revision"],
        "amount": "1500",
        "account_id": savings.pk,
        "use_free": "0" if later else "1",
        "defer_coverage": "1" if later else "0",
    }
    preview = client.post(reverse("expense_preview"), payload).json()["funding"]
    assert preview["can_save"] and not preview["outside"]
    assert Decimal(preview["balance"]) == 500
    assert Decimal(preview["needed"]) == 1000
    assert Decimal(preview["free"]) == free
    assert Decimal(preview["addition"]) == addition
    assert Decimal(preview["after"]) == after
    assert Decimal(preview["gap_after"]) == gap
    response = client.post(url, payload)
    assert response.status_code == 201
    replay = client.post(url, payload)
    assert replay.status_code == 201 and replay.json()["id"] == response.json()["id"]
    changed = payload | {
        "use_free": payload["defer_coverage"],
        "defer_coverage": payload["use_free"],
    }
    assert client.post(url, changed).status_code == 422
    line = savings.movements.get(movement_type="expense").expense_lines.get()
    assert not line.outside_budget and line.deferred == (after < 0)
    savings.refresh_from_db()
    assert savings.current_balance == 500
    assert funding.balance(groceries) == after
    assert funding.balance(reserve) == 2300 - free
    assert funding.position(owner.budget).gap == gap


@pytest.mark.parametrize("both", ["0", "1"])
def test_short_purchase_requires_exactly_one_choice(client, account, purchase, both):
    data = purchase | {"use_free": both, "defer_coverage": both}
    assert client.post(reverse("expense"), data).status_code == 422
    assert not account.budget.submissions.exists()
    assert account.movements.count() == 1
    assert not account.budget.funding_events.exists()


def test_overdraft_requires_matching_confirmation(client, account, purchase):
    url = reverse("expense")
    payload = purchase | {"amount": "825", "use_free": "0", "defer_coverage": "1"}
    warning = client.post(url, payload)
    assert warning.status_code == 409
    assert warning.json()["projected_balance"] == "-25.00"
    payload["confirmation"] = warning.json()["confirmation"]
    assert client.post(url, payload | {"amount": "890"}).status_code == 422
    assert account.movements.count() == 1
    saved = client.post(url, payload)
    assert saved.status_code == 201
    assert saved.json()["reconcile_accounts"] == [{"id": str(account.pk), "name": account.name}]
    account.refresh_from_db()
    assert account.current_balance == -25


def test_missing_income_stays_after_stale_expense(client, account, purchase):
    url = reverse("expense")
    expense = purchase | {"amount": "825", "use_free": "0", "defer_coverage": "1"}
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
    foreign_envelope = foreign.budget.envelopes.get()
    for field, pk in (("account_id", foreign.pk), ("envelope_id", foreign_envelope.pk)):
        assert client.post(reverse("expense"), purchase | {field: pk}).status_code == 404
    assert account.movements.count() == foreign.movements.count() == 1


def test_preview_is_read_only_without_envelope(client, account, purchase):
    del purchase["envelope_id"], purchase["use_free"]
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
    def open_dialog(*, mobile=False, envelope_id=None):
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
            url = live_server.url + reverse("transactions")
            if envelope_id:
                page.goto(f"{url}?expense_envelope={envelope_id}")
            else:
                page.goto(url)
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
        dialog.locator(".expense-results button").first.click()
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
        dialog.locator("[data-use-free]").check()
        expect(dialog.locator("[data-projected]")).to_have_text("0 ₽")
        button(dialog, "Сохранить и добавить ещё").click()
        expect(amount).to_have_value("")
        expect(comment).to_have_value("")
        expect(day).to_be_visible()
        expect(clock).to_be_visible()
        expect(day).to_have_value("2024-01-02")
        expect(clock).to_have_value("09:10")
        expect(dialog.locator("[name=account_id]")).to_have_value(str(account.pk))
        expect(dialog.locator(".expense-preview")).to_be_hidden()
        expect(dialog.locator(".expense-account strong")).to_have_text("675 ₽")

        def lose_response(route):
            assert route.fetch().status == 201
            route.abort()

        amount.fill("125")
        dialog.locator(".expense-results button").first.click()
        comment.fill("Обед")
        dialog.locator("[data-use-free]").check()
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
    with open_expense(mobile=True) as (page, dialog):
        dialog.locator("[name=amount]").fill("900")
        dialog.locator(".expense-results button").first.click()
        dialog.locator("[data-defer-coverage]").check()
        expect(dialog.locator("[data-projected]")).to_have_text("−900 ₽")
        save, cancel = button(dialog, "Сохранить"), button(dialog, "Отмена")
        more = button(dialog, "Сохранить и добавить ещё")
        assert cancel.bounding_box()["x"] < save.bounding_box()["x"]
        assert more.bounding_box()["y"] > save.bounding_box()["y"]
        save.click()
        expect(button(dialog, "Добавить доход")).to_be_visible()
        expect(dialog.locator(".expense-warning")).to_contain_text("−100 ₽")
        button(dialog, "Подтвердить расход").click()
        expect(dialog).to_be_hidden()
        offer = page.locator(".summary-balance [data-overdraft-offer]")
        expect(offer).to_be_visible()
        page.evaluate("document.fonts.ready")
        assert offer.evaluate("el => el.scrollWidth <= el.clientWidth && !el.matches('.card')")
        link = offer.get_by_role("link", name="Сверить баланс")
        expect(link).to_be_visible()
        expect(link).to_have_attribute("href", f"{reverse('accounts')}#reconcile-{account.pk}")
        link.press("Enter")
        review = page.locator("#reconciliation-dialog")
        expect(review).to_be_visible()
        expect(review.locator("[name=account_id]")).to_have_value(str(account.pk))
        expect(review.locator("[type=submit]")).to_have_text("Баланс верный")
    account.refresh_from_db()
    assert account.current_balance == -100


def select_style(dialog):
    dialog.locator(".icon-trigger").click()
    dialog.locator('[data-icon="finance-card"]').click()
    dialog.locator(".icon-apply").click()
    dialog.locator('[name=color_id][value="18"]').check()


@pytest.mark.browser
@pytest.mark.parametrize("with_child", [False, True])
def test_first_account_and_envelope_resume_purchase(open_expense, owner, with_child):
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
        dialog.locator("[data-create-envelope]").click()
        editor = page.locator("#envelope-editor")
        editor.locator("[name=name]").fill("Продукты")
        editor.locator("[name=envelope_type]").select_option(EnvelopeType.EVERYDAY)
        select_style(editor)
        editor.locator("[type=submit]").click()
        expect(editor).to_be_hidden()
        expect(dialog.locator("[data-choice]")).to_contain_text("Новый конверт · Повседневн")
        if with_child:
            dialog.locator("[data-add-child]").click()
            dialog.locator("[data-child-name]").fill("Обеды")
            dialog.locator("[data-child-draft] .icon-trigger").click()
            picker = page.locator(".icon-picker dialog[open]")
            picker.locator('[data-icon="food-cart"]').click()
            picker.locator(".icon-apply").click()
            dialog.locator("[data-child-apply]").click()
            expect(dialog.locator("[data-choice]")).to_contain_text("Обеды")
        expect(dialog.locator("[data-current]")).to_have_text("0 ₽")
        expect(dialog.locator("[data-projected]")).to_have_text("0 ₽")
        expect(dialog.locator("[name=comment]")).to_have_value("Обед")
        expect(dialog.locator("[name=effective_date]")).to_have_value("2024-01-02")
        button(dialog, "Сохранить").click()
        expect(dialog).to_be_hidden()
    account = owner.budget.accounts.get()
    if with_child:
        assert (
            account.movements.get(movement_type="expense").expense_lines.get().subcategory.name
            == "Обеды"
        )
    assert account.current_balance == 80
    assert (
        account.movements.get(movement_type="expense").expense_lines.get().envelope.name
        == "Продукты"
    )


@pytest.mark.browser
def test_saved_missing_income_survives_discarded_purchase(open_expense, account):
    with open_expense() as (page, dialog):
        button(dialog, "Доп. настройки").click()
        dialog.locator("[name=effective_date]").fill("2024-01-02")
        dialog.locator("[name=amount]").fill("900")
        dialog.locator("[name=comment]").fill("Обед")
        dialog.locator(".expense-results button").first.click()
        dialog.locator("[data-defer-coverage]").check()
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
        expect(dialog.locator(".expense-account strong")).to_have_text("950 ₽")
        expect(dialog.locator("[data-current]")).to_have_text("0 ₽")
        dialog.locator("[data-use-free]").check()
        expect(dialog.locator("[data-projected]")).to_have_text("0 ₽")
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
                expect(balance).to_be_visible(visible=dialog is not expense)
                if dialog is not expense:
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
        picker = dialog.locator("#expense-picker")
        amount.fill("150")
        field = dialog.locator(".expense-amount .expense-field").bounding_box()
        account_box = dialog.locator(".expense-account .expense-field").bounding_box()
        choice = picker.bounding_box()
        assert field["x"] + field["width"] < account_box["x"]
        assert account_box["width"] == pytest.approx(field["width"], abs=1)
        assert account_box["y"] == pytest.approx(field["y"], abs=1)
        assert choice["y"] > field["y"] + field["height"]
        dialog.locator(".expense-results button").first.click()
        expect(dialog.locator("[data-choice]")).to_contain_text("Продукты")
        expect(dialog.locator("[data-use-free]")).to_be_visible()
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
        expect(dialog.locator(".expense-account strong")).to_have_text("200 ₽")
        expect(dialog.locator("[data-current]")).to_have_text("0 ₽")
        dialog.locator("[data-use-free]").check()
        button(dialog, "Сохранить").click()
        expect(dialog).to_be_hidden()
    other.refresh_from_db()
    assert other.current_balance == 50
    assert account.movements.count() == 1


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
def test_summary_compares_only_the_selected_envelope(
    open_expense, owner, account, allocate, mobile
):
    groceries = account.budget.envelopes.get()
    reserve = create_envelope(
        owner,
        revision=account.budget.revision,
        draft=EnvelopeDraft(
            name="Резерв", envelope_type=EnvelopeType.RESERVE, icon_id="home-house", color_id="18"
        ),
    )
    allocate(reserve, 100)
    allocate(groceries, 500)
    with open_expense(mobile=mobile, envelope_id=groceries.pk) as (page, dialog):
        current = dialog.locator("[data-current]")
        after = dialog.locator("[data-projected]")
        amount = dialog.locator("[name=amount]")
        now = dialog.locator("[name=coverage][value=now]")
        later = dialog.locator("[name=coverage][value=later]")
        for theme in ("light", "dark"):
            page.locator("html").evaluate("(el,t) => el.dataset.theme=t", theme)
            amount.fill("1500")
            expect(current).to_have_text("500 ₽")
            expect(after).to_have_text("−1 000 ₽")
            expect(dialog.locator("[data-available]")).to_contain_text("200 ₽")
            later.check()
            expect(button(dialog, "Сохранить")).to_be_enabled()
            expect(after).to_have_text("−1 000 ₽")
            now.check()
            expect(after).to_have_text("−800 ₽")
            expect(dialog.locator("[data-funding-hint]")).to_contain_text("800 ₽")
            amount.fill("700")
            expect(now).not_to_be_checked()
            now.check()
            expect(after).to_have_text("0 ₽")
            amount.fill("250")
            expect(current).to_have_text("500 ₽")
            expect(after).to_have_text("250 ₽")
            expect(dialog.locator("[data-funding]")).to_be_hidden()
            expect(dialog.locator(".expense-preview")).not_to_contain_text(account.name)
        button(dialog, "Сохранить").click()
        expect(dialog).to_be_hidden()
    assert funding.balance(groceries) == 250
    account.refresh_from_db()
    assert account.current_balance == 550


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
def test_envelope_search_and_funding(open_expense, account, mobile):
    envelope = account.budget.envelopes.get()
    child = envelope.subcategories.create(name="Рынки", icon_id="food-cart")
    with open_expense(mobile=mobile, envelope_id=envelope.pk) as (page, dialog):
        page.set_viewport_size({"width": 390 if mobile else 1440, "height": 680})
        choice = dialog.locator("[data-choice]")
        amount = dialog.locator("[name=amount]")
        save = button(dialog, "Сохранить")
        use_free = dialog.locator("[data-use-free]")
        expect(choice).to_contain_text("Продукты")
        amount.fill("900")
        later = dialog.locator("[data-defer-coverage]")
        expect(dialog.locator(".expense-preview h3")).to_have_text("«Продукты» после покупки")
        expect(dialog.locator("[data-current]")).to_have_text("0 ₽")
        expect(dialog.locator("[data-projected]")).to_have_text("−900 ₽")
        expect(later).to_be_visible()
        expect(later).not_to_be_checked()
        expect(use_free).not_to_be_checked()
        expect(save).to_be_disabled()
        later.check()
        expect(save).to_be_enabled()
        expect(dialog.locator("[data-projected]")).to_have_text("−900 ₽")
        use_free.check()
        expect(later).not_to_be_checked()
        expect(dialog.locator("[data-projected]")).to_have_text("−100 ₽")
        expect(save).to_be_enabled()
        for theme in ("light", "dark"):
            page.locator("html").evaluate("(el,t) => el.dataset.theme=t", theme)
            choice.click()
            search = dialog.get_by_label("Конверт или категория")
            expect(search).to_be_focused()
            search.fill("рынк")
            rows = dialog.locator(".expense-results button")
            expect(rows).to_have_count(1)
            expect(rows).to_contain_text("Продукты")
            rows.click()
            expect(choice).to_contain_text("Рынки")
            amount.fill("150")
            expect(dialog.locator("[data-free-amount]")).to_have_text("150 ₽")
            expect(save).to_be_disabled()
            use_free.check()
            expect(save).to_be_enabled()
            expect(dialog.locator("[data-projected]")).to_have_text("0 ₽")
            page.evaluate("document.fonts.ready")
            assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth")
            amount.fill("100")
            expect(use_free).not_to_be_checked()
            expect(dialog.locator("[data-free-amount]")).to_have_text("100 ₽")
            expect(save).to_be_disabled()
        use_free.check()
        save.click()
        expect(dialog).to_be_hidden()
    expense = account.movements.get(movement_type="expense")
    assert expense.expense_lines.get().subcategory_id == child.pk
    assert expense.amount == -100


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_inline_subcategory_belongs_to_saved_purchase_only(open_expense, account, mobile, theme):
    envelope = account.budget.envelopes.get()
    for save in (False, True):
        with open_expense(mobile=mobile) as (page, dialog):
            page.locator("html").evaluate("(el,t) => el.dataset.theme=t", theme)
            amount = dialog.locator("[name=amount]")
            add = dialog.locator("[data-add-child]")
            draft = dialog.locator("[data-child-draft]")
            name = draft.locator("[data-child-name]")
            apply = draft.locator("[data-child-apply]")
            choice = dialog.locator("[data-choice]")
            expect(add).to_be_hidden()
            amount.fill("125")
            dialog.locator(".expense-results button").filter(has_text="Продукты").click()
            add.click()
            if not save:
                name.fill("Черновик")
                draft.locator("[data-child-cancel]").click()
                expect(draft).to_be_hidden()
                expect(choice).to_contain_text("Продукты")
                add.click()
            expect(name).to_have_value("")
            name.fill("Пекарня")
            expect(apply).to_be_disabled()
            draft.locator(".icon-trigger").click()
            picker = page.locator(".icon-picker dialog[open]")
            picker.locator('[data-icon="food-cart"]').click()
            picker.locator(".icon-apply").click()
            expect(apply).to_be_enabled()
            page.evaluate("document.fonts.ready")
            assert draft.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            apply.click()
            expect(draft).to_be_hidden()
            expect(choice).to_contain_text("Пекарня")
            expect(amount).to_have_value("125")
            expect(dialog.locator("[data-free-amount]")).to_have_text("125 ₽")
            if save:
                dialog.locator("[data-use-free]").check()
                button(dialog, "Сохранить").click()
                expect(dialog).to_be_hidden()
            else:
                dialog.locator(".modal-footer [data-close]").click()
                page.locator("#discard-dialog [value=confirm]").click()
                expect(dialog).to_be_hidden()
        if not save:
            assert not envelope.subcategories.exists()
            assert not account.movements.filter(movement_type="expense").exists()
    child = envelope.subcategories.get()
    assert (child.name, child.icon_id) == ("Пекарня", "food-cart")
    purchase = account.movements.get(movement_type="expense")
    assert purchase.expense_lines.get().subcategory_id == child.pk
    account.refresh_from_db()
    assert account.current_balance == 675


@pytest.mark.browser
def test_discard_new_envelope_with_purchase(open_expense, account):
    with open_expense(mobile=True) as (page, dialog):
        dialog.locator("[name=amount]").fill("100")
        dialog.get_by_label("Конверт или категория").fill("Досуг")
        dialog.locator("[data-create-envelope]").click()
        editor = page.locator("#envelope-editor")
        expect(editor.locator("[name=name]")).to_have_value("Досуг")
        editor.locator("[name=envelope_type]").select_option(EnvelopeType.EVERYDAY)
        select_style(editor)
        editor.locator("[type=submit]").click()
        expect(dialog.locator("[data-choice]")).to_contain_text("Досуг")
        expect(dialog.locator("[data-use-free]")).to_be_hidden()
        expect(button(dialog, "Сохранить")).to_be_enabled()
        button(dialog, "Отмена").click()
        page.locator("#discard-dialog [value=confirm]").click()
        expect(dialog).to_be_hidden()
    assert account.budget.envelopes.count() == 1
    assert not account.movements.filter(movement_type="expense").exists()
