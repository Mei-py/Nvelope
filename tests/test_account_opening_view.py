from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from accounts.models import Account, AccountMovement, MovementType
from accounts.services import create_account, edit_account, new_creation_key

pytestmark = pytest.mark.django_db(transaction=True)

ORIGINAL_DATE = date(2020, 4, 10)
NEW_DATE = date(2020, 4, 8)


def add_account(user, name, amount, **options):
    user.budget.refresh_from_db()
    return create_account(
        user,
        name=name,
        account_type=options.pop("account_type", "debit"),
        icon_id="finance-card",
        color_id="18",
        opening_amount=amount,
        opening_date=ORIGINAL_DATE,
        creation_key=new_creation_key(),
        revision=user.budget.revision,
        **options,
    )


@pytest.fixture
def cards(client):
    owner = create_user("owner_example")
    client.force_login(owner)
    primary = add_account(owner, "Основная", "45000")
    reserve = add_account(owner, "Резерв", "40000", account_type="savings")
    return primary, reserve


def opening_url(account):
    return reverse("account_opening", args=[account.pk])


def draft(client, account, **changes):
    response = client.get(opening_url(account))
    assert response.status_code == 200
    data = response.json()
    return {
        "edit_token": data["edit_token"],
        "opening_amount": "50 000,01",
        "opening_date": NEW_DATE.isoformat(),
    } | changes


def snapshot(account):
    account.refresh_from_db()
    account.budget.refresh_from_db()
    return (
        Account.objects.filter(pk=account.pk).values().get(),
        list(account.movements.order_by("pk").values()),
        account.budget.revision,
    )


def test_opening_correction_requires_login_csrf_and_owned_active_account(client, cards):
    primary, reserve = cards
    owner = primary.budget.owner
    archived = add_account(owner, "Архив", 0)
    Account.objects.filter(pk=archived.pk).update(archived_at=timezone.now())
    foreign = add_account(create_user("other_example"), "Чужая", 100)
    url = opening_url(primary)
    data = draft(client, primary)
    strict = Client(enforce_csrf_checks=True)
    assert strict.get(url).url == f"{reverse('login')}?next={url}"
    assert Client().post(url, data).url == f"{reverse('login')}?next={url}"
    strict.force_login(owner)
    assert strict.post(url, data).status_code == 403
    assert client.post(opening_url(reserve), data).status_code == 409
    for account in (foreign, archived):
        assert client.get(opening_url(account)).status_code == 404
        assert client.post(opening_url(account), data).status_code == 404


@pytest.mark.parametrize("target,expected_budget", [(0, "50 000,01 ₽"), (1, "45 000 ₽")])
def test_preview_is_read_only_and_confirmation_corrects_existing_opening(
    client, cards, target, expected_budget
):
    account, other = cards[target], cards[1 - target]
    original = account.movements.get()
    initial = client.get(opening_url(account))
    assert initial.status_code == 200
    assert "no-store" in initial["Cache-Control"]
    details = initial.json()
    assert details["opening_date"] == ORIGINAL_DATE.isoformat()
    assert Decimal(details["opening_amount"]) == original.amount
    assert details["today"] == account.budget.local_date().isoformat()
    before = snapshot(account)
    other_before = Account.objects.filter(pk=other.pk).values().get()
    # US-08: the user reviews the proposed amount, date and eligible funds.
    data = draft(client, account)
    url = opening_url(account)
    response = client.post(url, data)
    assert response.status_code == 200
    preview = response.json()
    assert "no-store" in response["Cache-Control"]
    assert preview["old_amount"].split() == details["balance"].split()
    assert preview["new_amount"].split() == "50 000,01 ₽".split()
    assert preview["old_date"] == ORIGINAL_DATE.isoformat()
    assert preview["new_date"] == NEW_DATE.isoformat()
    assert preview["before"]["total"].split() == "85 000 ₽".split()
    assert preview["before"]["budget"].split() == "45 000 ₽".split()
    expected_total = ("90 000,01 ₽", "95 000,01 ₽")[target]
    assert preview["after"]["total"].split() == expected_total.split()
    assert preview["after"]["budget"].split() == expected_budget.split()
    assert snapshot(account) == before

    confirmed = data | {"confirmation": preview["confirmation"]}
    assert client.post(url, confirmed).status_code == 200
    account.refresh_from_db()
    updated = account.movements.get()
    assert updated.pk == original.pk
    assert updated.created_at == original.created_at
    assert updated.movement_type == MovementType.OPENING
    assert updated.effective_date == NEW_DATE
    assert updated.amount == account.current_balance == Decimal("50000.01")
    assert AccountMovement.objects.count() == 2
    account.budget.refresh_from_db()
    assert account.budget.revision == before[2] + 1
    assert Account.objects.filter(pk=other.pk).values().get() == other_before
    saved = snapshot(account)
    assert client.post(url, confirmed).status_code == 409
    assert snapshot(account) == saved


def test_invalid_and_changed_proposals_leave_opening_untouched(client, cards):
    primary, _ = cards
    url = opening_url(primary)
    data = draft(client, primary)
    before = snapshot(primary)
    for field, value in (
        ("opening_amount", "-0,01"),
        ("opening_amount", "1,001"),
        ("opening_amount", "10000000000"),
        ("opening_amount", "NaN"),
        ("opening_date", ""),
        ("opening_date", (primary.budget.local_date() + timedelta(days=1)).isoformat()),
    ):
        response = client.post(url, data | {field: value})
        assert response.status_code == 422
        assert field in response.json()["errors"]
        assert snapshot(primary) == before

    preview = client.post(url, data).json()
    confirmed = data | {"confirmation": preview["confirmation"]}
    for changes in (
        {"opening_amount": "50000,02"},
        {"opening_date": ORIGINAL_DATE.isoformat()},
        {"confirmation": preview["confirmation"] + "x"},
    ):
        assert client.post(url, confirmed | changes).status_code == 409
        assert snapshot(primary) == before

    edit_account(primary.budget.owner, primary.pk, revision=before[2], name="Новое название")
    after_edit = snapshot(primary)
    assert client.post(url, confirmed).status_code == 409
    assert snapshot(primary) == after_edit


@pytest.mark.parametrize("damage", ["missing", "drift", "posted"])
def test_confirmation_rechecks_opening_eligibility(client, cards, damage):
    primary, _ = cards
    url = opening_url(primary)
    data = draft(client, primary)
    preview = client.post(url, data).json()
    if damage == "missing":
        primary.movements.all().delete()
    elif damage == "posted":
        primary.movements.create(
            movement_type=MovementType.INCOME,
            amount=1,
            effective_date=ORIGINAL_DATE,
            effective_time=time(10),
        )
        Account.objects.filter(pk=primary.pk).update(current_balance=primary.current_balance + 1)
    else:
        Account.objects.filter(pk=primary.pk).update(current_balance=1)
    before = snapshot(primary)
    assert client.get(url).status_code == 409
    blocked = client.post(url, data | {"confirmation": preview["confirmation"]})
    assert blocked.status_code == 422
    assert "opening_amount" in blocked.json()["errors"]
    assert snapshot(primary) == before


@pytest.mark.browser
def test_opening_dialog_previews_cancels_and_confirms(
    live_server, request, client, settings, cards
):
    primary, _ = cards
    original = primary.movements.get()
    primary.budget.refresh_from_db()
    revision = primary.budget.revision
    cookie = settings.SESSION_COOKIE_NAME
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            page.goto(live_server.url + reverse("accounts"))
            page.get_by_role("button", name="Редактировать счёт «Основная»").click()
            edit = page.locator("#create-account")
            correction = edit.locator("[data-correction]")
            name = edit.locator("[name=name]")
            expect(correction).to_be_enabled()

            def edit_while_loading(route):
                response = route.fetch()
                name.fill("Черновик")
                route.fulfill(response=response)

            page.route("**" + opening_url(primary), edit_while_loading, times=1)
            correction.click()
            expect(edit.locator("[role=alert]")).to_contain_text("Сначала сохрани")
            dialog = page.locator("#opening-correction")
            expect(dialog).to_be_hidden()
            name.fill("Основная")
            correction.click()
            expect(dialog).to_be_visible()
            dialog.locator("[name=opening_amount]").fill("-1")
            expect(dialog.locator("[name=opening_amount]")).to_have_attribute(
                "aria-invalid", "true"
            )
            expect(dialog.locator("[type=submit]")).to_be_disabled()
            dialog.locator("[name=opening_amount]").fill("50 000,01")
            dialog.locator("[name=opening_date]").fill(NEW_DATE.isoformat())
            page.set_viewport_size({"width": 390, "height": 844})
            expect(dialog.locator("[type=submit]")).to_be_enabled()
            table = dialog.locator(".opening-comparison").bounding_box()
            notice = dialog.locator(".opening-notice").bounding_box()
            assert table["y"] + table["height"] <= notice["y"] + 1
            confirm = page.locator("#confirm-opening")
            dialog.locator("[type=submit]").click()
            expect(confirm).to_be_visible()
            expect(confirm.locator("[data-after-total]")).to_have_text("90 000,01 ₽")
            expect(confirm.locator("[data-after-budget]")).to_have_text("50 000,01 ₽")
            confirm.locator("[value=cancel]").click()
            expect(dialog).to_be_visible()
            expect(dialog.locator("[name=opening_amount]")).to_have_value("50 000,01")
            dialog.locator("[type=submit]").click()
            confirm.locator("[value=confirm]").click()
            expect(page.locator(".metric b")).to_have_text(["90 000,01 ₽", "50 000,01 ₽"])
        finally:
            browser.close()
    primary.refresh_from_db()
    primary.budget.refresh_from_db()
    assert primary.current_balance == Decimal("50000.01")
    assert primary.movements.get().pk == original.pk
    assert primary.movements.get().effective_date == NEW_DATE
    assert primary.budget.revision == revision + 1
