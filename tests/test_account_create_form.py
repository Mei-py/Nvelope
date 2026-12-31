from datetime import timedelta

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key


@pytest.mark.django_db
def test_validation_requires_login_post_and_csrf(client):
    url = reverse("validate_account_create")
    assert client.post(url).url == f"{reverse('login')}?next={url}"
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(create_user("reader_example"))
    assert strict.get(url).status_code == 405
    assert strict.post(url).status_code == 403


@pytest.mark.django_db
def test_validation_uses_only_current_budget_and_never_saves(client):
    owner = create_user("owner_example")
    other = create_user("other_example")
    today = owner.budget.local_date()
    create_account(
        other,
        name="Моя карта",
        account_type="debit",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount=0,
        opening_date=today - timedelta(days=1),
        creation_key=new_creation_key(),
        revision=0,
    )
    url = reverse("validate_account_create")
    draft = {
        "name": "  МОЯ   карта  ",
        "account_type": "debit",
        "icon_id": "finance-card",
        "color_id": "18",
        "opening_amount": "1 234,50",
        "opening_date": today.isoformat(),
        "budget_id": other.budget.pk,
    }
    client.force_login(owner)
    for _ in range(2):
        response = client.post(url, draft)
        assert response.status_code == 200
        assert response.json()["errors"] == {}
    invalid = draft | {
        "name": "   ",
        "opening_amount": "-0,01",
        "opening_date": (today + timedelta(days=1)).isoformat(),
    }
    response = client.post(url, invalid)
    assert response.status_code == 200
    assert {"name", "opening_amount", "opening_date"} <= response.json()["errors"].keys()
    for icon, color in [("", ""), ("unknown", "99")]:
        invalid_style = draft | {"icon_id": icon, "color_id": color}
        assert {"icon_id", "color_id"} <= client.post(url, invalid_style).json()["errors"].keys()
    missing_type = {key: value for key, value in draft.items() if key != "account_type"}
    token = client.get(reverse("accounts")).context["creation_token"]
    for incomplete in (missing_type, draft | {"account_type": ""}):
        assert "account_type" in client.post(url, incomplete).json()["errors"]
        response = client.post(reverse("account_create"), incomplete | {"creation_token": token})
        assert response.status_code == 422
        assert "account_type" in response.json()["errors"]

    client.force_login(other)
    duplicate = client.post(url, draft | {"budget_id": owner.budget.pk})
    assert "name" in duplicate.json()["errors"]
    owner.budget.refresh_from_db()
    assert owner.budget.revision == 0
    assert Account.objects.count() == AccountMovement.objects.count() == 1


@pytest.mark.django_db
def test_bank_suggestions_include_only_own_active_and_archived_banks(client):
    owner = create_user("owner_example")
    other = create_user("other_example")
    for user, bank, revision in [
        (owner, "Банк Север", 0),
        (owner, "Банк Волна", 1),
        (other, "Чужой банк", 0),
    ]:
        account = create_account(
            user,
            name=bank,
            bank_name=bank,
            account_type="debit",
            icon_id="finance-card",
            color_id="18",
            opening_amount=0,
            opening_date=user.budget.local_date(),
            creation_key=new_creation_key(),
            revision=revision,
        )
        if revision:
            Account.objects.filter(pk=account.pk).update(archived_at=timezone.now())

    client.force_login(owner)
    html = client.get(reverse("accounts"), {"budget_id": other.budget.pk}).content.decode()
    suggestions = html.split('<datalist id="account-banks"', 1)[1].split("</datalist>", 1)[0]
    assert "Банк Север" in suggestions
    assert "Банк Волна" in suggestions
    assert "Чужой банк" not in html


@pytest.fixture
def creation_page(live_server, request, client, settings):
    owner = create_user("first_account_example")
    today = owner.budget.local_date()
    if hasattr(request, "param"):
        create_account(
            owner,
            name=request.param,
            account_type="debit",
            icon_id="finance-card",
            color_id="18",
            opening_amount=0,
            opening_date=today,
            creation_key=new_creation_key(),
            revision=0,
        )
    client.force_login(owner)
    key = settings.SESSION_COOKIE_NAME
    cookie = {"name": key, "value": client.cookies[key].value, "url": live_server.url + "/"}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page()
            page.context.add_cookies([cookie])
            page.goto(live_server.url + reverse("accounts"))
            yield page, today.isoformat()
        finally:
            browser.close()


@pytest.mark.browser
def test_first_account_dialog_defaults_and_validation(creation_page):
    page, today = creation_page
    dialog = page.locator("#create-account")
    page.get_by_role("button", name="Создать счёт", exact=True).click()
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    page.get_by_role("button", name="Создать первый счёт").click()
    expect(dialog).to_be_visible()
    settings = dialog.locator(".account-settings-toggle")
    expect(settings).to_have_attribute("aria-expanded", "false")
    expect(dialog.locator("[name=comment]")).to_be_hidden()
    expect(dialog.locator(".account-settings")).to_be_hidden()
    bank = dialog.locator('[name="bank_name"]')
    expect(bank).to_be_hidden()
    name = dialog.locator('[name="name"]')
    expect(name).to_be_focused()
    expect(name).to_have_attribute("autocomplete", "off")
    expect(settings).to_have_accessible_name("Доп. настройки")
    settings.click(delay=250)
    expect(settings).to_have_accessible_name("К цветам и иконке")
    expect(name).not_to_have_attribute("aria-invalid", "true")
    expect(settings).to_have_attribute("aria-expanded", "true")
    expect(dialog.locator("[name=comment]")).to_be_visible()
    default = dialog.locator('[name="is_default"]')
    expect(default).to_be_checked()
    expect(default).to_be_disabled()
    expect(dialog.locator('[name="opening_date"]')).to_have_value(today)
    kind = dialog.locator('[name="account_type"]')
    expect(dialog.locator('[name="include_in_budget"]')).to_have_count(0)
    headline = dialog.locator('[name="include_in_total"]')
    expect(kind).to_have_value("")
    expect(kind).to_have_attribute("required", "")
    expect(kind.locator('option[value=""]')).to_have_attribute("hidden", "")
    if kind.evaluate("el => getComputedStyle(el).appearance === 'base-select'"):
        kind.click()
        expect(kind.locator("option:visible")).to_have_count(4)
        expect(kind.locator('option[value=""]')).to_be_hidden()
        kind.press("Escape")
    expect(headline).to_be_checked()
    kind.select_option("savings")
    expect(headline).to_be_checked()
    headline.uncheck()
    expect(bank).to_be_visible()
    kind.select_option("cash")
    expect(bank).to_be_hidden()
    expect(headline).not_to_be_checked()
    amount = dialog.locator('[name="opening_amount"]')
    amount.fill("-1")
    amount.press("Tab")
    expect(amount).to_have_attribute("aria-invalid", "true")
    expect(dialog.locator('button[type="submit"]')).to_be_disabled()
    amount.fill("0")
    amount.press("Tab")
    expect(amount).not_to_have_attribute("aria-invalid", "true")
    page.keyboard.press("Escape")
    page.locator("#discard-dialog [value=confirm]").click()
    expect(dialog).to_be_hidden()
    page.get_by_role("button", name="Создать первый счёт").click()
    expect(kind).to_have_value("")
    expect(settings).to_have_attribute("aria-expanded", "false")
    expect(headline).to_be_checked()


@pytest.mark.browser
def test_account_preview_updates_and_resets(creation_page):
    page, _ = creation_page
    create = page.get_by_role("button", name="Создать первый счёт")
    create.click()
    dialog = page.locator("#create-account")
    preview = dialog.locator(".account-preview")
    initial = preview.inner_text()
    expect(preview.locator("[data-default]")).to_be_visible()
    dialog.locator('[name="name"]').fill("Резерв <b>тест</b>")
    dialog.locator('[name="account_type"]').select_option("savings")
    settings = dialog.locator(".account-settings-toggle")
    palette = dialog.locator("#account-appearance")
    settings_panel = dialog.locator("#account-settings")
    expect(palette).to_be_visible()
    modal = dialog.bounding_box()
    tile = preview.locator(".tile").bounding_box()
    button_box = settings.bounding_box()
    assert tile["x"] + tile["width"] < palette.bounding_box()["x"]
    assert tile["y"] >= button_box["y"] + button_box["height"]
    settings.click()
    expect(palette).to_be_hidden()
    expect(settings_panel).to_be_visible()
    assert dialog.bounding_box() == pytest.approx(modal, abs=1)
    assert preview.locator(".tile").bounding_box() == pytest.approx(tile, abs=1)
    assert settings.bounding_box() == pytest.approx(button_box, abs=1)
    assert settings_panel.evaluate("el => el.scrollWidth <= el.clientWidth")
    switches = settings_panel.locator(".choice")
    expect(switches).to_have_count(2)
    assert switches.nth(1).bounding_box()["y"] - switches.first.bounding_box()["y"] <= 46
    dialog.locator('[name="bank_name"]').fill("Банк Север")
    dialog.locator('[name="opening_amount"]').fill("40 000,50")
    expect(preview.locator("[data-name]")).to_have_text("Резерв <b>тест</b>")
    expect(preview.locator("[data-description]")).to_contain_text("Банк Север")
    expect(preview.locator("[data-amount]")).to_have_text("40 000,50 ₽")
    expect(dialog.locator("[data-after-cash]")).to_have_text("40 000,50 ₽")
    expect(dialog.locator("[data-after-free]")).to_have_text("40 000,50 ₽")
    expect(preview.locator("[data-excluded]")).to_have_count(0)
    dialog.locator('[name="include_in_total"]').uncheck()
    expect(dialog.locator("[data-after-cash]")).to_have_text("40 000,50 ₽")
    expect(dialog.locator("[data-after-free]")).to_have_text("40 000,50 ₽")
    settings.click()
    expect(dialog.locator('[name="bank_name"]')).to_be_hidden()
    expect(palette).to_be_visible()
    expect(preview.locator("[data-description]")).to_contain_text("Банк Север")
    expect(preview).not_to_contain_text("Вне бюджета")

    dialog.locator(".icon-trigger").click()
    icon = dialog.locator('[data-icon="finance-coins"]')
    icon.click()
    path = icon.locator("path").get_attribute("d")
    dialog.locator(".icon-apply").click()
    expect(preview.locator(".pic path")).to_have_attribute("d", path)
    pic = preview.locator(".pic")
    before = pic.evaluate("el => getComputedStyle(el).background")
    dialog.locator('[name="color_id"][value="18"]').check()
    assert pic.evaluate("el => getComputedStyle(el).background") != before
    expect(dialog.locator('button[type="submit"]')).to_be_enabled()
    token = dialog.locator('[name="creation_token"]')
    original = token.input_value()
    assert original

    page.keyboard.press("Escape")
    page.locator("#discard-dialog [value=confirm]").click()
    create.click()
    expect(preview).to_have_text(initial, use_inner_text=True)
    expect(dialog.locator('[name="icon_id"]')).to_have_value("")
    expect(dialog.locator('[name="color_id"]:checked')).to_have_count(0)
    expect(token).not_to_have_value(original)
    expect(token).not_to_have_value("")


@pytest.mark.browser
def test_icon_picker_close_does_not_take_focus_back_from_palette(creation_page):
    page, _ = creation_page
    page.set_viewport_size({"width": 390, "height": 568})
    page.get_by_role("button", name="Создать первый счёт").click()
    form = page.locator("#create-account")
    form.locator(".icon-trigger").click()
    form.locator('[data-icon="finance-coins"]').click()
    # Move to the swatch after applying the icon but before the queued close event.
    form.evaluate(
        """form => new Promise(resolve => {
            form.querySelector(".icon-picker dialog").addEventListener("close", () => resolve(), {once: true});
            form.querySelector(".icon-apply").click();
            form.querySelector("[name=color_id]").focus();
        })"""
    )
    color = form.locator("[name=color_id]").first
    expect(color).to_be_focused()
    page.keyboard.press("Space")
    expect(color).to_be_checked()


@pytest.mark.browser
@pytest.mark.parametrize("creation_page", ["Карта"], indirect=True)
def test_mobile_account_settings_fit_and_stay_accessible(creation_page):
    page, _ = creation_page
    dialog = page.locator("#create-account")
    toggle = dialog.locator(".account-settings-toggle")
    last_switch = dialog.locator("[name=is_default]")
    for width, height in ((390, 912), (390, 844), (320, 568)):
        page.set_viewport_size({"width": width, "height": height})
        page.get_by_role("button", name="Создать счёт", exact=True).click()
        expect(dialog.locator("[name=name]")).to_have_value("")
        toggle.click()
        expect(dialog.locator("#account-appearance")).to_be_hidden()
        expect(last_switch).to_be_enabled()
        if width == 390:
            for panel in (dialog.locator("form"), dialog.locator(".modal-body")):
                assert panel.evaluate("el => el.scrollHeight - el.clientHeight") == 0, height
        else:
            last_switch.scroll_into_view_if_needed()
        expect(last_switch).to_be_in_viewport(ratio=0.99)
        box = last_switch.bounding_box()
        assert box["y"] + box["height"] <= dialog.locator(".modal-footer").bounding_box()["y"]
        last_switch.click(trial=True)
        toggle.click()
        expect(dialog.locator(".palette")).to_be_visible()
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()


@pytest.mark.browser
def test_mobile_account_preview_stays_visible(creation_page):
    page, _ = creation_page
    page.set_viewport_size({"width": 390, "height": 568})
    page.get_by_role("button", name="Создать первый счёт").click()
    dialog = page.locator("#create-account")
    name = dialog.locator("[name=name]")
    name.fill("Резерв")
    name_top = name.bounding_box()["y"]
    card = dialog.locator(".account-preview .tile")
    header = dialog.locator(".modal-header").bounding_box()
    top = header["y"] + header["height"] + 12
    assert card.bounding_box()["y"] == pytest.approx(top, abs=1)
    expect(card.locator("[data-name]")).to_have_text("Резерв")

    dialog.locator(".icon-trigger").click()
    choice = dialog.locator('[data-icon="finance-coins"]')
    choice.click()
    path = choice.locator("path").get_attribute("d")
    dialog.locator(".icon-apply").click()
    expect(card.locator(".pic svg")).to_be_visible()
    expect(card.locator(".pic path")).to_have_attribute("d", path)
    expect(card).to_be_in_viewport(ratio=0.99)
    assert card.bounding_box()["y"] == pytest.approx(top, abs=1)

    dialog.locator("[name=color_id]").last.check()
    assert name.bounding_box()["y"] < name_top
    assert dialog.locator(".palette").evaluate("el => el.scrollTop > 0")
    swatch = dialog.locator("input:checked + .swatch-color")
    color = swatch.evaluate("el => getComputedStyle(el).backgroundColor")
    assert color in card.locator(".pic").evaluate("el => getComputedStyle(el).backgroundImage")
    expect(card).to_be_in_viewport(ratio=0.99)
    assert card.bounding_box()["y"] == pytest.approx(top, abs=1)


@pytest.mark.browser
def test_retry_after_committed_response_is_lost(creation_page):
    page, _ = creation_page
    page.get_by_role("button", name="Создать первый счёт").click()
    dialog = page.locator("#create-account")
    name = dialog.locator('[name="name"]')
    amount = dialog.locator('[name="opening_amount"]')
    kind = dialog.locator('[name="account_type"]')
    name.fill("Основная карта")
    amount.fill("1 234,50")
    dialog.locator(".icon-trigger").click()
    dialog.locator('[data-icon="finance-card"]').click()
    dialog.locator(".icon-apply").click()
    dialog.locator('[name="color_id"][value="18"]').check()
    submit = dialog.locator('button[type="submit"]')
    expect(kind).to_have_value("")
    with page.expect_response(
        lambda response: (
            response.url.endswith(reverse("validate_account_create"))
            and response.request.method == "POST"
        )
    ) as validation:
        amount.press("Tab")
    assert "account_type" in validation.value.json()["errors"]
    expect(submit).to_be_disabled()
    kind.select_option("debit")
    expect(submit).to_be_enabled()
    token = dialog.locator('[name="creation_token"]')
    original = token.input_value()
    assert original

    def lose_response(route):
        # Let the real server commit before dropping the response to the browser.
        response = route.fetch()
        assert response.status == 200
        expect(submit).to_be_disabled()
        route.abort()

    page.route("**" + reverse("account_create"), lose_response, times=1)
    submit.click()
    retry = dialog.get_by_role("button", name="Повторить")
    expect(retry).to_be_enabled()
    expect(name).to_have_value("Основная карта")
    expect(amount).to_have_value("1 234,50")
    expect(token).to_have_value(original)
    # Moving focus without editing must not revalidate an already committed name.
    name.focus()
    amount.focus()
    expect(retry).to_be_enabled()
    retry.click()
    card = page.locator(".account-grid .tile")
    expect(card).to_have_count(1)
    expect(card).to_contain_text("Основная карта")
    expect(card).to_contain_text("По умолчанию")
    expect(page.locator(".metric b")).to_have_text(["1 234,50 ₽", "1 234,50 ₽"])


@pytest.mark.browser
def test_second_account_default_can_be_cancelled_then_confirmed(creation_page):
    page, _ = creation_page
    dialog = page.locator("#create-account")
    cards = page.locator(".account-grid .tile")
    for index, name in enumerate(("Первая", "Вторая")):
        page.get_by_role("button", name="Создать счёт", exact=True).click()
        dialog.locator('[name="name"]').fill(name)
        dialog.locator('[name="account_type"]').select_option("debit")
        dialog.locator(".icon-trigger").click()
        dialog.locator('[data-icon="finance-card"]').click()
        dialog.locator(".icon-apply").click()
        dialog.locator('[name="color_id"][value="18"]').check()
        submit = dialog.locator('button[type="submit"]')
        if index:
            dialog.get_by_role("button", name="Доп. настройки").click()
            dialog.locator('[name="is_default"]').check()
            submit.click()
            confirmation = page.locator("#replace-default")
            confirmation.locator('[value="cancel"]').click()
            expect(cards).to_have_count(1)
            expect(dialog.locator('[name="name"]')).to_have_value(name)
            submit.click()
            confirmation.locator('[value="confirm"]').click()
        else:
            submit.click()
        expect(cards).to_have_count(index + 1)
        # The next dialog needs the deferred scripts from the newly rendered page.
        page.wait_for_load_state("domcontentloaded")
        expect(cards.first).to_contain_text(name)
        expect(cards.first).to_contain_text("По умолчанию")
