"""D421, D427 and D428. A linked bill is settled by one actual expense."""

import os
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import reverse
from playwright.sync_api import expect
from test_expense_form import open_expense  # noqa: F401
from test_transaction_corrections import account, apply_change, delete, edit, url

from access.services import create_user
from envelopes.funding import balance
from envelopes.payments import create_payment, delete_unused_series
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.models import TransactionRevision

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("bill_payer")
    client.force_login(user)
    return user


def prepare(owner, allocate):
    card = account(owner, opening=12000)
    env = create_envelope(
        owner,
        revision=1,
        draft=EnvelopeDraft(
            name="ЖКХ", envelope_type="required", icon_id="home-house", color_id="17"
        ),
    )
    allocate(env, 10000)
    budget = owner.budget
    budget.refresh_from_db()
    bill = create_payment(budget, env.pk, "Квартплата", Decimal(7000), budget.local_date())
    return card, env, bill


@pytest.fixture
def setup(owner, allocate):
    return prepare(owner, allocate)


def test_draft_reads_never_provision_monthly_bills(client, owner, setup):
    card, env, _ = setup
    budget = card.budget
    budget.refresh_from_db()
    previous = budget.local_date().replace(day=1) - timedelta(days=1)
    bill = create_payment(budget, env.pk, "Связь", Decimal(200), previous, "monthly")
    schedule = bill.schedule
    for name in ("expense", "income"):
        assert client.get(reverse(name)).status_code == 200
    endpoint = reverse("expense_open")
    assert client.get(endpoint).status_code == 405
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(owner)
    assert strict.post(endpoint).status_code == 403
    assert schedule.occurrences.count() == 1
    for _ in range(2):
        response = client.post(endpoint)
        assert len([b for b in response.json()["bills"] if b["name"] == "Связь"]) == 2
    assert schedule.occurrences.count() == 2
    assert card.movements.count() == 1


def purchase(setup, amount, remainder=""):
    card, env, bill = setup
    card.budget.refresh_from_db()
    return dict(
        account_id=card.pk,
        envelope_id=env.pk,
        occurrence_id=bill.pk,
        effective_date=card.budget.local_date(),
        effective_time="12:30",
        amount=amount,
        revision=card.budget.revision,
        submission_key=uuid4(),
        remainder=remainder,
    )


def pay(client, setup, amount, remainder=""):
    payload = purchase(setup, amount, remainder)
    result = client.post(reverse("expense"), payload)
    assert result.status_code == 201, result.content
    assert client.post(reverse("expense"), payload).json()["id"] == result.json()["id"]
    return setup[0].movements.get(pk=result.json()["id"])


def test_cannot_delete_series_with_live_or_historical_expense(client, owner, setup):
    card, _, bill = setup
    movement = pay(client, setup, 2000, "later")
    card.budget.refresh_from_db()
    with pytest.raises(ValidationError):
        delete_unused_series(card.budget, bill.pk)
    apply_change(client, movement, delete(owner))
    card.budget.refresh_from_db()
    assert bill.paid == 0
    with pytest.raises(ValidationError):
        delete_unused_series(card.budget, bill.pk)


def test_linked_partial_requires_decision_and_recomputes_after_deletion(client, owner, setup):
    card, env, bill = setup
    data = purchase(setup, 4000)
    preview = client.post(reverse("expense_preview"), data).json()
    assert not preview["payment"]["ready"]
    assert not preview["funding"]["can_save"]
    assert client.post(reverse("expense"), data).status_code == 422
    assert card.movements.count() == 1
    pay(client, setup, 4000, "later")
    middle = pay(client, setup, 2000, "later")
    pay(client, setup, 1000)
    assert bill.outstanding == 0 and balance(env) == 3000
    assert client.post(reverse("expense"), purchase(setup, 100)).status_code == 422
    apply_change(client, middle, delete(owner))
    card.refresh_from_db()
    assert card.current_balance == 7000 and balance(env) == 5000
    assert bill.paid == 5000 and bill.outstanding == 2000
    assert TransactionRevision.objects.filter(before__lines__0__occurrence_id=bill.pk).exists()


@pytest.mark.parametrize(("amount", "decision"), [(4000, "close"), (7500, "")])
def test_early_or_excess_payment_and_correction(client, owner, setup, amount, decision):
    card, env, bill = setup
    movement = pay(client, setup, amount, decision)
    bill.refresh_from_db()
    assert bill.paid == amount and bill.outstanding == 0
    assert bill.closed_for_less == bool(decision)
    assert balance(env) == 10000 - amount
    assert client.get(url(movement)).status_code == 200
    correction = edit(owner, card, 3500, effective_date=card.budget.local_date())
    preview = client.post(url(movement), correction).json()
    assert not preview["payment"]["ready"]
    assert (
        client.post(
            url(movement), correction | {"confirmation": preview["confirmation"]}
        ).status_code
        == 400
    )
    apply_change(client, movement, correction | {"remainder": "later"})
    bill.refresh_from_db()
    assert not bill.closed_for_less and bill.outstanding == 3500
    assert balance(env) == 6500


def test_foreign_bill_and_changed_replay_are_rejected(client, setup, allocate):
    foreign = prepare(create_user("bill_other"), allocate)[2]
    data = purchase(setup, 4000, "later")
    assert client.post(reverse("expense"), data | {"occurrence_id": foreign.pk}).status_code == 404
    assert client.post(reverse("expense"), data).status_code == 201
    assert client.post(reverse("expense"), data | {"remainder": "close"}).status_code == 422
    assert setup[2].outstanding == 3000 and foreign.outstanding == 7000


@pytest.mark.parametrize("endpoint", ["income", "expense_income"])
def test_only_new_eligible_receipts_offer_distribution(endpoint, client, setup):
    card = setup[0]
    for amount in (999, 1000):
        card.budget.refresh_from_db()
        payload = dict(
            account_id=card.pk,
            amount=amount,
            effective_time="12:30",
            effective_date=card.budget.local_date(),
            revision=card.budget.revision,
            submission_key=uuid4(),
        )
        for _ in range(2):
            assert client.post(reverse(endpoint), payload).status_code == 201
    prompts = client.session["allocation_prompts"]
    assert len(prompts) == 1 and Decimal(prompts[0][0]) == 1000


@pytest.mark.browser
def test_future_month_does_not_change_match(open_expense, setup):  # noqa: F811
    card, env, bill = setup
    card.budget.refresh_from_db()
    future = bill.due_date.replace(day=1) + timedelta(days=32)
    create_payment(card.budget, env.pk, "Будущая оплата", Decimal(7000), future)
    with open_expense(envelope_id=env.pk) as (_, dialog):
        dialog.locator("[name=amount]").fill("7000")
        expect(dialog.locator("[data-bill-name]")).to_have_text("Квартплата")


@pytest.mark.browser
def test_ambiguous_match_never_pays_automatically(open_expense, setup):  # noqa: F811
    card, env, bill = setup
    card.budget.refresh_from_db()
    create_payment(card.budget, env.pk, "Ремонт", Decimal(7000), bill.due_date)
    with open_expense(envelope_id=env.pk) as (_, dialog):
        dialog.locator("[name=amount]").fill("7000")
        expect(dialog.locator("[data-bill-choose]")).to_be_visible()
        dialog.locator("[value=save]").click()
        expect(dialog).not_to_be_visible()
    assert bill.outstanding == 7000 and balance(env) == 3000


@pytest.mark.browser
@pytest.mark.parametrize("mobile", [False, True])
def test_match_picker_and_partial_choice(open_expense, setup, mobile):  # noqa: F811
    with open_expense(mobile=mobile, envelope_id=setup[1].pk) as (page, dialog):
        amount = dialog.locator("[name=amount]")
        amount.fill("7000")
        expect(dialog.locator("[data-match]")).to_have_text("Подсказка по сумме")
        dialog.locator("[data-bill-remove]").click()
        dialog.locator("[data-bill-choose]").click()
        page.locator("#expense-bill-picker [data-bill-options] button").click()
        amount.fill("4000")
        expect(dialog.locator("[data-bill-difference]")).to_be_visible()
        submit = dialog.locator("[value=save]")
        expect(submit).to_be_disabled()
        dialog.locator("[name=remainder][value=later]").check()
        expect(submit).to_be_enabled()
        if folder := os.environ.get("ALLOCATION_SCREENSHOTS"):
            page.evaluate("document.fonts.ready")
            device = "phone" if mobile else "desktop"
            page.screenshot(path=Path(folder) / f"bill-expense-{device}.png")
        assert dialog.locator(".modal-body").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        submit.click()
        expect(dialog).not_to_be_visible()
    assert setup[2].outstanding == 3000


@pytest.mark.browser
def test_bill_deep_link_and_correction(open_expense, live_server, setup):  # noqa: F811
    with open_expense(mobile=True) as (page, dialog):
        page.goto(
            live_server.url
            + reverse("transactions")
            + f"?expense_envelope={setup[1].pk}&occurrence={setup[2].pk}"
        )
        expect(dialog.locator("[name=amount]")).to_have_value("7000")
        expect(dialog.locator("[data-bill-name]")).to_have_text("Квартплата")
        dialog.locator("[value=save]").click()
        expect(dialog).not_to_be_visible()
        page.locator("[data-row][data-kind=expense]").click()
        editor = page.locator("#operation-detail")
        editor.locator("[name=amount]").fill("6000")
        submit = editor.locator("[type=submit]")
        submit.click()
        expect(editor.locator("[data-bill-difference]")).to_be_visible()
        expect(submit).to_be_disabled()
        editor.locator("[name=remainder][value=close]").check()
        expect(submit).to_be_enabled()
        submit.click()
        expect(editor).not_to_be_visible()
    setup[2].refresh_from_db()
    assert setup[2].closed_for_less and setup[2].paid == 6000
