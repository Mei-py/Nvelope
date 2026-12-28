from datetime import date, time, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404

from access.services import create_user
from accounts.lifecycle import archive_account, preview_account_archive
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from transactions.history import transaction_history
from transactions.models import ExpenseLine, Transfer
from transactions.reconciliation import post_reconciliation
from transactions.services import post_expense, post_income
from transactions.transfers import post_transfer

pytestmark = pytest.mark.django_db(transaction=True)
START = date(2024, 4, 9)
END = date(2024, 4, 10)


@pytest.fixture
def owner():
    return create_user("history_example")


def account(user, name="Основной", opening=100):
    user.budget.refresh_from_db()
    return create_account(
        user,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=opening,
        opening_date=START - timedelta(days=1),
        creation_key=new_creation_key(),
        revision=user.budget.revision,
    )


def entry(sender, amount, day=START, at=time(10)):
    sender.budget.refresh_from_db()
    return dict(
        account_id=sender.pk,
        amount=amount,
        effective_date=day,
        effective_time=at,
        revision=sender.budget.revision,
        submission_key=uuid4(),
    )


def transfer(user, sender, recipient, fee):
    data = entry(sender, 3000, at=time(16, 20))
    data["source_id"] = data.pop("account_id")
    post_transfer(user, **data, destination_id=recipient.pk, fee=fee, comment="Запас")


def budget_totals(result):
    totals = result.totals
    return totals.income, totals.spending, totals.difference


def cash_flow(result):
    return result.totals.credits, result.totals.debits


@pytest.mark.parametrize("fee", [None, 50])
def test_daily_and_period_totals_follow_visible_operations(owner, fee):
    sender = account(owner)
    recipient = account(owner, "Копилка")
    salary = sender.budget.income_sources.create(
        name="Зарплата", icon_id="finance-card", color_id="18"
    )
    post_income(owner, **entry(sender, 8000), income_source_id=salary.pk)
    transfer(owner, sender, recipient, fee)
    for name, amount, at in [
        ("Продукты", 1500, time(18, 30)),
        ("Бытовая химия", 500, time(15, 20)),
        ("Транспорт", 500, time(9, 15)),
    ]:
        category = sender.budget.expense_categories.create(
            name=name, color_id="01", icon_id="home-house", spending_type=SpendingType.EVERYDAY
        )
        post_expense(owner, **entry(sender, amount, END, at), category_id=category.pk)

    history = transaction_history(owner, START, END)
    today, previous = history.days
    assert (today.date, previous.date) == (END, START)
    assert [(row.name, row.amount) for row in today.rows] == [
        ("Продукты", -1500),
        ("Бытовая химия", -500),
        ("Транспорт", -500),
    ]
    assert (today.rows[0].icon_id, today.rows[0].color_id) == ("home-house", "01")
    payment, income = previous.rows
    assert (income.kind, income.name, income.amount) == ("income", "Зарплата", 8000)
    assert (payment.kind, payment.id, payment.amount, payment.fee) == (
        "transfer",
        Transfer.objects.get().outgoing_id,
        3000,
        fee,
    )
    assert (payment.account_name, payment.destination, payment.comment) == (
        "Основной",
        "Копилка",
        "Запас",
    )
    cost = fee or 0
    assert (today.net, previous.net) == (-2500, 8000 - cost)
    assert budget_totals(today) == (0, 2500, -2500)
    assert budget_totals(previous) == (8000, cost, 8000 - cost)
    assert budget_totals(history) == (8000, 2500 + cost, 5500 - cost)

    for account_id in (None, sender.pk):
        expenses = transaction_history(owner, START, END, kind="expense", account_id=account_id)
        (day,) = expenses.days
        assert [row.id for row in day.rows] == [row.id for row in today.rows]
        assert budget_totals(day) == budget_totals(expenses) == (0, 2500, -2500)
    outgoing = transaction_history(owner, START, END, account_id=sender.pk)
    assert cash_flow(outgoing) == (8000, 5500 + cost)
    assert outgoing.days[1].net == 5000 - cost
    assert cash_flow(outgoing.days[1]) == (8000, 3000 + cost)
    assert outgoing.days[1].rows[0].amount == -3000
    assert budget_totals(outgoing) == budget_totals(history)
    incoming = transaction_history(owner, START, END, account_id=recipient.pk, kind="transfer")
    (received,) = incoming.days[0].rows
    assert (received.id, received.amount, received.fee) == (payment.id, 3000, fee)
    assert incoming.days[0].net == 3000
    assert cash_flow(incoming) == (3000, 0)
    assert budget_totals(incoming) == (0, 0, 0)


def test_inclusive_dates_equal_times_retries_and_query_count(owner, django_assert_max_num_queries):
    sender = account(owner)
    post_income(owner, **entry(sender, 1, START - timedelta(days=1)))
    post_income(owner, **entry(sender, 2, END + timedelta(days=1)))
    post_income(owner, **entry(sender, "1.25", START, time.min))
    for amount in range(3, 10):
        data = entry(sender, amount, END, time(23, 59))
        post_income(owner, **data)
        post_income(owner, **data)
    sender.budget.refresh_from_db()
    with django_assert_max_num_queries(6):
        history = transaction_history(owner, START, END, kind="income")
        latest, earliest = history.days
        assert [row.amount for row in latest.rows] == list(range(9, 2, -1))
        assert earliest.rows[0].name == "Доход"
        assert history.revision == sender.budget.revision
        assert budget_totals(history) == (Decimal("43.25"), 0, Decimal("43.25"))


def test_archived_sender_remains_visible_from_both_accounts(owner):
    sender = account(owner, opening=3050)
    recipient = account(owner, "Резерв")
    transfer(owner, sender, recipient, 50)
    args = dict(revision=3, replacement_id=recipient.pk)
    preview = preview_account_archive(owner, sender.pk, **args)
    archive_account(owner, sender.pk, **args, confirmation=preview.token)
    for account_id in (None, sender.pk, recipient.pk):
        history = transaction_history(owner, START, START, account_id=account_id)
        (row,) = history.days[0].rows
        assert row.archived
        assert row.account_name == sender.name


@pytest.mark.parametrize("delta", [-25, 25])
def test_adjustment_changes_only_account_cash_flow(owner, delta):
    sender = account(owner)
    post_reconciliation(
        owner,
        account_id=sender.pk,
        revision=1,
        observed_balance=100 + delta,
        adjust=True,
        submission_key=uuid4(),
    )
    history = transaction_history(
        owner, START, sender.budget.local_date(), account_id=sender.pk, kind="adjustment"
    )
    (row,) = history.days[0].rows
    assert (row.kind, row.amount) == ("adjustment", delta)
    assert history.days[0].net == delta
    assert transaction_history(owner, START, sender.budget.local_date()).days[0].net == 0
    assert cash_flow(history) == (max(delta, 0), max(-delta, 0))
    assert budget_totals(history) == (0, 0, 0)


def test_opening_is_hidden_even_with_a_same_day_expense(owner):
    own = account(owner, opening=50_000)
    day = START - timedelta(days=1)
    category = own.budget.expense_categories.create(
        name="Транспорт", color_id="01", icon_id="home-house", spending_type=SpendingType.EVERYDAY
    )
    post_expense(owner, **entry(own, 500, day), category_id=category.pk)
    for account_id in (None, own.pk):
        history = transaction_history(owner, day, day, account_id=account_id)
        (row,) = history.days[0].rows
        assert row.amount == -500
        assert budget_totals(history) == (0, 500, -500)
        if account_id:
            assert cash_flow(history) == (0, 500)
    own.refresh_from_db()
    assert own.current_balance == 49_500


def test_foreign_activity_is_hidden(owner):
    own = account(owner)
    other = create_user("history_other")
    foreign = account(other)
    post_income(other, **entry(foreign, 900))
    for account_id in (None, own.pk):
        result = transaction_history(owner, START - timedelta(days=1), END, account_id=account_id)
        assert not result.days
        assert budget_totals(result) == (0, 0, 0)
    with pytest.raises(Http404):
        transaction_history(owner, START, END, account_id=foreign.pk)
    with pytest.raises(PermissionDenied):
        transaction_history(AnonymousUser(), START, END)
    owner.is_active = False
    owner.save(update_fields=["is_active"])
    with pytest.raises(PermissionDenied):
        transaction_history(owner, START, END)


def test_rejects_reversed_period_and_unsupported_type(owner):
    with pytest.raises(ValidationError):
        transaction_history(owner, END, START)
    with pytest.raises(ValidationError):
        transaction_history(owner, START, END, kind="fee")


def test_retry_returns_rows_and_totals_from_the_same_revision(owner, monkeypatch):
    from transactions import history

    sender = account(owner)
    original = history._history

    def commit_income(*args):
        result = original(*args)
        monkeypatch.setattr(history, "_history", original)
        post_income(owner, **entry(sender, 175))
        return result

    monkeypatch.setattr(history, "_history", commit_income)
    result = transaction_history(owner, START, END)
    assert result.revision == 2
    (day,) = result.days
    (row,) = day.rows
    assert row.amount == 175
    assert budget_totals(day) == budget_totals(result) == (175, 0, 175)


def test_retry_includes_new_transfer_and_one_kopeck_fee_once(owner, monkeypatch):
    from transactions import history

    sender = account(owner, opening=4000)
    recipient = account(owner, "Резерв")
    fee = Decimal("0.01")
    original = history._history

    def commit_transfer(*args):
        result = original(*args)
        monkeypatch.setattr(history, "_history", original)
        transfer(owner, sender, recipient, fee)
        return result

    monkeypatch.setattr(history, "_history", commit_transfer)
    result = transaction_history(owner, START, END, account_id=sender.pk)
    assert result.revision == 3
    (day,) = result.days
    (row,) = day.rows
    assert (row.kind, row.amount, row.fee) == ("transfer", -3000, fee)
    assert budget_totals(day) == budget_totals(result) == (0, fee, -fee)
    assert cash_flow(day) == cash_flow(result) == (0, Decimal("3000.01"))


def test_foreign_category_link_cannot_expose_another_budget(owner, client):
    sender = account(owner)
    other = create_user("history_other")
    details = dict(color_id="01", icon_id="home-house", spending_type=SpendingType.EVERYDAY)
    category = sender.budget.expense_categories.create(name="Продукты", **details)
    foreign = other.budget.expense_categories.create(name="Чужая категория", **details)
    post_expense(owner, **entry(sender, 25), category_id=category.pk)
    # Simulate a damaged link that bypassed the posting service.
    ExpenseLine.objects.filter(category=category).update(category=foreign)

    result = transaction_history(owner, START, END)
    assert not result.days
    assert budget_totals(result) == (0, 0, 0)
    client.force_login(owner)
    home = client.get("/", {"month": "2024-04"}).context["home"]
    assert not home["recent"]
    assert home["spending"] == 0


def category_for(user, name, parent=None):
    defaults = {} if parent else {"color_id": "01", "spending_type": SpendingType.EVERYDAY}
    return user.budget.expense_categories.create(
        name=name, icon_id="home-house", parent=parent, **defaults
    )


def test_search_category_tree_and_shared_selector(owner):
    card = account(owner, "Таксометр", opening=2000)
    transport = category_for(owner, "Транспорт")
    taxi = category_for(owner, "Такси", transport)
    metro = category_for(owner, "Метро", transport)
    groceries = category_for(owner, "Продукты")
    source = owner.budget.income_sources.create(name="Такси", icon_id="finance-card", color_id="18")
    for category, amount in [(transport, 100), (taxi, 500), (metro, 200), (groceries, 300)]:
        post_expense(owner, **entry(card, amount), category_id=category.pk)
    post_income(owner, **entry(card, 70), income_source_id=source.pk)
    post_income(owner, **entry(card, 40), comment="Возврат за такси")

    def totals(**filters):
        result = transaction_history(owner, START, END, **filters)
        (day,) = result.days
        assert budget_totals(result) == budget_totals(day)
        return len(day.rows), result.totals.income, result.totals.spending

    assert totals(search="  тАкС  ") == (3, 110, 500)
    assert totals(search="анСп") == totals(category_id=transport.pk) == (3, 0, 800)
    assert totals(category_id=taxi.pk) == (1, 0, 500)
    assert totals(source_id=source.pk) == (1, 70, 0)
    assert totals(kind="expense", source_id=source.pk) == (4, 0, 1100)
    assert totals(kind="income", category_id=taxi.pk) == (2, 110, 0)
    assert totals(
        kind="expense",
        account_id=card.pk,
        search="ТР",
        category_id=transport.pk,
        min_amount="200.00",
        max_amount=500,
    ) == (2, 0, 700)
    assert not transaction_history(owner, START, END, search="сометр").days
    with pytest.raises(ValidationError):
        transaction_history(owner, START, END, category_id=taxi.pk, source_id=source.pk)


def test_amount_bounds_match_transfer_principal_and_outgoing_comment(owner):
    sender = account(owner, opening=4000)
    recipient = account(owner, "Копилка")
    transfer(owner, sender, recipient, 50)
    for account_id, cost in [(None, 50), (sender.pk, 50), (recipient.pk, 0)]:
        result = transaction_history(
            owner,
            START,
            END,
            account_id=account_id,
            kind="transfer",
            search="ПАС",
            min_amount=3000,
            max_amount=3000,
            category_id=999,
        )
        assert len(result.days[0].rows) == 1
        assert budget_totals(result) == (0, cost, -cost)
    assert not transaction_history(owner, START, END, min_amount=0, max_amount="2999.99").days
    assert not transaction_history(owner, START, END, min_amount="3000.01").days


def test_invalid_amount_ranges_and_foreign_filters(owner):
    other = create_user("history_foreign")
    category = category_for(other, "Чужая")
    source = other.budget.income_sources.create(
        name="Источник", icon_id="finance-card", color_id="18"
    )
    for filters in [{"category_id": category.pk}, {"source_id": source.pk}, {"category_id": True}]:
        with pytest.raises(Http404):
            transaction_history(owner, START, END, **filters)
    for filters in [
        {"min_amount": -1},
        {"max_amount": "abc"},
        {"min_amount": 2, "max_amount": 1},
    ]:
        with pytest.raises(ValidationError):
            transaction_history(owner, START, END, **filters)


def test_paging_preserves_filtered_totals_and_order_at_equal_times(
    owner, django_assert_max_num_queries
):
    card = account(owner)
    post_income(owner, **entry(card, 100, START), comment="Премия")
    for amount in range(1, 52):
        post_income(owner, **entry(card, amount, END), comment="Премия")
    post_income(owner, **entry(card, 200, END), comment="Другое")

    def page(**filters):
        with django_assert_max_num_queries(6):
            return transaction_history(owner, START, END, search="прем", **filters)

    first = page()
    assert first.next_cursor and not first.continues_day
    (day,) = first.days
    assert [row.amount for row in day.rows] == list(range(51, 1, -1))
    assert budget_totals(day) == (1326, 0, 1326)
    assert budget_totals(first) == (1426, 0, 1426)
    second = page(cursor=first.next_cursor)
    assert second.next_cursor is None and second.continues_day
    continued, older = second.days
    assert continued.date == day.date and continued.totals == day.totals
    assert [row.amount for row in continued.rows] == [1]
    assert older.date == START and older.totals.income == 100
    assert second.totals == first.totals
    assert page(cursor=first.next_cursor) == second

    exact = page(min_amount=3)
    assert sum(len(day.rows) for day in exact.days) == 50
    assert exact.next_cursor is None
    boundary = page(min_amount=2)
    last = page(min_amount=2, cursor=boundary.next_cursor)
    assert not last.continues_day and last.next_cursor is None
    assert [row.amount for row in last.days[0].rows] == [100]

    cursor = first.next_cursor
    with pytest.raises(ValidationError):
        page(cursor="x" + cursor)
    with pytest.raises(ValidationError):
        page(cursor=cursor, min_amount=3)
    with pytest.raises(ValidationError):
        transaction_history(create_user("history_cursor"), START, END, search="прем", cursor=cursor)
    post_income(owner, **entry(card, 10, END), comment="Премия")
    with pytest.raises(ValidationError):
        page(cursor=cursor)


def test_paying_account_totals_include_fee_on_next_page(owner):
    sender = account(owner, opening=4000)
    recipient = account(owner, "Копилка")
    category = category_for(owner, "Продукты")
    transfer(owner, sender, recipient, Decimal("0.01"))
    for _ in range(50):
        post_expense(owner, **entry(sender, 1, START, time(18)), category_id=category.pk)

    first = transaction_history(owner, START, END, account_id=sender.pk)
    assert len(first.days[0].rows) == 50 and first.next_cursor
    second = transaction_history(owner, START, END, account_id=sender.pk, cursor=first.next_cursor)
    assert second.continues_day and second.next_cursor is None
    (row,) = second.days[0].rows
    assert row.kind == "transfer"
    for page in (first, second):
        assert page.days[0].totals == page.totals
        assert page.totals.spending == Decimal("50.01")
        assert page.days[0].net == Decimal("-3050.01")
        assert cash_flow(page) == (0, Decimal("3050.01"))
