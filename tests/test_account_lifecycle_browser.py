import re
from contextlib import contextmanager
from datetime import date, time
from uuid import uuid4

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright
from test_account_funding import setup_savings

from access.models import UserPreferences
from access.services import create_user
from accounts.lifecycle import archive_account, preview_account_archive
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from transactions.transfers import post_transfer

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.browser]


@pytest.fixture
def owner(client):
    user = create_user("archive_browser_example")
    client.force_login(user)
    return user


def add(owner, name="Для поездок", amount=0, *, used=False):
    row = create_account(
        owner,
        name=name,
        account_type="debit",
        bank_name="Банк Север",
        icon_id="finance-card",
        color_id="02",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=Budget.objects.get(owner=owner).revision,
    )
    if used:
        row.reconciliations.create(recorded_balance=amount, observed_balance=amount)
    return row


@pytest.fixture
def visit(live_server, request, settings, owner, client):
    @contextmanager
    def browser_page():
        cookie = settings.SESSION_COOKIE_NAME
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=request.config.getoption("--browser-channel")
            )
            try:
                page = browser.new_page(viewport={"width": 1366, "height": 768})
                page.set_default_timeout(8000)
                page.context.add_cookies(
                    [
                        {
                            "name": cookie,
                            "value": client.cookies[cookie].value,
                            "url": live_server.url,
                        }
                    ]
                )
                yield page
            finally:
                browser.close()

    return browser_page


def open_removal(page, live_server, row, action):
    page.goto(live_server.url + reverse("accounts"))
    page.locator(f".edit-account[data-account-id='{row.pk}']").click()
    page.locator("#create-account").get_by_role("button", name=action, exact=True).click()
    dialog = page.locator("#account-lifecycle")
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text(row.name)
    return dialog


def check_width(page, dialog):
    bounds = dialog.bounding_box()
    assert 0 <= bounds["x"] <= page.viewport_size["width"] - bounds["width"] + 1
    assert dialog.evaluate("node => node.scrollWidth <= node.clientWidth")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1366, 320])
@pytest.mark.parametrize("delete", [False, True])
def test_savings_gap_preview_cancel_and_confirm(owner, visit, live_server, theme, width, delete):
    UserPreferences.objects.update_or_create(user=owner, defaults={"theme": theme})
    _, deposit, _ = setup_savings(owner)
    cash, gap = ("10 000 ₽", "20 000 ₽") if delete else ("25 000 ₽", "5 000 ₽")
    with visit() as page:
        page.set_viewport_size({"width": width, "height": 620})
        if delete:
            dialog = open_removal(page, live_server, deposit, "Удалить счёт")
        else:
            page.goto(live_server.url + reverse("accounts"))
            page.locator(f".edit-account[data-account-id='{deposit.pk}']").click()
            page.locator("#create-account [data-correction]").click()
            opening = page.locator("#opening-correction")
            opening.locator("[name=opening_amount]").fill("15000")
            expect(opening.locator("[data-after-gap]")).to_have_text(gap)
            opening.locator("[type=submit]").click()
            dialog = page.locator("#confirm-opening")
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        expect(dialog.locator("[data-gap-warning]")).to_be_visible()
        for field, value in (
            ("cash", cash),
            ("assigned", "30 000 ₽"),
            ("free", "0 ₽"),
            ("gap", gap),
        ):
            expect(dialog.locator(f"[data-after-{field}]")).to_have_text(value)
        page.evaluate("document.fonts.ready")
        check_width(page, dialog)
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        cancel = (
            dialog.get_by_role("button", name="Отмена", exact=True)
            if delete
            else dialog.locator("[value=cancel]")
        )
        cancel.focus()
        expect(cancel).to_be_focused()
        cancel.press("Enter")
        expect(dialog).to_be_hidden()
        if delete:
            dialog = open_removal(page, live_server, deposit, "Удалить счёт")
            submit = dialog.locator("[type=submit]")
        else:
            expect(opening).to_be_visible()
            opening.locator("[type=submit]").click()
            submit = dialog.locator("[value=confirm]")
        expect(dialog.locator("[data-after-gap]")).to_have_text(gap)
        submit.click()
        expect(page.locator(".metric b")).to_have_text(["10 000 ₽", cash])
        page.goto(live_server.url + reverse("envelopes"))
        warning = page.locator(".summary-balance[data-allocation-warning]")
        expect(warning).to_contain_text(f"Не хватает {gap}")
        page.reload()
        expect(warning).to_contain_text(f"Не хватает {gap}")
        expect(warning.get_by_role("link")).to_have_attribute("href", reverse("accounts"))


@pytest.mark.parametrize(("width", "theme"), [(1366, "light"), (320, "dark")])
def test_archive_last_and_restore_after_cancel(owner, visit, live_server, width, theme):
    UserPreferences.objects.update_or_create(user=owner, defaults={"theme": theme})
    row = add(owner, used=True)
    with visit() as page:
        page.set_viewport_size({"width": width, "height": 768})
        dialog = open_removal(page, live_server, row, "В архив")
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        expect(dialog.locator("[data-after-free]")).to_have_text("0 ₽")
        expect(dialog.locator("[data-gap-warning]")).to_be_hidden()
        check_width(page, dialog)
        dialog.get_by_role("button", name="В архив", exact=True).click()
        page.get_by_role("link", name="Архив (1)").click()
        expect(page).to_have_url(live_server.url + reverse("account_archive"))
        page.wait_for_load_state("load")
        expect(page.locator(".archive-list tbody tr")).to_have_css(
            "display", "grid" if width <= 900 else "table-row"
        )
        page.evaluate("document.fonts.ready")
        expect(page.get_by_role("heading", name="Архив счетов")).to_be_visible()
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
        expect(page.locator("tbody")).to_contain_text(row.name)
        expect(page.locator("tbody")).to_contain_text("Банк Север")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.evaluate(
            """Array.from(document.querySelectorAll('body *'))
              .filter(el => el.getBoundingClientRect().right > innerWidth)
              .map(el => [el.tagName, el.className.toString(), el.getBoundingClientRect().right])"""
        )
        restore = page.locator("tbody").get_by_role("button", name="Восстановить")
        restore.click()
        expect(dialog).to_be_visible()
        check_width(page, dialog)
        expect(dialog.locator("#lifecycle-name")).to_be_hidden()
        dialog.get_by_role("button", name="Отмена", exact=True).click()
        expect(dialog).to_be_hidden()
    row.refresh_from_db()
    assert row.archived_at is not None
    archive_month = owner.budget.local_date(row.archived_at).strftime("%Y-%m")
    with visit() as page:
        page.goto(live_server.url + reverse("account_archive"))
        page.get_by_role("link", name=f"Операции по счёту «{row.name}»").click()
        expect(page.locator("[data-period-controls]")).to_have_attribute(
            "data-current-month", archive_month
        )
        expect(page.locator("#history-form [name=account]")).to_have_value(str(row.pk))
        expect(page.locator("[data-history-empty]")).to_be_visible()
        page.go_back()
        page.locator("tbody").get_by_role("button", name="Восстановить").click()
        dialog = page.locator("#account-lifecycle")
        dialog.get_by_role("button", name="Восстановить", exact=True).click()
        expect(page.get_by_text("Здесь будут храниться архивные счета")).to_be_visible()
        page.get_by_role("link", name="Все счета").click()
        expect(page.locator("article.tile")).to_contain_text(row.name)
    row.refresh_from_db()
    assert row.is_default and row.archived_at is None and row.reconciliations.count() == 1


def test_archive_history_opens_last_transfer_month(owner, visit, live_server):
    main = add(owner, "Основной")
    old = add(owner, "Для поездок", amount=500)
    for revision, day in enumerate((date(2023, 12, 30), date(2024, 1, 2)), start=2):
        post_transfer(
            owner,
            source_id=old.pk,
            destination_id=main.pk,
            amount=250,
            effective_date=day,
            effective_time=time(10),
            submission_key=uuid4(),
            revision=revision,
        )
    token = preview_account_archive(owner, old.pk, revision=4).token
    archive_account(owner, old.pk, revision=4, confirmation=token)
    with visit() as page:
        page.goto(live_server.url + reverse("account_archive"))
        page.get_by_role("link", name=f"Операции по счёту «{old.name}»").press("Enter")
        expect(page.locator("[data-period-controls]")).to_have_attribute(
            "data-current-month", "2024-01"
        )
        expect(page.locator("#history-form [name=account]")).to_have_value(str(old.pk))
        expect(page.locator("[data-clear-account]")).to_be_visible()
        expect(page.locator("[data-clear-account]")).to_have_text(f"{old.name} (архив)")
        expect(page.locator("[data-row]")).to_have_count(1)
        expect(page.locator("[data-day-net]")).to_have_text("-250 ₽")
        page.locator('[data-period-controls] [data-month="2023-12"]').click()
        expect(page.locator('[data-day="2023-12-30"]')).to_be_visible()
        expect(page.locator("#history-form [name=account]")).to_have_value(str(old.pk))
    old.refresh_from_db()
    assert old.archived_at is not None


def test_delete_opening_warning_and_cancel(owner, visit, live_server):
    row = add(owner, amount=5000)
    with visit() as page:
        page.set_viewport_size({"width": 390, "height": 844})
        dialog = open_removal(page, live_server, row, "Удалить счёт")
        expect(dialog).to_contain_text(re.compile(r"5\s*000\s*₽"))
        check_width(page, dialog)
        dialog.get_by_role("button", name="Отмена", exact=True).click()
        expect(dialog).to_be_hidden()
    assert AccountMovement.objects.get(account=row).amount == 5000
    with visit() as page:
        dialog = open_removal(page, live_server, row, "Удалить счёт")
        dialog.get_by_role("button", name="Удалить", exact=True).click()
        expect(page.get_by_text("Счетов пока нет")).to_be_visible()
    assert not Account.objects.exists() and not AccountMovement.objects.exists()


def test_replacement_and_conflicting_restore_name(owner, visit, live_server):
    row = add(owner, used=True)
    replacement = add(owner, "Основная")
    with visit() as page:
        dialog = open_removal(page, live_server, row, "В архив")
        dialog.locator("#lifecycle-replacement").select_option(str(replacement.pk))
        dialog.get_by_role("button", name="В архив", exact=True).click()
        expect(page.get_by_role("link", name="Архив (1)")).to_be_visible()
    assert Account.objects.get(is_default=True) == replacement
    add(owner, row.name)
    with visit() as page:
        page.goto(live_server.url + reverse("accounts"))
        dialog = page.locator("#account-lifecycle")
        page.get_by_role("link", name="Архив (1)").click()
        page.locator("tbody").get_by_role("button", name="Восстановить").click()
        dialog.locator("#lifecycle-name").fill("Старая карта")
        dialog.get_by_role("button", name="Восстановить", exact=True).click()
        expect(page.get_by_text("Здесь будут храниться архивные счета")).to_be_visible()
    row.refresh_from_db()
    assert row.name == "Старая карта" and row.archived_at is None and not row.is_default


def test_unsettled_account_explains_block_without_submit(owner, visit, live_server):
    row = add(owner, amount=500, used=True)
    with visit() as page:
        dialog = open_removal(page, live_server, row, "В архив")
        expect(dialog).to_contain_text("переведи остаток")
        expect(dialog.locator("[type=submit]")).to_be_hidden()
        page.keyboard.press("Escape")
        expect(page.locator("#create-account")).to_be_visible()
    row.refresh_from_db()
    assert row.archived_at is None and row.current_balance == 500


@pytest.mark.parametrize("kind", ["income", "expense"])
@pytest.mark.parametrize("origin", ["transactions", "index"])
def test_restore_in_another_tab_preserves_transaction_draft(
    owner, visit, live_server, kind, origin
):
    row = add(owner, used=True)
    token = preview_account_archive(owner, row.pk, revision=1).token
    archive_account(owner, row.pk, revision=1, confirmation=token)
    with visit() as page:
        page.goto(live_server.url + reverse(origin))
        page.locator(f"[data-open-{kind}]").first.click()
        form = page.locator(f"#{kind}-form")
        expect(form.locator("[data-create=account]")).to_have_text("Создать счёт")
        form.locator("[name=amount]").fill("450")
        with page.context.expect_page() as opened:
            form.locator("[data-restore-account]").click()
        archive = opened.value
        archive.locator(".archive-restore").click()
        archive.locator("#account-lifecycle [type=submit]").click()
        expect(archive.get_by_text("Здесь будут храниться архивные счета")).to_be_visible()
        archive.close()
        page.bring_to_front()
        expect(form.locator("[name=account_id]")).to_have_value(str(row.pk))
        expect(form.locator("[name=amount]")).to_have_value("450")
        expect(form.locator("[data-restore-account]")).to_be_hidden()
        form.get_by_role("button", name="Отмена", exact=True).click()
        page.locator("#discard-dialog [value=confirm]").click()
        expect(form).to_be_hidden()
        if origin == "index":
            expect(page.locator("[data-home-total]")).to_be_visible()
            expect(page.locator("[data-home-account]")).to_be_hidden()
    row.refresh_from_db()
    assert row.archived_at is None and row.movements.count() == 1


def test_dirty_editor_keeps_changes_instead_of_opening_delete(owner, visit, live_server):
    row = add(owner)
    with visit() as page:
        page.goto(live_server.url + reverse("accounts"))
        page.locator("article.tile .edit-account").click()
        editor = page.locator("#create-account")
        editor.locator("[name=name]").fill("Черновик")
        editor.locator("[data-remove-account]").click()
        expect(editor.get_by_role("alert")).to_contain_text("Сначала сохрани")
        expect(editor.locator("[name=name]")).to_have_value("Черновик")
        expect(page.locator("#account-lifecycle")).to_be_hidden()
    assert Account.objects.get().name == row.name


def test_narrow_archive_with_long_name_and_fallback_font(owner, visit, live_server):
    row = add(owner, name="К" * 100, used=True)
    token = preview_account_archive(owner, row.pk, revision=1).token
    archive_account(owner, row.pk, revision=1, confirmation=token)
    with visit() as page:
        page.route("**/*.ttf", lambda route: route.abort())
        page.goto(live_server.url + reverse("account_archive"))
        for width in (320, 360, 361, 390):
            page.set_viewport_size({"width": width, "height": 700})
            expect(page.locator(".archive-restore")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator("tbody tr").evaluate("row => row.scrollWidth <= row.clientWidth")
