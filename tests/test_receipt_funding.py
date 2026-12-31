"""US-18. Receipt reductions and optional restoration from the same receipt (D405)."""

import json
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from test_standalone_funding import envelope
from test_transaction_corrections import (
    DAY,
    account,
    apply_change,
    delete,
    edit,
    entry,
    preview,
    revision,
    url,
)

from access.services import create_user
from envelopes.funding import balances, position
from envelopes.lifecycle import confirm_lifecycle, preview_lifecycle
from envelopes.models import FundingEvent
from transactions.history import transaction_history
from transactions.models import TransactionRevision
from transactions.revisions import purge_expired
from transactions.services import post_income

pytestmark = pytest.mark.django_db


@pytest.fixture
def salary(client, allocate):
    user = create_user("receipt_correction_example")
    client.force_login(user)
    card = account(user, opening=0)
    income = post_income(user, account_id=card.pk, **entry(user, 50000))
    rent = envelope(user, "Аренда", "required")
    vacation = envelope(user, "Отпуск", "savings")
    for pk, amount in [(rent, 30000), (vacation, 14000)]:
        allocate(user.budget.envelopes.get(pk=pk), amount, day=DAY)
    return user, card, income, rent, vacation


def choices(amounts):
    return {"receipt_amounts": json.dumps({str(key): str(value) for key, value in amounts.items()})}


def check_amounts(salary, cash, free, holiday, rent_amount=30000):
    user, card, _, rent, vacation = salary
    card.refresh_from_db()
    assert card.current_balance == cash
    assert balances(user.budget) == {rent: rent_amount, vacation: holiday}
    assert position(user.budget).free == free
    assert card.movements.filter(movement_type="income").count() == 1
    assert transaction_history(user, DAY, DAY).totals.spending == 0
    assert call_command("verify_balances", stdout=StringIO()) == "checked=1 mismatches=0"


@pytest.mark.parametrize("restore", [0, 4000, 2000])
def test_one_receipt_with_partial_full_or_declined_restoration(client, salary, restore):
    user, card, row, _, vacation = salary
    reduction = edit(user, card, 40000, **choices({vacation: 4000}))
    proposed = preview(client, row, reduction)
    assert proposed["receipt_funding"]["mode"] == "release"
    check_amounts(salary, 50000, 6000, 14000)
    saved = apply_change(client, row, reduction)
    assert client.post(url(row), saved).status_code == 400
    check_amounts(salary, 40000, 0, 10000)
    release = FundingEvent.objects.get(kind="receipt_release")
    assert release.receipt_uuid == row.transaction_uuid
    assert release.entries.get().amount == -4000
    change = TransactionRevision.objects.get(transaction_uuid=row.transaction_uuid, action="edit")
    assert change.after["funding"][0]["id"] == release.pk
    amount = 42000 if restore == 2000 else 50000
    data = edit(user, card, amount)
    offer = preview(client, row, data)["receipt_funding"]
    assert offer["mode"] == "refill" and offer["limit"] == (
        "2000.00" if restore == 2000 else "4000.00"
    )
    assert [str(i["id"]) for i in offer["items"]] == [str(vacation)]
    if restore:
        data.update(choices({vacation: restore}))
    apply_change(client, row, data)
    check_amounts(salary, amount, amount - 40000 - restore, 10000 + restore)
    assert release.refills.count() == int(bool(restore))
    if restore == 2000:
        final = edit(user, card, 50000)
        assert preview(client, row, final)["receipt_funding"]["limit"] == "2000.00"
        assert client.post(url(row), final | choices({vacation: 2001})).status_code == 400
        apply_change(client, row, final | choices({vacation: 2000}))
        check_amounts(salary, 50000, 6000, 14000)
        assert release.refills.count() == 2
        assert preview(client, row, edit(user, card, 51000))["receipt_funding"] is None


def test_several_releases_preserve_source_links_through_expiry(client, salary):
    user, card, row, rent, vacation = salary
    apply_change(client, row, edit(user, card, 40000, **choices({rent: 1000, vacation: 3000})))
    apply_change(client, row, edit(user, card, 38000, **choices({vacation: 2000})))
    check_amounts(salary, 38000, 0, 9000, 29000)
    apply_change(client, row, edit(user, card, 44000, **choices({rent: 1000, vacation: 5000})))
    check_amounts(salary, 44000, 0, 14000)
    for release in FundingEvent.objects.filter(kind="receipt_release"):
        refill = release.refills.get()
        assert refill.budget_revision == revision(user)
        assert dict(refill.entries.values_list("envelope_id", "amount")) == {
            e.envelope_id: -e.amount for e in release.entries.all()
        }
    assert client.post(url(row), delete(user)).status_code == 400
    other = post_income(user, account_id=card.pk, **entry(user, 44000))
    assert preview(client, other, edit(user, card, 45000))["receipt_funding"] is None
    apply_change(client, row, delete(user))
    assert purge_expired(now=timezone.now() + timedelta(days=31)) == 5
    assert FundingEvent.objects.filter(kind="receipt_refill").count() == 2
    assert FundingEvent.objects.filter(kind="receipt_release").count() == 2
    check_amounts(salary, 44000, 0, 14000)


def test_no_automatic_release_on_account_move_or_comment(client, salary):
    user, card, row, rent, vacation = salary
    apply_change(client, row, edit(user, card, 40000, **choices({vacation: 4000})))
    other = account(user, "Вклад", opening=0)
    for target, comment in [(card, "Пояснение"), (other, "Новый счёт")]:
        data = edit(user, target, 40000, comment=comment)
        assert preview(client, row, data)["receipt_funding"] is None
        apply_change(client, row, data)
    card.refresh_from_db()
    other.refresh_from_db()
    assert (card.current_balance, other.current_balance) == (0, 40000)
    assert balances(user.budget) == {rent: 30000, vacation: 10000}
    assert position(user.budget).free == 0
    assert not FundingEvent.objects.filter(kind="receipt_refill").exists()


def test_selection_is_signed_and_budget_scoped(client, salary):
    user, card, row, rent, vacation = salary
    foreign = envelope(create_user("other_receipt_example"), "Чужой")
    data = edit(user, card, 40000)
    for bad in [
        choices({foreign: 4000}),
        choices({vacation: 4001}),
        choices({vacation: -4000}),
        {"receipt_amounts": "[]"},
        {"receipt_amounts": "{"},
    ]:
        assert client.post(url(row), data | bad).status_code in (400, 404)
    draft = data | choices({vacation: 4000})
    token = preview(client, row, draft)["confirmation"]
    assert (
        client.post(url(row), data | choices({rent: 4000}) | {"confirmation": token}).status_code
        == 400
    )
    account(user, "Новый", opening=0)
    assert client.post(url(row), draft | {"confirmation": token}).status_code == 400
    assert balances(user.budget) == {rent: 30000, vacation: 14000}
    assert not FundingEvent.objects.filter(kind="receipt_release").exists()


def test_failed_revision_insert_rolls_back_release(client, salary, monkeypatch):
    user, card, row, _, vacation = salary
    data = edit(user, card, 40000, **choices({vacation: 4000}))
    token = preview(client, row, data)["confirmation"]

    def failure(*args, **kwargs):
        raise RuntimeError("revision unavailable")

    monkeypatch.setattr(TransactionRevision, "save", failure)
    with pytest.raises(RuntimeError, match="revision unavailable"):
        client.post(url(row), data | {"confirmation": token})
    assert revision(user) == data["revision"]
    assert not FundingEvent.objects.filter(kind="receipt_release").exists()
    check_amounts(salary, 50000, 6000, 14000)


def test_archived_target_cannot_receive_refill(client, salary):
    user, card, row, _, vacation = salary
    apply_change(client, row, edit(user, card, 30000, **choices({vacation: 14000})))
    params = dict(action="archive", revision=revision(user))
    token = preview_lifecycle(user, vacation, **params).confirmation
    confirm_lifecycle(user, vacation, confirmation=token, **params)
    data = edit(user, card, 50000)
    assert preview(client, row, data)["receipt_funding"] is None
    assert client.post(url(row), data | choices({vacation: 14000})).status_code == 400
    apply_change(client, row, data)
    check_amounts(salary, 50000, 20000, 0)


def test_new_income_preview_reduces_gap_before_exposing_free_cash(client, salary, allocate):
    user, card, _, _, vacation = salary
    allocate(user.budget.envelopes.get(pk=vacation), 11000)
    data = entry(user, 7000) | {"account_id": card.pk, "effective_time": "10:00"}
    result = client.post(reverse("income_preview"), data).json()
    assert (result["gap_before"], result["gap_after"]) == ("5000.00", "0.00")
    assert (result["free_before"], result["free_after"]) == ("0.00", "2000.00")
    assert position(user.budget).gap == 5000


def test_refill_cannot_use_the_part_of_the_increase_that_closes_a_gap(client, salary, allocate):
    user, card, row, rent, vacation = salary
    apply_change(client, row, edit(user, card, 40000, **choices({vacation: 4000})))
    allocate(user.budget.envelopes.get(pk=rent), 8500)
    data = edit(user, card, 50000)
    offer = preview(client, row, data)["receipt_funding"]
    assert offer["limit"] == "1500.00"
    assert client.post(url(row), data | choices({vacation: 1501})).status_code == 400
    apply_change(client, row, data | choices({vacation: 1500}))
    check_amounts(salary, 50000, 0, 11500, 38500)


def test_another_accounts_overdraft_blocks_refill_but_not_income(client, salary):
    from transactions.services import post_expense, preview_expense

    user, card, row, rent, vacation = salary
    apply_change(client, row, edit(user, card, 40000, **choices({vacation: 4000})))
    other = account(user, "Вторая карта", opening=0)
    purchase = dict(account_id=other.pk, envelope_id=rent, **entry(user, 100))
    confirmation = preview_expense(user, **purchase).confirmation
    post_expense(user, **purchase, confirmation=confirmation)
    data = edit(user, card, 50000)
    assert preview(client, row, data)["receipt_funding"] is None
    assert client.post(url(row), data | choices({vacation: 4000})).status_code == 400
    apply_change(client, row, data)
    assert position(user.budget).free == 10000
    assert balances(user.budget)[vacation] == 10000


@pytest.mark.browser
@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(
    "theme,width,restore",
    [("light", 1366, True), ("dark", 320, False), ("light", 390, True), ("dark", 1366, False)],
)
def test_review_income_release_then_restore_or_decline(
    salary, live_server, settings, request, client, theme, width, restore
):
    from playwright.sync_api import expect, sync_playwright

    from access.models import UserPreferences

    user, _, _, rent, vacation = salary
    UserPreferences.objects.update_or_create(user=user, defaults={"theme": theme})
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(
                viewport={"width": width, "height": 620}, reduced_motion="reduce"
            )
            cookie = settings.SESSION_COOKIE_NAME
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            page.goto(live_server.url + reverse("transactions") + "?month=2024-04")
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            row = page.locator("[data-row][data-kind=income]")
            dialog = page.locator("#operation-detail")
            confirm = dialog.get_by_role("button", name="Подтвердить", exact=True)
            section = dialog.locator("[data-receipt-funding]")
            field = section.locator(f"[data-receipt-id='{vacation}']")
            free = dialog.locator("tbody tr").filter(has_text="Не распределено").locator("td").last

            def open_review(amount):
                row.click()
                dialog.locator("[name=amount]").fill(amount)
                dialog.get_by_role("button", name="Сохранить", exact=True).click()
                expect(section.locator("[data-receipt-limit]")).to_have_text("4 000 ₽")
                page.evaluate("document.fonts.ready")
                assert dialog.locator(".modal-body").evaluate(
                    "el => el.scrollWidth <= el.clientWidth + 1"
                )

            open_review("40000")
            expect(confirm).to_be_disabled()
            protected = section.locator("details[data-receipt-protected]")
            required = protected.locator(f"[data-receipt-id='{rent}']")
            expect(field).to_be_visible()
            expect(required).to_be_hidden()
            expect(section.locator("[data-receipt-id]").last).to_have_attribute(
                "data-receipt-id", str(rent)
            )
            summary = protected.locator("summary")
            summary.focus()
            summary.press("Enter")
            required.fill("4000")
            section.locator("[data-receipt-apply]").click()
            expect(confirm).to_be_enabled()
            warning = section.locator("[data-receipt-warning]")
            expect(warning).to_be_visible()
            expect(warning).to_contain_text("Аренда")
            expect(warning).to_contain_text("26 000 ₽")
            expect(free).to_have_text("0 ₽")
            page.keyboard.press("Escape")
            expect(dialog.locator("[name=amount]")).to_have_value("40000")
            dialog.get_by_role("button", name="Сохранить", exact=True).click()
            expect(field).to_have_value("")
            expect(warning).to_be_hidden()
            field.fill("4000")
            field.press("Enter")
            expect(confirm).to_be_enabled()
            confirm.click()
            expect(dialog).to_be_hidden()
            expect(row).to_contain_text("40 000")
            open_review("50000")
            expect(free).to_have_text("10 000 ₽")
            section.locator("[data-receipt-restore]").click()
            expect(free).to_have_text("6 000 ₽")
            if not restore:
                section.locator("[data-receipt-keep]").click()
                expect(free).to_have_text("10 000 ₽")
            confirm.focus()
            expect(confirm).to_be_focused()
            confirm.press("Enter")
            expect(dialog).to_be_hidden()
            expect(row).to_contain_text("50 000")
        finally:
            browser.close()
    check_amounts(salary, 50000, 6000 if restore else 10000, 14000 if restore else 10000)
