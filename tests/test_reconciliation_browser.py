import re
from contextlib import contextmanager
from datetime import date

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright
from test_standalone_funding import envelope

from access.models import UserPreferences
from access.services import create_user
from accounts.models import Reconciliation
from accounts.services import create_account, new_creation_key
from envelopes.funding import balances
from envelopes.models import Envelope, EnvelopeType
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.models import ExpenseLine, Transfer

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.browser]


@pytest.fixture
def owner(client):
    user = create_user("reconciliation_browser_example")
    client.force_login(user)
    return user


def account(owner, *, second=False):
    return create_account(
        owner,
        name="Запасной" if second else "Основной",
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=45000,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=int(second),
    )


@pytest.fixture
def visit(live_server, request, settings, owner, client):
    @contextmanager
    def open_page(*, mobile=False, dark=None):
        if dark is None:
            dark = mobile
        if dark:
            UserPreferences.objects.update_or_create(user=owner, defaults={"theme": "dark"})
        cookie = settings.SESSION_COOKIE_NAME
        width, height = (390, 844) if mobile else (1366, 768)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=request.config.getoption("--browser-channel")
            )
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.set_default_timeout(8000)
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            try:
                page.goto(live_server.url + reverse("accounts"))
                yield page
            finally:
                browser.close()

    return open_page


def review(page, card, *, from_editor=False):
    if from_editor:
        page.locator(f".edit-account[data-account-id='{card.pk}']").click()
        page.locator("#create-account [data-reconcile-edit]").click()
    else:
        page.locator("[data-open-reconciliation]").click()
    dialog = page.locator("#reconciliation-dialog")
    expect(dialog.locator("[name=account_id]")).to_have_value(str(card.pk))
    expect(dialog.locator("[type=submit]")).to_be_enabled()
    return dialog


def difference(dialog, expected):
    expect(dialog.locator("[data-reconciliation-difference]")).to_have_text(expected + " ₽")
    expect(dialog.locator("[type=submit]")).to_be_enabled()
    hint = dialog.get_by_text(
        "Корректировка изменит баланс счёта, но не повлияет на доходы и расходы.", exact=True
    )
    if expected == "0":
        expect(hint).to_be_hidden()
    else:
        expect(hint).to_be_visible()


def save(page, dialog):
    dialog.locator("[type=submit]").click()
    expect(page.locator(".toast [role=status]")).to_have_text("Баланс сверен")


def test_no_active_accounts_disables_reconciliation(visit):
    with visit() as page:
        expect(page.locator("[data-open-reconciliation]")).to_be_disabled()


def test_match_without_retyping_then_show_last_check(owner, visit):
    card = account(owner)
    with visit() as page:
        dialog = review(page, card)
        expect(dialog.locator("[data-reconciliation-last]")).to_have_text("Ещё не сверялся")
        expect(dialog.locator("[name=observed_balance]")).to_have_value(re.compile(r"45\s000"))
        difference(dialog, "0")
        expect(dialog.locator("[name=comment]")).to_be_hidden()
        expect(dialog.locator("[data-reconciliation-add]")).to_be_hidden()
        expect(dialog.locator("[type=submit]")).to_have_text("Баланс верный")
        save(page, dialog)
        dialog = review(page, card)
        last_check = dialog.locator("[data-reconciliation-last]").inner_text()
    check = card.reconciliations.get()
    day = card.budget.local_date(check.confirmed_at)
    assert day.strftime("%d.%m.%Y") in last_check
    assert check.adjustment_id is None
    assert card.movements.count() == 1


@pytest.mark.parametrize("mobile", [False, True])
def test_cancel_switch_keeps_observed_balance_and_comment(owner, visit, mobile):
    first = account(owner)
    second = account(owner, second=True)
    with visit(mobile=mobile) as page:
        dialog = review(page, first)
        observed = dialog.locator("[name=observed_balance]")
        observed.fill("44500")
        difference(dialog, "−500")
        comment = dialog.locator("[name=comment]")
        comment.fill("Проверить покупку")
        select = dialog.locator("[name=account_id]")
        if select.evaluate("el => getComputedStyle(el).appearance === 'base-select'"):
            arrow = dialog.locator(".expense-account .expense-field > svg").bounding_box()
            x = arrow["x"] + arrow["width"] / 2
            y = arrow["y"] + arrow["height"] / 2
            page.mouse.click(x, y)
            expect(dialog.locator("select:open")).to_have_count(1, timeout=1000)
            page.mouse.click(x, y)
            expect(dialog.locator("select:open")).to_have_count(0, timeout=1000)
            expect(select).to_have_value(str(first.pk))
        select.select_option(str(second.pk))
        prompt = page.locator("#discard-dialog")
        prompt.locator("[value=cancel]").click()
        expect(select).to_have_value(str(first.pk))
        expect(observed).to_have_value(re.compile(r"44\s500"))
        expect(comment).to_have_value("Проверить покупку")
        select.select_option(str(second.pk))
        prompt.locator("[value=confirm]").click()
        expect(select).to_have_value(str(second.pk))
        difference(dialog, "0")
        expect(comment).to_have_value("")
    assert not Reconciliation.objects.exists()


def test_phone_adjustment_validation_and_uncertain_retry(owner, visit):
    card = account(owner)
    with visit(mobile=True) as page:
        page.set_viewport_size({"width": 320, "height": 568})
        dialog = review(page, card)
        observed = dialog.locator("[name=observed_balance]")
        observed.fill("44500,005")
        expect(observed).to_have_attribute("aria-invalid", "true")
        expect(dialog.locator("[type=submit]")).to_be_disabled()
        observed.fill("44500")
        difference(dialog, "−500")
        expect(dialog.locator("[type=submit]")).to_have_text("Сохранить корректировку")
        expect(dialog).to_contain_text("После корректировки")
        expect(dialog.locator("#reconciliation-actions")).to_be_hidden()
        dialog.locator("[data-reconciliation-add]").click()
        expect(dialog.locator("[data-reconciliation-entry=transfer]")).to_be_disabled()
        dialog.locator("[data-reconciliation-add]").click()
        expect(dialog.locator("#reconciliation-actions")).to_be_hidden()
        dialog.locator("[name=comment]").fill("Сверка с банком")
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        def lose_response(route):
            assert route.fetch().status == 201
            route.abort()

        page.route("**" + reverse("reconciliation"), lose_response, times=1)
        dialog.locator("[type=submit]").click()
        expect(dialog.locator("[data-retry]")).to_be_visible()
        expect(observed).to_be_disabled()
        dialog.locator("[data-retry]").click()
        expect(page.locator(".toast [role=status]")).to_have_text("Баланс сверен")
        expect(page.get_by_role("article")).to_contain_text("44 500 ₽")
    check = card.reconciliations.get()
    assert check.adjustment.amount == -500
    assert check.adjustment.comment == "Сверка с банком"
    assert card.movements.count() == 2


@pytest.mark.parametrize("mobile", [True, False])
@pytest.mark.parametrize("dark", [True, False])
def test_choose_release_before_saving_adjustment(owner, visit, allocate, mobile, dark):
    card = account(owner)
    pk = envelope(owner, "Лечение", "reserve") if mobile else envelope(owner, "Продукты")
    allocate(Envelope.objects.get(pk=pk), 44800)
    with visit(mobile=mobile, dark=dark) as page:
        if mobile:
            page.set_viewport_size({"width": 320, "height": 568})
        dialog = review(page, card)
        dialog.locator("[name=observed_balance]").fill("44500")
        expect(dialog.locator("[data-reconciliation-needed]")).to_contain_text("300")
        submit = dialog.locator("[type=submit]")
        expect(submit).to_be_disabled()
        dialog.locator("[data-reconciliation-pick]").click()
        if mobile:
            dialog.locator("[data-release-protected] summary").click()
        amount = dialog.locator(f"[data-release-id='{pk}']")
        amount.focus()
        expect(amount).to_be_focused()
        amount.fill("200")
        expect(dialog.locator("[data-reconciliation-needed]")).to_contain_text("100")
        expect(submit).to_be_disabled()
        amount.fill("300")
        expect(submit).to_be_enabled()
        dialog.locator("[data-reconciliation-totals] summary").click()
        expect(dialog.locator("[data-reconciliation-totals]")).to_contain_text("Средства в бюджете")
        page.evaluate("document.fonts.ready")
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        save(page, dialog)
    assert balances(owner.budget) == {pk: 44500}
    assert card.reconciliations.get().adjustment.amount == -500


@pytest.mark.parametrize("dark", [False, True])
@pytest.mark.parametrize("width,height", [(320, 480), (1366, 480)])
def test_short_window_release_by_keyboard(owner, visit, allocate, dark, width, height):
    card = account(owner)
    pk = envelope(owner, "Лечение", "reserve")
    allocate(Envelope.objects.get(pk=pk), 44800)
    with visit(dark=dark) as page:
        page.set_viewport_size({"width": width, "height": height})
        dialog = review(page, card)
        dialog.locator("[name=observed_balance]").fill("44500")
        pick = dialog.locator("[data-reconciliation-pick]")
        expect(pick).to_be_visible()
        pick.press("Enter")
        summary = dialog.locator("[data-release-protected] summary")
        expect(summary).to_be_focused()
        page.keyboard.press("Enter")
        page.keyboard.press("Tab")
        field = dialog.locator("[data-release-id]")
        expect(field).to_be_focused()
        page.keyboard.type("300")
        submit = dialog.locator("[type=submit]")
        expect(submit).to_be_enabled()
        expect(field).to_be_focused()
        page.keyboard.press("Tab")
        expect(dialog.locator("[data-reconciliation-totals] summary")).to_be_focused()
        page.keyboard.press("Enter")
        page.keyboard.press("Tab")
        expect(dialog.locator("[data-reconciliation-cancel]")).to_be_focused()
        page.keyboard.press("Tab")
        expect(submit).to_be_focused()
        page.evaluate("document.fonts.ready")
        expect(submit).to_be_in_viewport(ratio=1)
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.keyboard.press("Enter")
        expect(page.locator(".toast [role=status]")).to_have_text("Баланс сверен")
    assert balances(owner.budget) == {pk: 44500}


def test_review_corrected_release_in_history(owner, visit, allocate):
    card = account(owner)
    pk = envelope(owner, "Продукты")
    allocate(Envelope.objects.get(pk=pk), 44800)
    with visit(mobile=True) as page:
        dialog = review(page, card)
        dialog.locator("[name=observed_balance]").fill("44500")
        dialog.locator("[data-reconciliation-pick]").click()
        dialog.locator("[data-release-id]").fill("300")
        save(page, dialog)
        page.goto(page.url.replace(reverse("accounts"), reverse("transactions")))
        page.locator("[data-row]").click()
        detail = page.locator("#operation-detail")
        detail.locator("[name=amount]").fill("-400")
        detail.get_by_role("button", name="Сохранить", exact=True).click()
        expect(detail.locator("[data-receipt-limit]")).to_contain_text("200")
        confirm = detail.get_by_role("button", name="Подтвердить", exact=True)
        expect(confirm).to_be_disabled()
        detail.locator("[data-receipt-id]").fill("200")
        detail.locator("[data-receipt-apply]").click()
        confirm.click()
        expect(detail).to_be_hidden()
    assert balances(owner.budget) == {pk: 44600}
    card.refresh_from_db()
    assert card.current_balance == 44600


def test_overdraft_requires_fresh_acceptance(owner, visit):
    card = account(owner)
    account(owner, second=True)
    with visit() as page:
        dialog = review(page, card)
        observed = dialog.locator("[name=observed_balance]")
        consent = dialog.locator("[name=confirm_overdraft]")
        submit = dialog.locator("[type=submit]")
        for value in ("-50", "-60"):
            observed.fill(value)
            expect(consent).to_be_visible()
            expect(consent).not_to_be_checked()
            expect(submit).to_be_disabled()
            consent.check()
            expect(submit).to_be_enabled()
        save(page, dialog)
    card.refresh_from_db()
    assert card.current_balance == -60


def groceries(owner, card):
    create_envelope(
        owner,
        revision=card.budget.revision,
        draft=EnvelopeDraft(
            name="Продукты",
            icon_id="home-house",
            color_id="01",
            envelope_type=EnvelopeType.EVERYDAY,
        ),
    )


def enter(page, dialog, card, kind, amount):
    dialog.locator("[data-reconciliation-add]").click()
    dialog.locator(f"[data-reconciliation-entry={kind}]").click()
    entry = page.locator(f"#{kind}-dialog")
    field = "source_id" if kind == "transfer" else "account_id"
    expect(entry.locator(f"[name={field}]")).to_have_value(str(card.pk))
    expect(entry.locator("[name=amount]")).to_have_value("")
    entry.locator("[name=amount]").fill(str(amount))
    if kind == "expense":
        entry.locator(".expense-results button").first.click()
        entry.locator("[data-use-free]").check()
    entry.locator("[type=submit]").first.click()
    expect(entry).to_be_hidden()
    expect(dialog).to_be_visible()


def test_review_keeps_nested_income_after_discarding_purchase(owner, visit):
    card = account(owner)
    account(owner, second=True)
    card.budget.refresh_from_db()
    groceries(owner, card)
    with visit() as page:
        dialog = review(page, card)
        dialog.locator("[name=observed_balance]").fill("45500")
        difference(dialog, "+500")
        dialog.locator("[data-reconciliation-add]").click()
        dialog.locator("[data-reconciliation-entry=expense]").click()
        expense = page.locator("#expense-dialog")
        expense.locator("[name=amount]").fill("45100")
        expense.locator(".expense-results button").first.click()
        expense.locator("[data-use-free]").check()
        expense.locator("[type=submit]").click()
        expense.get_by_role("button", name="Добавить доход").click()
        income = page.locator("#income-dialog")
        expect(income.get_by_role("button", name="Доп. настройки")).to_have_attribute(
            "aria-expanded", "true"
        )
        expect(income.locator("[name=effective_time]")).to_have_value("")
        income.locator("[name=effective_time]").fill("09:10")
        income.locator("[name=amount]").fill("500")
        income.locator("[type=submit]").click()
        expect(income).to_be_hidden()
        expense.get_by_role("button", name="Отмена").click()
        page.locator("#discard-dialog [value=confirm]").click()
        difference(dialog, "0")
        save(page, dialog)
    card.refresh_from_db()
    assert card.current_balance == 45500
    assert card.movements.get(movement_type="income").amount == 500
    assert card.movements.count() == 2
    assert card.reconciliations.get().adjustment_id is None


def test_two_missing_purchases_return_to_review_without_double_debit(owner, visit):
    account(owner)
    card = account(owner, second=True)
    groceries(owner, card)
    with visit(mobile=True) as page:
        dialog = review(page, card, from_editor=True)
        observed = dialog.locator("[name=observed_balance]")
        observed.fill("44500")
        difference(dialog, "−500")
        dialog.locator("[name=comment]").fill("Проверить покупки")
        enter(page, dialog, card, "expense", 300)
        difference(dialog, "−200")
        expect(observed).to_have_value(re.compile(r"44\s500"))
        expect(dialog.locator("[data-reconciliation-balance]")).to_have_text("44 700 ₽")
        expect(dialog.locator("[name=comment]")).to_have_value("Проверить покупки")
        enter(page, dialog, card, "expense", 200)
        difference(dialog, "0")
        expect(dialog.locator("[name=comment]")).to_be_hidden()
        expect(dialog.locator("[type=submit]")).to_have_text("Баланс верный")
        save(page, dialog)
    card.refresh_from_db()
    assert card.current_balance == 44500
    assert card.reconciliations.get().adjustment_id is None
    assert card.movements.count() == 3
    assert ExpenseLine.objects.count() == 2


@pytest.mark.parametrize("kind", ["expense", "income", "transfer"])
def test_cancel_review_preserves_saved_transaction_on_selected_account(owner, visit, kind):
    other = account(owner)
    card = account(owner, second=True)
    if kind == "expense":
        groceries(owner, card)
    income = kind == "income"
    with visit() as page:
        dialog = review(page, other)
        dialog.locator("[name=account_id]").select_option(str(card.pk))
        observed = dialog.locator("[name=observed_balance]")
        observed.fill("45500" if income else "44500")
        difference(dialog, "+500" if income else "−500")
        enter(page, dialog, card, kind, 300)
        difference(dialog, "+200" if income else "−200")
        expect(observed).to_have_value(re.compile(r"45\s500" if income else r"44\s500"))
        dialog.locator("[data-reconciliation-cancel]").click()
        page.locator("#discard-dialog").get_by_role("button", name="Не сохранять").click()
        tile = page.get_by_role("article").filter(has_text="Запасной")
        expect(tile).to_contain_text("45 300 ₽" if income else "44 700 ₽")
    card.refresh_from_db()
    other.refresh_from_db()
    assert card.current_balance == (45300 if income else 44700)
    assert other.current_balance == (45300 if kind == "transfer" else 45000)
    assert card.movements.count() == 2
    assert not Reconciliation.objects.exists()
    if kind == "transfer":
        assert Transfer.objects.get().outgoing.account_id == card.pk


def test_stale_confirmation_refreshes_observed_balance_and_requires_another_click(owner, visit):
    card = account(owner)
    with visit() as page:
        dialog = review(page, card)
        dialog.locator("[name=observed_balance]").fill("45500")
        difference(dialog, "+500")
        other = page.context.new_page()
        other.goto(page.url.replace(reverse("accounts"), reverse("transactions")))
        other.locator("[data-open-income]").click()
        income = other.locator("#income-dialog")
        income.locator("[name=amount]").fill("500")
        income.locator("[type=submit]").click()
        expect(income).to_be_hidden()
        other.close()
        page.bring_to_front()
        dialog.locator("[type=submit]").click()
        difference(dialog, "0")
        expect(dialog.locator("[name=observed_balance]")).to_have_value(re.compile(r"45\s500"))
        expect(dialog.locator("[type=submit]")).to_have_text("Баланс верный")
        expect(dialog.locator("[role=alert]")).to_contain_text("Бюджет изменился")
        save(page, dialog)
    assert card.reconciliations.get().adjustment_id is None
    assert card.movements.count() == 2
