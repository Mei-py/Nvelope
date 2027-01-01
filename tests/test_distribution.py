import os
from datetime import date, time
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from access.services import create_user
from accounts.services import create_account, new_creation_key
from envelopes.funding import balances
from envelopes.payments import create_payment
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.services import post_expense

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def example(client):
    owner = create_user("distribution_example")
    client.force_login(owner)
    account = create_account(
        owner,
        name="Карта",
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=12000,
        opening_date=date(2024, 1, 1),
        creation_key=new_creation_key(),
        revision=0,
    )
    budget = account.budget
    envelopes = []
    for name, value in [("ЖКХ", 7500), ("Страховка", 2800)]:
        budget.refresh_from_db()
        env = create_envelope(
            owner,
            revision=budget.revision,
            draft=EnvelopeDraft(
                name=name, envelope_type="required", icon_id="home-tap", color_id="17"
            ),
        )
        budget.refresh_from_db()
        create_payment(budget, env.pk, name, Decimal(value), budget.local_date())
        envelopes.append(env.pk)
    budget.refresh_from_db()
    return (
        account,
        envelopes,
        {"revision": budget.revision, "key": str(uuid4()), "period": "days30"},
    )


def test_deficit_requires_separate_coverage(example, client):
    account, (a, b), draft = example
    budget = account.budget
    post_expense(
        budget.owner,
        account_id=account.pk,
        envelope_id=a,
        amount=500,
        effective_date=budget.local_date(),
        effective_time=time(0),
        submission_key=uuid4(),
        revision=budget.revision,
        defer_coverage=True,
    )
    budget.refresh_from_db()
    draft["revision"] = budget.revision
    url = reverse("allocation_draft")
    assert balances(budget)[a] == -500
    assert client.post(url, draft | {"action": "review", f"amount_{a}": "800"}).status_code == 409
    assert client.post(url, draft | {"action": "fill"}).json()["values"] == {str(b): 280000}
    page = client.get(reverse("allocation"))
    assert b"data-settle-deficit" in page.content


def test_link_and_refill_only_required(example, client):
    account, (a, b), draft = example
    budget = account.budget
    everyday = create_envelope(
        budget.owner,
        revision=budget.revision,
        draft=EnvelopeDraft(
            name="Продукты", envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )
    budget.refresh_from_db()
    create_payment(budget, everyday.pk, "Сервис", 300, budget.local_date())
    bill = create_payment(budget, None, "Связь", 200, budget.local_date())
    draft["revision"] = budget.revision
    url = reverse("allocation_draft")
    before = client.post(url, draft | {"action": "fill"}).json()
    assert before["values"] == {str(a): 750000, str(b): 280000}
    assert before["unlinked"][0]["amount"] == 20000
    result = client.post(
        url, draft | {"action": "link", "schedule": bill.schedule_id, "target": a}
    ).json()
    assert not result["unlinked"]
    assert balances(budget) == {}
    draft["revision"] = result["revision"]
    assert client.post(url, draft | {"action": "fill"}).json()["values"][str(a)] == 770000


def test_group_confirmation_is_scoped_atomic_and_retryable(example, client):
    account, (a, b), draft = example
    url = reverse("allocation_draft")
    assert client.get(reverse("allocation")).status_code == 200
    assert client.get(reverse("allocation"), {"envelope": 999999}).status_code == 404
    assert client.post(
        url, draft | {"action": "fill", f"manual_{a}": "1", f"amount_{a}": "0"}
    ).json()["values"] == {str(a): 0, str(b): 280000}
    assert client.post(url, draft | {"action": "fill"}).json()["values"] == {
        str(a): 750000,
        str(b): 280000,
    }
    values = draft | {"action": "review", f"amount_{a}": "8000", f"amount_{b}": "2800,52"}
    assert client.post(url, values | {f"amount_{a}": "12000"}).status_code == 409
    assert client.post(url, values | {"amount_999999": "1"}).status_code == 404
    assert client.post(url, values | {f"amount_{a}": "-1"}).status_code == 409
    token = client.post(url, values).json()["token"]
    assert balances(account.budget) == {}
    confirm = reverse("allocation_confirm")
    assert client.post(confirm, {"token": token + "x"}).status_code == 422
    client.force_login(create_user("another_distributor"))
    assert client.post(confirm, {"token": token}).status_code == 404
    client.force_login(account.budget.owner)
    for _ in range(2):
        assert client.post(confirm, {"token": token}).status_code == 200
    assert client.post(url, values).status_code == 409
    assert balances(account.budget) == {a: 8000, b: Decimal("2800.52")}
    account.refresh_from_db()
    assert account.current_balance == 12000


def test_stale_review_and_custom_period(example, client, allocate):
    account, (a, _), draft = example
    url = reverse("allocation_draft")
    values = draft | {"period": "custom", "remember": "1", f"amount_{a}": "100"}
    assert client.post(url, values | {"action": "fill"}).status_code == 409
    result = client.post(url, values | {"action": "review"}).json()
    assert result["until"] == ""
    assert client.get(reverse("allocation")).context["period"] == "custom"
    allocate(account.budget.envelopes.get(pk=a), 50)
    assert client.post(reverse("allocation_confirm"), {"token": result["token"]}).status_code == 409
    assert balances(account.budget) == {a: 50}


def test_prompt_only_for_new_eligible_receipts(client, example):
    account, _, _ = example
    for amount in (999, 1000):
        draft = client.get(reverse("income")).json()
        receipt = {
            "account_id": str(account.pk),
            "amount": str(amount),
            "effective_date": draft["effective_date"],
            "effective_time": "12:00",
            "submission_key": draft["submission_key"],
            "revision": draft["revision"],
        }
        for _ in range(2):
            assert client.post(reverse("income"), receipt).status_code == 201
        data = client.post(reverse("allocation_prompt")).json()
        if amount == 999:
            assert data == {}
        else:
            assert len(data["entries"]) == 1
            assert Decimal(data["free"]) == 13999
            assert Decimal(data["need"]) == 10300
            assert client.post(reverse("allocation_prompt")).json() == {}


@pytest.mark.browser
def test_distribution_journey(example, client, live_server, settings, request):
    account, (a, b), _ = example
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=request.config.getoption("--browser-channel"))
        page = browser.new_page(reduced_motion="reduce")
        cookie = settings.SESSION_COOKIE_NAME
        page.context.add_cookies(
            [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
        )
        page.goto(live_server.url + reverse("allocation") + f"?envelope={a}")
        field = page.locator(f"[name=amount_{a}]")
        expect(field).to_be_focused()
        page.locator("#fill").click()
        expect(field).to_have_value("7500")
        field.fill("0")
        page.locator("#fill").click()
        expect(page.locator("#used")).to_have_text("2 800 ₽")
        field.fill("12000")
        expect(page.locator("#review")).to_be_disabled()
        field.fill("8000")
        expect(page.locator("#left")).to_have_text("1 200 ₽")
        expect(page.locator("#tip")).to_contain_text("хватит денег")
        for theme in ("light", "dark"):
            page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
            for width in (1366, 390, 320):
                page.set_viewport_size({"width": width, "height": 630})
                page.evaluate("document.fonts.ready")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if folder := os.environ.get("ALLOCATION_SCREENSHOTS"):
                    page.evaluate("window.scrollTo(0,0)")
                    # Capture the fixed mobile navigation at the bottom of the full document.
                    height = page.evaluate("document.documentElement.scrollHeight")
                    page.set_viewport_size({"width": width, "height": height})
                    page.screenshot(
                        path=Path(folder) / f"allocation-{theme}-{width}.png", full_page=True
                    )
                    page.set_viewport_size({"width": width, "height": 630})
        page.locator("#review").click()
        page.locator("#fund-dialog [value=confirm]").click()
        page.wait_for_url(live_server.url + reverse("envelopes"))
        browser.close()
    assert balances(account.budget) == {a: 8000, b: 2800}
