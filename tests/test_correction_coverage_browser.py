from contextlib import contextmanager
from datetime import date, time
from uuid import uuid4

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key
from envelopes.funding import balance
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.services import post_expense

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
DAY = date(2024, 4, 10)


@pytest.fixture
def correction(live_server, client, settings, request, allocate, reserved, theme):
    user = create_user("correction_coverage")
    client.force_login(user)
    UserPreferences.objects.update_or_create(user=user, defaults={"theme": theme})
    card = create_account(
        user,
        name="Карта",
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=1000,
        opening_date=date(2024, 4, 1),
        creation_key=new_creation_key(),
        revision=0,
    )
    budget = user.budget

    def envelope(name):
        budget.refresh_from_db()
        return create_envelope(
            user,
            revision=budget.revision,
            draft=EnvelopeDraft(
                name=name, envelope_type="everyday", icon_id="food-cart", color_id="17"
            ),
        )

    groceries, transport = envelope("Продукты"), envelope("Транспорт")
    allocate(groceries, 200, day=DAY)
    if reserved:
        allocate(envelope("Здоровье"), reserved, day=DAY)
    budget.refresh_from_db()
    post_expense(
        user,
        revision=budget.revision,
        account_id=card.pk,
        envelope_id=groceries.pk,
        amount=200,
        effective_date=DAY,
        effective_time=time(10),
        submission_key=uuid4(),
    )

    @contextmanager
    def open_editor():
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=request.config.getoption("--browser-channel")
            )
            try:
                page = browser.new_page(reduced_motion="reduce")
                cookie = settings.SESSION_COOKIE_NAME
                page.context.add_cookies(
                    [
                        {
                            "name": cookie,
                            "value": client.cookies[cookie].value,
                            "url": live_server.url,
                        }
                    ]
                )
                page.goto(live_server.url + reverse("transactions") + "?month=2024-04")
                yield page, card, groceries, transport
            finally:
                browser.close()

    return open_editor


@pytest.mark.parametrize(
    ("reserved", "theme", "width", "move", "after"),
    [
        (0, "light", 1366, False, -200),
        (700, "dark", 320, True, -100),
        (800, "light", 390, False, -200),
    ],
)
def test_signed_expense_coverage(correction, reserved, width, move, after):
    with correction() as (page, card, groceries, transport):
        page.set_viewport_size({"width": width, "height": 720})
        page.locator("[data-row][data-kind=expense]").click()
        dialog = page.locator("#operation-detail")
        amount = dialog.locator("[name=amount]")
        if move:
            dialog.locator("[data-choice]").click()
            dialog.locator("#correction-picker button").filter(has_text="Транспорт").click()
        else:
            amount.fill("400")
        dialog.get_by_role("button", name="Сохранить", exact=True).click()
        coverage = dialog.locator("[data-correction-coverage]")
        free = coverage.locator("[value=free]")
        later = coverage.locator("[value=later]")
        confirm = dialog.get_by_role("button", name="Подтвердить", exact=True)
        expect(coverage.locator("[data-needed]")).to_have_text("200 ₽")
        page.evaluate("document.fonts.ready")
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        if move:
            expect(later).to_be_checked()
            expect(coverage.locator("[data-available]")).to_have_text("100 ₽")
            free.check()
            expect(free).to_be_focused()
            expect(coverage.locator("[data-coverage-result]")).to_contain_text("100 ₽")
        elif not reserved:
            expect(free).to_be_checked()
            # A failed switch must invalidate the previous signature, including keyboard submission.
            endpoint = dialog.locator("form").evaluate("form => form.action")
            page.route(endpoint, lambda route: route.abort(), times=1)
            later.check()
            expect(dialog.get_by_role("alert")).to_be_focused()
            expect(confirm).to_be_disabled()
            expect(dialog.locator(".transfer-preview")).to_be_hidden()
            page.keyboard.press("Escape")
            expect(amount).to_have_value("400")
            dialog.locator("[data-delete]").click()
            expect(dialog.locator("[data-deleting]")).to_be_visible()
            expect(coverage).to_be_hidden()
            dialog.locator("[data-cancel-edit]").click()
            dialog.get_by_role("button", name="Сохранить", exact=True).click()
            expect(free).to_be_checked()
            later.check()
            expect(later).to_be_focused()
        else:
            expect(coverage.get_by_role("radio")).to_have_count(0)
            expect(coverage).to_contain_text("Дефицит можно закрыть позже")
        target = transport if move else groceries
        row = dialog.locator("tbody tr").filter(has_text=target.name)
        expect(row.locator("td").last).to_have_text(f"{after} ₽")
        confirm.click()
        expect(dialog).to_be_hidden()
    card.refresh_from_db()
    assert card.current_balance == (800 if move else 600)
    assert balance(target) == after
    if move:
        assert balance(groceries) == 200
