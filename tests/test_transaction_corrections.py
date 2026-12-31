import json
from datetime import date, time
from decimal import Decimal
from uuid import uuid4

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connection, transaction
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from test_standalone_funding import envelope

from access.services import create_user
from accounts.lifecycle import archive_account, preview_account_archive
from accounts.models import AccountMovement
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from envelopes.funding import balance, position
from envelopes.models import FundingEvent
from transactions.history import transaction_history
from transactions.models import ExpenseLine, Transfer
from transactions.reconciliation import post_reconciliation
from transactions.services import post_expense, post_income
from transactions.transfers import post_transfer

pytestmark = pytest.mark.django_db(transaction=True)
DAY = date(2024, 4, 10)


@pytest.fixture
def owner(client):
    user = create_user("corrections_example")
    client.force_login(user)
    return user


def revision(user):
    user.budget.refresh_from_db()
    return user.budget.revision


def account(user, name="Основной", opening=1000):
    return create_account(
        user,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=opening,
        opening_date=date(2024, 1, 1),
        creation_key=new_creation_key(),
        revision=revision(user),
    )


def category(user, name="Продукты"):
    return user.budget.expense_categories.create(
        name=name, color_id="18", icon_id="home-house", spending_type=SpendingType.EVERYDAY
    )


def entry(user, amount):
    return dict(
        amount=amount,
        effective_date=DAY,
        effective_time=time(10),
        submission_key=uuid4(),
        revision=revision(user),
    )


def url(row):
    return reverse("transaction_detail", args=[row.pk])


def edit(user, card, amount, **fields):
    return (
        dict(
            action="edit",
            revision=revision(user),
            account_id=card.pk,
            amount=amount,
            effective_date=DAY.isoformat(),
            effective_time="12:30",
            comment="Уточнение",
        )
        | fields
    )


def delete(user):
    return dict(action="delete", revision=revision(user))


def preview(client, row, data):
    response = client.post(url(row), data)
    assert response.status_code == 200, response.content
    result = response.json()
    assert result["confirmation"]
    return result


def apply_change(client, row, data, *, overdraft=False, reconcile=None):
    result = preview(client, row, data)
    assert result["overdraft"] is overdraft
    if reconcile is not None:
        assert result["reconcile"] is reconcile
    confirmed = data | {"confirmation": result["confirmation"]}
    if overdraft:
        assert client.post(url(row), confirmed).status_code == 400
        confirmed["confirm_overdraft"] = "1"
    response = client.post(url(row), confirmed)
    assert response.status_code == 200, response.content
    assert response.json()["saved"]
    assert response.json()["revision"] == data["revision"] + 1
    assert bool(response.json().get("reconcile_accounts")) is overdraft
    return confirmed


def balances(user):
    return list(user.budget.accounts.order_by("pk").values_list("current_balance", flat=True))


def test_income_preview_is_bound_to_draft_and_revision(client, owner):
    card = account(owner)
    other = account(owner, "Копилка")
    source = owner.budget.income_sources.create(name="Аванс", icon_id="finance-card", color_id="18")
    income = post_income(owner, account_id=card.pk, **entry(owner, 200))
    data = edit(owner, other, "300,25", income_source_id=source.pk, effective_date="2024-05-01")
    result = preview(client, income, data)
    assert result["months"] == ["2024-04", "2024-05"]
    token = result["confirmation"]
    confirmed = data | {"confirmation": token}
    for changed in ({"amount": 400}, {"confirmation": token + "x"}, {"action": "delete"}):
        assert client.post(url(income), confirmed | changed).status_code == 400
    assert balances(owner) == [1200, 1000]
    assert revision(owner) == data["revision"]
    post_income(owner, account_id=card.pk, **entry(owner, 50))
    assert client.post(url(income), confirmed).status_code == 400
    data["revision"] = revision(owner)
    saved = apply_change(client, income, data)
    assert client.post(url(income), saved).status_code == 400
    assert balances(owner) == [1050, Decimal("1300.25")]
    income.refresh_from_db()
    assert income.account_id == other.pk and income.income_source_id == source.pk
    assert (income.effective_date, income.effective_time) == (date(2024, 5, 1), time(12, 30))
    assert income.comment == "Уточнение"
    assert transaction_history(owner, DAY, DAY).totals.income == 50
    apply_change(client, income, delete(owner))
    assert balances(owner) == [1050, 1000]
    assert client.get(url(income)).status_code == 404


def test_past_month_warning_excludes_comment_only_edits(client, owner):
    card = account(owner)
    income = post_income(owner, account_id=card.pk, **entry(owner, 200))
    data = edit(owner, card, 200, effective_time="10:00")
    assert preview(client, income, data)["months"] == []
    assert preview(client, income, data | {"amount": 100})["months"] == ["2024-04"]
    assert preview(client, income, delete(owner))["months"] == ["2024-04"]


def test_deleted_receipt_cannot_be_reposted_by_a_retry(client, owner):
    card = account(owner)
    draft = entry(owner, 200)
    income = post_income(owner, account_id=card.pk, **draft)
    apply_change(client, income, delete(owner))
    with pytest.raises(ValidationError, match="Сохранённая операция недоступна"):
        post_income(owner, account_id=card.pk, **draft)
    assert balances(owner) == [1000]


def test_transfer_removal_requires_consent_for_recipient_overdraft(client, owner):
    source = account(owner)
    target = account(owner, "Кошелёк", opening=0)
    transfer = post_transfer(
        owner, source_id=source.pk, destination_id=target.pk, fee=10, **entry(owner, 100)
    )
    post_expense(owner, account_id=target.pk, category_id=category(owner).pk, **entry(owner, 75))
    apply_change(client, transfer.outgoing, delete(owner), overdraft=True)
    assert balances(owner) == [1000, -75]
    assert "mismatches=0" in call_command("verify_balances")


def test_expense_edit_moves_line_and_delete_restores_new_account(client, owner):
    card = account(owner)
    other = account(owner, "Копилка")
    expense = post_expense(
        owner, account_id=card.pk, category_id=category(owner).pk, **entry(owner, 150)
    )
    transport = category(owner, "Такси")
    apply_change(client, expense, edit(owner, other, 350, category_id=transport.pk))
    expense.refresh_from_db()
    line = expense.expense_lines.get()
    assert (expense.amount, line.amount, line.category_id) == (-350, 350, transport.pk)
    assert balances(owner) == [1000, 650]
    assert transaction_history(owner, DAY, DAY).totals.spending == 350
    apply_change(client, expense, delete(owner))
    assert not ExpenseLine.objects.exists()
    assert balances(owner) == [1000, 1000]
    assert not transaction_history(owner, DAY, DAY).days


@pytest.mark.parametrize(("old_fee", "fee"), [(10, 50), (None, 50), (10, 0)])
def test_transfer_replaces_both_accounts_and_optional_fee_atomically(client, owner, old_fee, fee):
    source, target, payer, recipient = [account(owner, name) for name in ("А", "Б", "В", "Г")]
    transfer = post_transfer(
        owner, source_id=source.pk, destination_id=target.pk, fee=old_fee, **entry(owner, 200)
    )
    outgoing = transfer.outgoing
    data = edit(owner, payer, 400, destination_id=recipient.pk, fee=fee or "")
    result = preview(client, outgoing, data)
    assert {item["id"]: Decimal(item["after"]) for item in result["balances"] if "id" in item} == {
        source.pk: 1000,
        target.pk: 1000,
        payer.pk: 600 - fee,
        recipient.pk: 1400,
    }
    assert {
        item["name"]: Decimal(item["after"]) for item in result["balances"] if "id" not in item
    } == {
        "Средства в бюджете": 4000 - fee,
        "Не распределено": 4000 - fee,
    }
    assert balances(owner) == [800 - (old_fee or 0), 1200, 1000, 1000]
    apply_change(client, outgoing, data)
    transfer.refresh_from_db()
    assert balances(owner) == [1000, 1000, 600 - fee, 1400]
    assert transfer.outgoing.account_id == payer.pk
    assert transfer.incoming.account_id == recipient.pk
    assert transfer.outgoing.amount == -400 and transfer.incoming.amount == 400
    if fee:
        assert transfer.fee.account_id == payer.pk and transfer.fee.amount == -fee
    else:
        assert transfer.fee_id is None
    assert transaction_history(owner, DAY, DAY).totals.spending == fee
    apply_change(client, outgoing, delete(owner))
    assert balances(owner) == [1000] * 4
    assert not Transfer.objects.exists()
    assert AccountMovement.objects.count() == 4


@pytest.mark.parametrize("move", [False, True])
def test_uncovered_income_cannot_be_deleted_and_negative_edit_needs_consent(client, owner, move):
    card = account(owner, opening=0)
    other = account(owner, "Резерв", opening=0)
    income = post_income(owner, account_id=card.pk, **entry(owner, 500))
    post_expense(owner, account_id=card.pk, category_id=category(owner).pk, **entry(owner, 450))
    assert client.post(url(income), delete(owner) | {"confirm_overdraft": "1"}).status_code == 400
    assert balances(owner) == [50, 0]
    data = edit(owner, other if move else card, 500 if move else 300)
    apply_change(client, income, data, overdraft=True)
    assert balances(owner) == ([-450, 500] if move else [-150, 0])


def test_adjustment_replaces_only_its_own_release(client, owner, allocate):
    card = account(owner)
    env = owner.budget.envelopes.get(pk=envelope(owner, "Продукты"))
    allocate(env, 800)
    check = post_reconciliation(
        owner,
        account_id=card.pk,
        observed_balance=500,
        revision=revision(owner),
        submission_key=uuid4(),
        adjust=True,
        releases={env.pk: Decimal("300")},
    )
    row = check.adjustment
    event = FundingEvent.objects.get(movement=row)
    data = dict(action="edit", revision=revision(owner), amount="-500", comment="Сверка")
    apply_change(client, row, data)
    assert FundingEvent.objects.get(movement=row).pk == event.pk
    change = data | dict(revision=revision(owner), amount="-400")
    pending = preview(client, row, change)
    assert not pending["receipt_funding"]["ready"]
    assert (
        client.post(url(row), change | {"confirmation": pending["confirmation"]}).status_code == 400
    )
    assert balance(env) == 500
    apply_change(client, row, change | {"receipt_amounts": json.dumps({env.pk: "200"})})
    assert balance(env) == 600
    assert position(owner.budget).free == 0
    assert FundingEvent.objects.filter(movement=row).count() == 1
    assert "mismatches=0" in call_command("verify_balances")
    apply_change(client, row, delete(owner))
    assert balance(env) == 800
    assert position(owner.budget).free == 200
    assert not FundingEvent.objects.filter(movement_id=row.pk).exists()
    check.refresh_from_db()
    assert check.voided_at and check.adjustment_id is None


def test_positive_adjustment_requires_available_money_to_undo(client, owner, allocate):
    card = account(owner)
    row = post_reconciliation(
        owner,
        account_id=card.pk,
        observed_balance=1500,
        revision=revision(owner),
        submission_key=uuid4(),
        adjust=True,
    ).adjustment
    env = owner.budget.envelopes.get(pk=envelope(owner, "Резерв"))
    allocate(env, 1400)
    apply_change(client, row, dict(action="edit", revision=revision(owner), amount="450"))
    assert client.post(url(row), delete(owner)).status_code == 400
    assert balance(env) == 1400
    assert position(owner.budget).free == 50


def test_adjustment_changes_keep_original_review_and_do_not_affect_income(client, owner):
    card = account(owner)
    draft = dict(
        account_id=card.pk,
        observed_balance=900,
        revision=revision(owner),
        submission_key=uuid4(),
        adjust=True,
    )
    check = post_reconciliation(owner, **draft)
    adjustment = check.adjustment
    data = dict(action="edit", revision=revision(owner), amount="50", comment="Повторная сверка")
    assert client.post(url(adjustment), data | {"amount": 0}).status_code == 400
    apply_change(client, adjustment, data)
    check.refresh_from_db()
    assert check.voided_at and check.adjustment_id == adjustment.pk
    with pytest.raises(ValidationError, match="Сохранённая сверка недоступна"):
        post_reconciliation(owner, **draft)
    assert (check.recorded_balance, check.observed_balance) == (1000, 900)
    assert balances(owner) == [1050]
    assert "mismatches=0" in call_command("verify_balances")
    day = adjustment.effective_date
    totals = transaction_history(owner, day, day).totals
    assert totals.income == totals.spending == 0
    apply_change(client, adjustment, delete(owner))
    check.refresh_from_db()
    assert check.voided_at and check.adjustment_id is None
    with pytest.raises(IrreversibleError), transaction.atomic():
        MigrationExecutor(connection).migrate([("accounts", "0005_archived_zero_balance")])
    assert "mismatches=0" in call_command("verify_balances")
    assert balances(owner) == [1000]


def test_late_clock_time_already_included_in_reconciliation(client, owner):
    card = account(owner)
    today = owner.budget.local_date()
    fields = entry(owner, 500) | dict(effective_date=today, effective_time=time.max)
    income = post_income(owner, account_id=card.pk, **fields)
    post_reconciliation(
        owner,
        account_id=card.pk,
        observed_balance=1500,
        revision=revision(owner),
        submission_key=uuid4(),
    )
    data = edit(owner, card, 200, effective_date=today, effective_time=time.max)
    apply_change(client, income, data, reconcile=True)


def test_change_before_reconciliation_warns_before_commit(client, owner):
    card = account(owner)
    income = post_income(owner, account_id=card.pk, **entry(owner, 500))
    post_reconciliation(
        owner,
        account_id=card.pk,
        observed_balance=1500,
        revision=revision(owner),
        submission_key=uuid4(),
    )
    apply_change(client, income, edit(owner, card, 200), reconcile=True)
    assert balances(owner) == [1200]


def test_only_owner_can_access_details_and_post_valid_changes(client, owner):
    card = account(owner)
    income = post_income(owner, account_id=card.pk, **entry(owner, 500))
    target = url(income)
    assert Client().get(target).status_code == 302
    assert Client().post(target).status_code == 302
    guarded = Client(enforce_csrf_checks=True)
    guarded.force_login(owner)
    assert guarded.post(target, delete(owner)).status_code == 403
    stranger = create_user("correction_elsewhere")
    foreign = account(stranger, "Чужой")
    outsider = Client()
    outsider.force_login(stranger)
    assert outsider.get(target).status_code == 404
    assert outsider.post(target, delete(stranger)).status_code == 404
    response = client.get(target)
    assert "no-store" in response["Cache-Control"]
    assert "Чужой" not in response.content.decode()
    data = edit(owner, card, 100)
    for invalid in (
        {"action": "unknown"},
        {"kind": "expense"},
        {"amount": "-1"},
        {"amount": "0"},
        {"effective_date": "2023-12-31"},
        {"effective_time": "25:00"},
        {"revision": "bad"},
        {"account_id": foreign.pk},
    ):
        assert client.post(target, data | invalid).status_code in (400, 404)
    assert balances(owner) == [1500]
    assert balances(stranger) == [1000]


def test_foreign_category_and_invalid_transfer_destination_are_rejected(client, owner):
    source = account(owner)
    target = account(owner, "Кошелёк")
    stranger = create_user("other_budget_example")
    foreign = account(stranger)
    expense = post_expense(
        owner, account_id=source.pk, category_id=category(owner).pk, **entry(owner, 100)
    )
    forged = edit(owner, source, 200, category_id=category(stranger).pk)
    assert client.post(url(expense), forged).status_code == 404
    transfer = post_transfer(
        owner, source_id=source.pk, destination_id=target.pk, **entry(owner, 100)
    )
    data = edit(owner, source, 500, destination_id=source.pk)
    assert client.post(url(transfer.outgoing), data).status_code == 400
    data["destination_id"] = foreign.pk
    assert client.post(url(transfer.outgoing), data).status_code == 404
    assert balances(owner) == [800, 1100]
    assert balances(stranger) == [1000]


def test_archived_transfer_is_read_only_and_linked_rows_are_not_independent(client, owner):
    source = account(owner)
    target = account(owner, "Резерв")
    opening = source.movements.get()
    transfer = post_transfer(
        owner, source_id=source.pk, destination_id=target.pk, fee=50, **entry(owner, 950)
    )
    for row in (opening, transfer.incoming, transfer.fee):
        assert client.get(url(row)).status_code == 404
        assert client.post(url(row), delete(owner)).status_code == 404
    params = dict(revision=revision(owner), replacement_id=target.pk)
    token = preview_account_archive(owner, source.pk, **params).token
    archive_account(owner, source.pk, confirmation=token, **params)
    detail = url(transfer.outgoing)
    response = client.get(detail)
    assert response.status_code == 200 and response.context["archived"]
    assert client.post(detail, delete(owner)).status_code == 400
    data = edit(owner, source, 700, destination_id=target.pk)
    assert client.post(detail, data).status_code == 400
    assert balances(owner) == [0, 1950]


def test_purchase_returns_only_linked_funds(client, owner, allocate):
    from envelopes import funding
    from envelopes.services import EnvelopeDraft, create_envelope

    card = account(owner, opening=3000)
    env = create_envelope(
        owner,
        revision=revision(owner),
        draft=EnvelopeDraft(
            name="Продукты", envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )
    allocate(env, 500, day=DAY)
    expense = post_expense(
        owner, account_id=card.pk, envelope_id=env.pk, use_free=True, **entry(owner, 1500)
    )
    assert client.get(url(expense)).status_code == 200
    assert funding.balance(env) == 0
    assert funding.free_funds(owner.budget) == 1500
    from envelopes.lifecycle import confirm_lifecycle, preview_lifecycle

    def change(action):
        params = dict(action=action, revision=revision(owner))
        token = preview_lifecycle(owner, env.pk, **params).confirmation
        confirm_lifecycle(owner, env.pk, **params, confirmation=token)

    change("archive")
    assert client.post(url(expense), delete(owner)).status_code == 400
    assert funding.balance(env) == 0
    change("restore")
    allocate(env, 200, day=DAY)
    apply_change(client, expense, edit(owner, card, 1200))
    assert funding.balance(env) == 200
    assert funding.free_funds(owner.budget) == 1600
    apply_change(client, expense, delete(owner))
    assert funding.balance(env) == 700
    assert funding.free_funds(owner.budget) == 2300
    assert balances(owner) == [3000]


def test_mapping_requires_current_report_and_preserves_history(owner):
    from io import StringIO

    from django.core.management.base import CommandError

    from categories.models import LegacyCategoryMap

    card = account(owner)
    root = category(owner)
    purchase = entry(owner, 150)
    row = post_expense(owner, account_id=card.pk, category_id=root.pk, **purchase)
    report = StringIO()
    call_command("map_expense_categories", budget=card.budget_id, stdout=report)
    digest = report.getvalue().splitlines()[-1]
    assert not LegacyCategoryMap.objects.exists()
    with pytest.raises(CommandError):
        call_command("map_expense_categories", budget=card.budget_id, apply="stale")
    for _ in range(2):
        call_command("map_expense_categories", budget=card.budget_id, apply=digest)
    env = LegacyCategoryMap.objects.get(category=root).envelope
    assert row.expense_lines.get().category_id == root.pk
    assert not env.entries.exists()
    assert balances(owner) == [850]
    assert transaction_history(owner, DAY, DAY, purpose=f"envelope:{env.pk}").totals.spending == 150
    assert post_expense(owner, account_id=card.pk, category_id=root.pk, **purchase) == row
    with pytest.raises(ValidationError, match="выберите конверт"):
        post_expense(owner, account_id=card.pk, category_id=root.pk, **entry(owner, 150))
    from envelopes.services import EnvelopeDraft, edit_envelope

    edit_envelope(
        owner,
        env.pk,
        revision=revision(owner),
        draft=EnvelopeDraft(
            name="Еда", envelope_type=env.envelope_type, icon_id=env.icon_id, color_id=env.color_id
        ),
    )
    for name in ("Продукты", "Еда"):
        assert transaction_history(owner, DAY, DAY, search=name).totals.spending == 150
    other = create_user("other_mapping")
    LegacyCategoryMap.objects.create(category=category(other), envelope=env, reviewed_revision=0)
    with pytest.raises(CommandError, match="Cross-budget"):
        call_command("map_expense_categories", budget=other.budget.pk)


def test_correcting_a_separately_covered_purchase_restores_its_envelope(client, owner, allocate):
    from envelopes import funding
    from envelopes.models import FundingEvent
    from envelopes.services import EnvelopeDraft, create_envelope

    card = account(owner, opening=10000)
    budget = owner.budget
    vacation, groceries = [
        create_envelope(
            owner,
            revision=revision(owner),
            draft=EnvelopeDraft(name=name, envelope_type=kind, icon_id="food-cart", color_id="17"),
        )
        for name, kind in [("Отпуск", "reserve"), ("Продукты", "everyday")]
    ]
    # D406 leaves a previous assignment intact after cash drops to 10,000.
    allocate(vacation, 30000, day=DAY)
    expense = post_expense(
        owner,
        account_id=card.pk,
        envelope_id=groceries.pk,
        defer_coverage=True,
        **entry(owner, 1500),
    )
    assert funding.position(budget).gap == 21500
    assert funding.balance(groceries) == -1500
    with transaction.atomic():
        budget.revision = revision(owner) + 1
        budget.save(update_fields=["revision"])
        coverage = FundingEvent.objects.create(
            budget=budget,
            kind=FundingEvent.Kind.REALLOCATION,
            budget_revision=budget.revision,
            effective_date=DAY,
            effective_time=time(13),
        )
        coverage.entries.create(envelope=vacation, amount=-1500)
        coverage.entries.create(envelope=groceries, amount=1500)
    assert funding.balance(groceries) == 0
    assert funding.position(budget).gap == 20000
    assert balances(owner) == [8500]
    apply_change(client, expense, edit(owner, card, 1000))
    assert balances(owner) == [9000]
    assert funding.balance(groceries) == 500
    assert funding.balance(vacation) == 28500
    assert dict(coverage.entries.values_list("envelope_id", "amount")) == {
        vacation.pk: -1500,
        groceries.pk: 1500,
    }
    assert funding.position(budget).gap == 20000
    assert funding.free_funds(budget) == 0
    assert card.movements.count() == 2
    assert transaction_history(owner, DAY, DAY).totals.spending == 1000


def test_deleting_funded_purchase_ignores_legacy_account_flag(client, owner):
    from envelopes.funding import free_funds
    from envelopes.services import EnvelopeDraft, create_envelope

    card = account(owner)
    env = create_envelope(
        owner,
        revision=revision(owner),
        draft=EnvelopeDraft(
            name="Продукты", envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )
    expense = post_expense(
        owner, account_id=card.pk, envelope_id=env.pk, use_free=True, **entry(owner, 100)
    )
    type(card).objects.filter(pk=card.pk).update(include_in_budget=False)
    change = preview(client, expense, delete(owner))
    assert {item["name"]: Decimal(item["after"]) for item in change["balances"]} == {
        card.name: 1000,
        "Свободно": 1000,
    }
    apply_change(client, expense, delete(owner))
    assert free_funds(owner.budget) == 1000
    assert not env.entries.exists()


def test_income_edit_protects_allocations(client, owner, allocate):
    from envelopes.services import EnvelopeDraft, create_envelope

    card = account(owner, opening=0)
    income = post_income(owner, account_id=card.pk, **entry(owner, 1000))
    env = create_envelope(
        owner,
        revision=revision(owner),
        draft=EnvelopeDraft(
            name="Продукты", envelope_type="everyday", icon_id="food-cart", color_id="17"
        ),
    )
    allocate(env, 900, day=DAY)
    data = edit(owner, card, "899.99")
    response = client.post(url(income), data)
    assert response.status_code == 200
    result = response.json()
    assert result["receipt_funding"]["limit"] == "0.01"
    assert result["receipt_funding"]["ready"] is False
    assert (
        client.post(
            url(income), data | {"confirmation": result["confirmation"] or "invalid"}
        ).status_code
        == 400
    )
    assert balances(owner) == [1000]
    apply_change(client, income, edit(owner, card, 900))


def test_rollback_and_edit_preserve_excluded_purchase(client, owner):
    from migration_helpers import legacy_accounts

    from envelopes.funding import free_funds

    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    try:
        apps = executor.migrate([("transactions", "0005_expenseline_outside_budget")]).apps
        budget, (card,) = legacy_accounts(apps, (1000,), budget_id=owner.budget.pk)
        card.include_in_budget = False
        card.current_balance = 900
        card.save(update_fields=["include_in_budget", "current_balance"])
        budget.revision = 3
        budget.save(update_fields=["revision"])
        env = apps.get_model("envelopes", "Envelope").objects.create(
            budget=budget,
            name="Продукты",
            envelope_type="everyday",
            icon_id="food-cart",
            color_id="17",
        )
        apps.get_model("envelopes", "EnvelopeVersion").objects.create(
            envelope=env,
            created_at=timezone.now(),
            effective_date=DAY,
            budget_revision=2,
            name=env.name,
            envelope_type=env.envelope_type,
        )
        purchase = card.movements.create(
            movement_type="expense", amount=-100, effective_date=DAY, effective_time=time(10)
        )
        apps.get_model("transactions", "ExpenseLine").objects.create(
            movement=purchase, envelope=env, amount=100, outside_budget=True
        )
        with pytest.raises(IrreversibleError, match="eligibility snapshots"), transaction.atomic():
            MigrationExecutor(connection).migrate([("transactions", "0003_reconciliation")])
    finally:
        MigrationExecutor(connection).migrate(latest)
    expense = AccountMovement.objects.get(pk=purchase.pk)
    assert expense.expense_lines.get().outside_budget
    assert free_funds(owner.budget) == 900
    apply_change(client, expense, edit(owner, card, 75))
    line = expense.expense_lines.get()
    assert line.outside_budget and line.envelope_id == env.pk and line.amount == 75
    assert not line.funding_events.exists()
    assert balances(owner) == [925]
    assert free_funds(owner.budget) == 925
    call_command("verify_balances")
