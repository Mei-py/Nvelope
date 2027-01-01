import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from envelopes.models import Envelope, PaymentOccurrence, PaymentSchedule
from envelopes.services import EnvelopeDraft, create_envelope

pytestmark = pytest.mark.django_db

DRAFT = {"name": "ЖКХ", "envelope_type": "required", "icon_id": "food-cart", "color_id": "44"}


@pytest.fixture
def home(client):
    user = create_user("bills_owner")
    client.force_login(user)
    return create_envelope(user, revision=0, draft=EnvelopeDraft(**DRAFT))


def draft(day):
    return {
        "new": {
            "name": "Интернет",
            "amount": "800,00",
            "due_date": day.isoformat(),
            "frequency": "monthly",
        },
        "to": "current",
    }


def command(client, revision, action, **payload):
    return client.post(
        reverse("bill_manage"),
        {"command": json.dumps({"action": action, **payload}), "revision": revision},
    )


def test_delete_unused_requires_explicit_confirmation(client, home):
    entry = draft(home.budget.local_date())
    assert command(client, 1, "links", envelope=home.pk, changes=[entry]).status_code == 200
    item = PaymentOccurrence.objects.get()
    assert command(client, 2, "delete_unused", id=item.pk).status_code == 400
    result = command(client, 2, "delete_unused", id=item.pk, confirmed=True)
    assert result.status_code == 200
    assert not PaymentSchedule.objects.exists()
    assert not PaymentOccurrence.objects.exists()
    assert Envelope.objects.get() == home


def test_series_move_cannot_duplicate_next_month(client, home):
    entry = draft(date(2025, 3, 5))
    assert command(client, 1, "links", envelope=home.pk, changes=[entry]).status_code == 200
    item = PaymentOccurrence.objects.get()
    fields = dict(id=item.pk, field="due_date", value="2025-04-07")
    for action in ("preview", "edit"):
        assert command(client, 2, action, series=True, **fields).status_code == 400
    assert command(client, 2, "edit", series=False, **fields).status_code == 200
    item.refresh_from_db()
    assert item.due_date == date(2025, 4, 7)


def test_catalogue_single_revisions_and_cancellation(client, home):
    entry = draft(date(2025, 3, 5))
    entry["new"]["frequency"] = "once"
    assert command(client, 1, "links", envelope=home.pk, changes=[entry]).status_code == 200
    pk = PaymentOccurrence.objects.get().pk
    for revision, (field, value) in enumerate(
        [("name", "Свет"), ("amount", "500"), ("due_date", "2025-04-02")], 2
    ):
        assert (
            command(
                client, revision, "edit", id=pk, series=False, field=field, value=value
            ).status_code
            == 200
        )
    url = reverse("bill_catalogue")
    bill = client.post(url).json()["schedules"][0]
    assert (bill["name"], Decimal(bill["amount"]), bill["date"], bill["ended"]) == (
        "Свет",
        500,
        "2025-04-02",
        False,
    )
    assert command(client, 5, "cancel", id=pk, series=False).status_code == 200
    assert client.post(url).json()["schedules"][0]["ended"]
    assert Decimal(command(client, 6, "summary", ids=[bill["id"]], drafts=[]).json()["once"]) == 0


def test_bill_preview_assignment_and_cancellation(client, home, allocate):
    day = home.budget.local_date()
    res = command(client, 1, "links", envelope=home.pk, changes=[draft(day)])
    assert res.status_code == 200 and res.json()["revision"] == "2"
    assert command(client, 1, "links", envelope=home.pk, changes=[draft(day)]).status_code == 409
    item = PaymentOccurrence.objects.get()
    allocate(home, 300)

    def details():
        return client.post(reverse("bill_catalogue"), query_params={"envelope": home.pk}).json()[
            "bills"
        ]

    bill = details()[0]
    assert Decimal(bill["gap"]) == 500 and Decimal(bill["covered"]) == 300
    change = {"id": item.pk, "series": True, "field": "amount", "value": "900"}
    preview = command(client, 3, "preview", **change)
    assert len(preview.json()["preview"]) == 3
    assert PaymentOccurrence.objects.count() == 1
    assert Decimal(details()[0]["amount"]) == 800
    assert command(client, 3, "edit", **change).status_code == 200
    assert Decimal(details()[0]["amount"]) == 900
    assert command(client, 4, "cancel", id=item.pk, series=False).status_code == 200
    assert details() == []
    assert home.entries.count() == 1


def test_collect_links_atomically_and_resolve_type_change(client, home):
    entry = draft(home.budget.local_date())
    fields = {**DRAFT, "name": "Дом", "revision": 1, "bill_links": json.dumps([entry])}
    result = client.post(reverse("envelope_create"), fields)
    assert result.status_code == 201
    schedule = PaymentSchedule.objects.get()
    owner = schedule.envelope_id
    assert owner != home.pk
    url = reverse("envelope_type_preview", args=[owner])
    save = reverse("envelope_edit", args=[owner])
    fields.update(envelope_type="reserve", revision=2, bill_links="[]")
    token = client.post(url, fields).json()["token"]
    assert client.post(save, {**fields, "confirmation": token}).status_code == 400
    fields["bill_links"] = json.dumps([{"id": schedule.pk, "from": owner, "to": home.pk}])
    assert client.post(save, {**fields, "confirmation": token}).status_code == 409
    fields["confirmation"] = client.post(url, fields).json()["token"]
    assert client.post(save, fields).status_code == 200
    schedule.refresh_from_db()
    assert schedule.envelope_id == home.pk
    assert Envelope.objects.get(pk=owner).envelope_type == "reserve"


def test_reject_foreign_bill_and_roll_back_entire_draft(client, home):
    day = home.budget.local_date()
    entry = {**draft(day), "to": None}
    assert command(client, 1, "keep", changes=[entry]).status_code == 200
    schedule = PaymentSchedule.objects.get()
    assert schedule.envelope_id is None
    other = create_user("bills_other")
    client.force_login(other)
    changes = [draft(day), {"id": schedule.pk, "from": None, "to": "current"}]
    fields = {**DRAFT, "name": "Другой", "revision": 0, "bill_links": json.dumps(changes)}
    assert client.post(reverse("envelope_create"), fields).status_code == 404
    assert not other.budget.envelopes.exists()
    assert client.get(reverse("bill_catalogue")).status_code == 405
    assert not client.post(reverse("bill_catalogue")).json()["schedules"]
    assert (
        command(client, 0, "cancel", id=schedule.occurrences.get().pk, series=True).status_code
        == 404
    )


@pytest.mark.browser
@pytest.mark.django_db(transaction=True)
def test_delete_unused_series_dialog(home, client, settings, live_server, request):
    entry = draft(home.budget.local_date())
    assert command(client, 1, "links", envelope=home.pk, changes=[entry]).status_code == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=request.config.getoption("--browser-channel"))
        page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        cookie = settings.SESSION_COOKIE_NAME
        page.context.add_cookies(
            [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
        )
        page.goto(live_server.url + reverse("envelopes"))
        page.locator("[data-envelope-card] [data-open-envelope]").first.click()
        page.locator(".bill-name").click()
        page.get_by_role("button", name="Отменить платёж").click()
        page.get_by_role("button", name="Удалить ошибочную серию").click()
        confirmation = page.get_by_role("dialog", name="Удалить ошибочную серию?")
        expect(confirmation).to_be_visible()
        if folder := os.environ.get("ALLOCATION_SCREENSHOTS"):
            page.evaluate("document.fonts.ready")
            page.screenshot(path=Path(folder) / "bill-deletion.png")
        confirmation.get_by_role("button", name="Удалить", exact=True).click()
        expect(page.locator(".bill-name")).to_have_count(0)
        browser.close()
    assert not PaymentSchedule.objects.exists()


@pytest.mark.browser
@pytest.mark.django_db(transaction=True)
def test_bill_dialogs(home, client, settings, live_server, request):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=request.config.getoption("--browser-channel"))
        page = browser.new_page(viewport={"width": 1366, "height": 920}, reduced_motion="reduce")
        cookie = settings.SESSION_COOKIE_NAME
        page.context.add_cookies(
            [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(live_server.url + reverse("envelopes"))
        page.locator("[data-envelope-card] [data-open-envelope]").first.click()
        page.locator("[data-bill-add]").click()
        page.get_by_role("button", name="Создать платёж").click()
        page.locator("#bill-name").fill("Интернет")
        page.locator("#bill-amount").fill("800")
        page.locator("#bill-frequency").select_option("monthly")
        if folder := os.environ.get("ALLOCATION_SCREENSHOTS"):
            page.evaluate("document.fonts.ready")
            page.screenshot(path=Path(folder) / "bill-create.png")
        page.get_by_role("button", name="Создать", exact=True).click()
        expect(page.locator(".bill-option input")).to_be_checked()
        page.locator(".bill-dialog [type=submit]").click()
        expect(page.locator(".bill-name")).to_contain_text("Интернет")
        if folder:
            page.screenshot(path=Path(folder) / "bill-details.png")
        assert "occurrence=" in page.locator(".bill-entry a").get_attribute("href")
        page.locator(".bill-name").click()
        page.locator(".bill-dialog").get_by_role("button", name="Редактировать").click()
        page.get_by_role("button", name="Сумму").click()
        page.locator("#bill-amount").fill("900")
        page.get_by_label("К этому и всем последующим").check()
        expect(page.locator(".bill-preview .bill-line")).to_have_count(3)
        page.evaluate("document.fonts.ready")
        for width in (1366, 390, 320):
            page.set_viewport_size({"width": width, "height": 620})
            for theme in ("light", "dark"):
                page.evaluate("(t)=>document.documentElement.dataset.theme=t", theme)
                assert page.locator(
                    ".bill-dialog[open] .modal-body,.bill-dialog[open] .modal-footer"
                ).evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth+1)")
        page.get_by_role("button", name="Сохранить", exact=True).click()
        expect(page.locator(".bill-name")).to_contain_text("900")
        page.locator("#envelope-details [data-edit]").click()
        editor = page.locator("#envelope-editor")
        expect(editor.locator(".bill-trigger")).to_contain_text("(1)")
        editor.locator("[name=description]").fill("Семейные расходы")
        editor.locator(".bill-trigger").click()
        page.get_by_role("button", name="Создать платёж").click()
        page.locator("#bill-name").fill("Вода")
        page.locator("#bill-amount").fill("300")
        page.get_by_role("button", name="Создать", exact=True).click()
        expect(page.locator(".bill-option input:checked")).to_have_count(2)
        expect(page.locator(".bill-dialog")).to_contain_text("В месяц 900 ₽ · Разовые 300 ₽")
        page.locator(".bill-dialog [type=submit]").click()
        expect(editor.locator(".bill-trigger")).to_contain_text("(2)")
        expect(editor.locator("[name=description]")).to_have_value("Семейные расходы")
        editor.locator("[name=envelope_type]").select_option("reserve")
        page.get_by_role("button", name="Продолжить").click()
        expect(editor.locator(".bill-trigger")).to_be_hidden()
        editor.locator("[type=submit]").click()
        page.locator("[data-confirm-type]").click()
        expect(page.locator("[data-envelope-group=reserve] [data-envelope-card]")).to_have_count(1)
        page.locator("[data-create-envelope=required]").click()
        editor.locator("[name=name]").fill("Черновик")
        editor.locator(".bill-trigger").click()
        page.get_by_role("button", name="Создать платёж").click()
        page.locator("#bill-name").fill("Свет")
        page.locator("#bill-amount").fill("500")
        page.locator(".bill-dialog").get_by_role("button", name="Создать", exact=True).click()
        expect(page.locator(".bill-option input:checked")).to_have_count(1)
        page.locator(".bill-dialog [type=submit]").click()
        editor.get_by_role("button", name="Отмена").click()
        page.locator("#discard-dialog [value=confirm]").click()
        page.locator(".bill-dialog [type=submit]").click()
        expect(page.locator(".bill-dialog")).to_have_count(0)
        assert not errors
        browser.close()
    assert PaymentSchedule.objects.filter(envelope=None).count() == 3
    assert Envelope.objects.count() == 1
