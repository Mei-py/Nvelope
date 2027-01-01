"""Exercise block 6 split, bill acknowledgement and archive controls with Chromium."""

import os
import re
from contextlib import contextmanager
from pathlib import Path

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright
from test_reallocation import seed
from test_standalone_funding import account, envelope

from access.models import UserPreferences
from access.services import create_user
from envelopes.funding import balances, position
from envelopes.models import Envelope, FundingEvent, PaymentSchedule
from envelopes.payments import create_payment

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
SCREENS = pytest.mark.parametrize(
    ("width", "theme"), [(w, t) for w in (1440, 390) for t in ("light", "dark")]
)


@pytest.fixture
def owner(client, theme):
    user = create_user("move_browser")
    account(user, "Карта", 30000)
    UserPreferences.objects.update_or_create(user=user, defaults={"theme": theme})
    client.force_login(user)
    return user


@pytest.fixture
def open_overview(live_server, request, settings, client, width, theme):
    @contextmanager
    def open_page():
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=request.config.getoption("--browser-channel"))
            try:
                page = browser.new_page(
                    viewport={"width": width, "height": 620 if width == 1440 else 740},
                    reduced_motion="reduce",
                )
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
                page.goto(live_server.url + reverse("envelopes"))
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                yield page
            finally:
                browser.close()

    return open_page


def check_layout(page):
    dialog = page.locator("#reallocation")
    expect(dialog).to_be_visible()
    page.evaluate("document.fonts.ready")
    expect(dialog).to_be_in_viewport(ratio=0.99)
    assert dialog.locator(":scope, .modal-body:visible, .modal-footer:visible").evaluate_all(
        "els => els.every(el => el.scrollWidth <= el.clientWidth + 1)"
    )
    expect(page.locator("#move-save")).to_be_in_viewport(ratio=0.99)
    assert page.locator("#move-save").evaluate("el=>el.getBoundingClientRect().height >= 44")


def capture(page, name):
    if folder := os.environ.get("REALLOCATION_SCREENSHOTS"):
        theme = page.locator("html").get_attribute("data-theme")
        page.evaluate("document.fonts.ready")
        page.locator("#reallocation").screenshot(
            path=Path(folder) / f"{name}-{page.viewport_size['width']}-{theme}.png",
            animations="disabled",
        )


def add(page, pk, amount, search=None):
    page.locator("#move-add").click()
    picker = page.locator("#move-picker")
    if search:
        picker.locator("input[type=search]").fill(search)
    picker.locator(f'button[data-id="{pk}"]').click()
    row = page.locator("[data-move-row]").last
    row.locator("input").fill(amount)
    return row


def details(page, pk):
    page.locator(f'[data-envelope-card="{pk}"] [data-open-envelope]').click()
    return page.locator("#envelope-details")


@SCREENS
def test_split_search_remainder_cancel_and_submit(owner, open_overview, allocate):
    source = seed(owner, allocate, "Отпуск", 10000, "savings")
    food = envelope(owner, "Продукты")
    health = envelope(owner, "Обследования и медицинские консультации", "reserve")
    with open_overview() as page:
        launcher = page.locator(".summary-actions [data-reallocate]")
        launcher.press("Enter")
        page.locator("#move-source").click()
        page.locator(f'#move-picker button[data-id="{source}"]').click()
        add(page, food, "5000", "прод")
        add(page, health, "3000", "медиц")
        last = add(page, "free", "2000,01")
        save = page.locator("#move-save")
        expect(save).to_be_disabled()
        last.get_by_text("Вся сумма", exact=True).click()
        expect(last.locator("input")).to_have_value(re.compile(r"2\s?000"))
        expect(save).to_be_enabled()
        page.locator("#move-comment").fill("Планы на месяц")
        check_layout(page)
        expect(page.locator("#move-total")).to_be_in_viewport(ratio=0.99)
        page.keyboard.press("Escape")
        page.locator('#discard-dialog [value="cancel"]').click()
        expect(page.locator("#move-comment")).to_have_value("Планы на месяц")
        page.keyboard.press("Escape")
        page.locator('#discard-dialog [value="confirm"]').click()
        expect(launcher).to_be_focused()
        details(page, source).locator("[data-reallocate]").click()
        expect(page.locator("#move-source")).to_contain_text("Отпуск")
        add(page, food, "5000")
        add(page, health, "3000")
        add(page, "free", "2000")
        page.locator("#move-comment").fill("Планы на месяц")
        expect(save).to_be_enabled()
        capture(page, "split")
        with page.expect_navigation():
            save.click()
    assert balances(owner.budget) == {source: 0, food: 5000, health: 3000}
    assert FundingEvent.objects.get(kind="reallocation").comment == "Планы на месяц"


@SCREENS
def test_bill_warning_then_archive_with_independent_choice(owner, open_overview, allocate):
    source = seed(owner, allocate, "ЖКХ", 10000, "required")
    target = envelope(owner, "Дом", "required")
    budget = owner.budget
    budget.refresh_from_db()
    bill = create_payment(budget, source, "Квартплата", 9000, budget.local_date())
    with open_overview() as page:
        details(page, source).locator("[data-reallocate]").click()
        row = add(page, target, "4000")
        ack = page.locator("#move-ack")
        save = page.locator("#move-save")
        expect(ack).to_be_visible()
        expect(ack).not_to_be_checked()
        expect(save).to_be_disabled()
        ack.check()
        expect(save).to_be_enabled()
        row.locator("input").fill("1000")
        expect(ack).to_be_hidden()
        expect(save).to_be_enabled()
        page.keyboard.press("Escape")
        page.locator('#discard-dialog [value="confirm"]').click()
        page.reload()
        details(page, source).locator("[data-archive]").click()
        row = add(page, target, "9999")
        expect(save).to_be_disabled()
        row.locator("input").fill("10000")
        expect(save).to_be_enabled()
        save.click()
        selection = page.locator(f'#reallocation select[data-schedule="{bill.schedule_id}"]')
        expect(selection).to_be_visible()
        expect(save).to_be_disabled()
        selection.select_option("none")
        expect(ack).to_be_visible()
        expect(save).to_be_disabled()
        selection.select_option(str(target))
        expect(ack).to_be_hidden()
        expect(save).to_be_enabled()
        check_layout(page)
        capture(page, "archive")
        with page.expect_navigation():
            save.click()
        expect(page.locator(f'[data-envelope-card="{source}"]')).to_have_count(0)
    assert Envelope.objects.get(pk=source).archived_at
    assert PaymentSchedule.objects.get(pk=bill.schedule_id).envelope_id == target
    assert balances(budget) == {source: 0, target: 10000}
    assert FundingEvent.objects.filter(kind="reallocation").count() == 1


@pytest.mark.parametrize(("width", "theme"), [(320, "dark"), (1440, "light")])
def test_release_covers_gap_before_free_funds(owner, open_overview, allocate):
    source = seed(owner, allocate, "Отпуск", 30000, "savings")
    seed(owner, allocate, "Здоровье", 3000, "reserve")
    assert position(owner.budget).gap == 3000
    with open_overview() as page:
        details(page, source).locator("[data-reallocate]").click()
        add(page, "free", "4000")
        expect(page.locator("#move-effect")).to_contain_text("на покрытие нехватки")
        report = page.locator("#move-report")
        expect(report).to_contain_text("Нехватка в бюджете")
        expect(report).to_contain_text("1 000 ₽")
        check_layout(page)
        capture(page, "release")
        with page.expect_navigation():
            page.locator("#move-save").click()
        expect(page.locator("[data-allocation-warning]")).to_have_count(0)
    state = position(owner.budget)
    assert (state.cash, state.gap, state.free) == (30000, 0, 1000)


@pytest.mark.parametrize(("width", "theme"), [(390, "light")])
def test_empty_archive_requires_choice_for_each_bill(owner, open_overview):
    source = envelope(owner, "ЖКХ", "required")
    target = envelope(owner, "Дом", "required")
    budget = owner.budget
    budget.refresh_from_db()
    bill = create_payment(budget, source, "Квартплата", 9000, budget.local_date())
    with open_overview() as page:
        details(page, source).locator("[data-archive]").click()
        selection = page.locator(f'#reallocation select[data-schedule="{bill.schedule_id}"]')
        expect(selection).to_be_visible()
        expect(page.locator("#move-main")).to_be_hidden()
        save = page.locator("#move-save")
        expect(save).to_be_disabled()
        selection.select_option(str(target))
        expect(save).to_be_enabled()
        expect(page.locator("#move-ack")).to_be_hidden()
        check_layout(page)
        with page.expect_navigation():
            save.click()
    assert Envelope.objects.get(pk=source).archived_at
    assert PaymentSchedule.objects.get(pk=bill.schedule_id).envelope_id == target
    assert not FundingEvent.objects.exists()
