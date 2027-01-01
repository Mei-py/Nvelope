from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from test_transaction_corrections import account, category, entry

from access.models import UserPreferences
from access.services import create_user
from accounts.models import AccountMovement
from budgets.models import Budget
from envelopes.models import Envelope, PaymentOccurrence, PaymentSchedule
from envelopes.payments import (
    autofill,
    cancel_payment,
    coverage,
    create_payment,
    edit_payment,
    link_payment,
    occurrences,
    period_end,
)
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.models import ExpenseLine
from transactions.services import post_expense

pytestmark = pytest.mark.django_db

JAN = date(2026, 1, 31)
FEB = date(2026, 2, 28)
MAR = date(2026, 3, 31)
APR = date(2026, 4, 30)


@pytest.fixture
def budget():
    return Budget.objects.get(owner=create_user("bill_example"))


def envelope(budget, name):
    return Envelope.objects.create(
        budget=budget, name=name, envelope_type="required", icon_id="health-cross", color_id="51"
    )


def test_period_bounds_and_preferences(budget):
    day = date(2026, 3, 10)
    assert period_end(day, "days30") == date(2026, 4, 8)
    assert period_end(day, "month") == MAR
    assert period_end(day, "next_month") == APR
    assert period_end(day, "custom", day) == day
    assert UserPreferences.objects.get_or_create(user=budget.owner)[0].funding_period == "days30"
    for custom in (None, JAN, date.max):
        with pytest.raises(ValidationError):
            period_end(day, "custom", custom)


def test_late_month_backfill_overrides_and_cutoff(budget):
    first = create_payment(budget, None, "Квартплата", 7000, JAN, "monthly")
    assert PaymentOccurrence.objects.count() == 1
    assert occurrences(budget, MAR, materialize=False) == [first]
    assert PaymentOccurrence.objects.count() == 1
    items = occurrences(budget, MAR)
    assert [o.due_date for o in items] == [JAN, FEB, MAR]
    assert [o.pk for o in occurrences(budget, MAR)] == [o.pk for o in items]
    edit_payment(budget, items[2].pk, amount=6000, name="Скидка")
    edit_payment(budget, items[1].pk, amount=8000, name="Жильё", series=True)
    assert [(o.name, o.amount) for o in occurrences(budget, APR)] == [
        ("Квартплата", 7000),
        ("Жильё", 8000),
        ("Скидка", 6000),
        ("Жильё", 8000),
    ]
    cancel_payment(budget, items[1].pk)
    assert [o.due_date for o in occurrences(budget, APR)] == [JAN, MAR, APR]
    cancel_payment(budget, items[2].pk, series=True)
    assert occurrences(budget, date(2027, 1, 1)) == [first]
    assert PaymentOccurrence.objects.count() == 4


def test_repetition_and_date_revisions_keep_stable_ids(budget):
    first = create_payment(budget, None, "Услуга", 100, JAN)
    assert occurrences(budget, APR) == [first]
    edit_payment(budget, first.pk, frequency="monthly")
    items = occurrences(budget, APR)
    edit_payment(budget, items[2].pk, due_date=date(2026, 4, 4))
    edit_payment(budget, items[1].pk, due_date=date(2026, 2, 25), series=True)
    assert [o.due_date for o in occurrences(budget, APR)] == [
        JAN,
        date(2026, 2, 25),
        date(2026, 4, 4),
        date(2026, 4, 25),
    ]
    cancel_payment(budget, items[3].pk)
    edit_payment(budget, items[1].pk, frequency="once")
    assert occurrences(budget, APR) == items[:2]
    edit_payment(budget, items[1].pk, frequency="monthly")
    assert occurrences(budget, APR) == items[:3]


def test_daily_shortfall_and_fixed_contributions(budget):
    a = envelope(budget, "ЖКХ").pk
    b = envelope(budget, "Страховка").pk
    create_payment(budget, a, "Старый долг", 3000, JAN)
    create_payment(budget, a, "Интернет", 800, FEB)
    create_payment(budget, a, "Электричество", 1200, MAR)
    create_payment(budget, b, "Страховка", 2800, MAR)
    create_payment(budget, None, "Не привязан", 900, JAN)
    create_payment(budget, a, "Апрель", 7000, APR)
    rows = coverage(budget, APR, {a: Decimal(4500)})
    assert autofill(rows, Decimal(1900)) == {a: Decimal("287.88"), b: Decimal("1612.12")}
    assert autofill(rows, Decimal(12000)) == {a: 7500, b: 2800}
    assert autofill(rows, Decimal(1900), {a: Decimal(0)}) == {a: 0, b: 1900}
    assert autofill(rows, Decimal(1900), {a: Decimal(500)}) == {a: 500, b: 1400}


def test_tied_coverage_within_one_envelope_and_negative_balance(budget):
    pk = envelope(budget, "Дом").pk
    for name in ("А", "Б", "В"):
        create_payment(budget, pk, name, 1, JAN)
    rows = coverage(budget, JAN, {pk: Decimal("1.00")})
    assert [x.covered for x in rows] == [Decimal("0.34"), Decimal("0.33"), Decimal("0.33")]
    assert sum(x.shortfall for x in coverage(budget, JAN, {pk: Decimal(-10)})) == 3


def test_ownership_revision_and_atomic_rollback(budget):
    foreign = Budget.objects.get(owner=create_user("bill_other"))
    pk = envelope(foreign, "Дом").pk
    with pytest.raises(ValidationError):
        create_payment(budget, pk, "Тест", 30, JAN)
    with pytest.raises(ValidationError):
        create_payment(budget, None, "Тест", Decimal("0.011"), JAN)
    assert not PaymentSchedule.objects.exists()
    stale = Budget.objects.get(pk=budget.pk)
    item = create_payment(budget, None, "Тест", 30, JAN)
    with pytest.raises(ValidationError):
        edit_payment(stale, item.pk, amount=10)
    with pytest.raises(ValidationError):
        cancel_payment(foreign, item.pk)
    with pytest.raises(ValidationError):
        link_payment(budget, item.schedule_id, pk)
    assert occurrences(foreign, MAR) == []
    other = create_payment(foreign, pk, "Тест", 40, JAN)
    with pytest.raises(IntegrityError), transaction.atomic():
        PaymentOccurrence.objects.filter(pk=item.pk).update(version_id=other.version_id)


@pytest.mark.django_db(transaction=True)
def test_series_edits_preserve_paid_bills_and_cancel_only_the_unpaid_remainder(budget, allocate):
    user = budget.owner
    card = account(user)
    home = create_envelope(
        user,
        revision=1,
        draft=EnvelopeDraft(
            name="Дом", envelope_type="required", icon_id="home-house", color_id="17"
        ),
    )
    allocate(home, 500)
    budget.refresh_from_db()
    first = create_payment(budget, home.pk, "Страховка", 100, JAN, "monthly")
    _, partial, paid, future = occurrences(budget, APR)
    for bill, amount, decision in [(partial, 60, "later"), (paid, 100, "")]:
        post_expense(
            user,
            account_id=card.pk,
            envelope_id=home.pk,
            occurrence_id=bill.pk,
            remainder=decision,
            **entry(user, amount),
        )
    budget.refresh_from_db()
    foreign = Budget.objects.get(owner=create_user("foreign_bills_owner"))
    other = create_payment(foreign, None, "Ошибка", 200, JAN)
    line = ExpenseLine.objects.get(occurrence=paid)
    ExpenseLine.objects.filter(pk=line.pk).update(occurrence=other)
    assert other.paid == 0
    assert occurrences(foreign, JAN)[0].paid == 0
    ExpenseLine.objects.filter(pk=line.pk).update(occurrence=paid)
    edit_payment(budget, first.pk, series=True, name="Квартира", amount=130)
    items = occurrences(budget, APR)
    assert [(row.name, row.amount, row.paid, row.outstanding) for row in items] == [
        ("Квартира", 130, 0, 130),
        ("Страховка", 100, 60, 40),
        ("Страховка", 100, 100, 0),
        ("Квартира", 130, 0, 130),
    ]
    cancel_payment(budget, partial.pk, series=True)
    partial.refresh_from_db()
    future.refresh_from_db()
    assert partial.closed_for_less and partial.outstanding == 0 and partial.paid == 60
    assert future.cancelled and occurrences(budget, APR) == [first, partial, paid]
    edit_payment(budget, first.pk, frequency="once")
    edit_payment(budget, first.pk, frequency="monthly")
    paid.refresh_from_db()
    assert paid.amount == paid.paid == 100
    assert occurrences(budget, APR) == [first, partial, paid]
    with pytest.raises(IrreversibleError):
        MigrationExecutor(connection).migrate([("transactions", "0006_financial_journal")])


@pytest.mark.django_db(transaction=True)
def test_upgrade_preserves_cash_and_preferences_without_guessing_links(budget):
    user = budget.owner
    card = account(user)
    post_expense(user, account_id=card.pk, category_id=category(user).pk, **entry(user, 75))
    UserPreferences.objects.update_or_create(user=user, defaults={"theme": "dark"})
    before = list(AccountMovement.objects.order_by("pk").values())
    latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
    try:
        MigrationExecutor(connection).migrate(
            [
                ("access", "0002_userpreferences"),
                ("transactions", "0006_financial_journal"),
                ("envelopes", "0005_journal_sources"),
            ]
        )
        MigrationExecutor(connection).migrate(latest)
        assert list(AccountMovement.objects.order_by("pk").values()) == before
        assert ExpenseLine.objects.get().occurrence_id is None
        assert not PaymentSchedule.objects.exists()
        prefs = UserPreferences.objects.get(user=user)
        assert prefs.theme == "dark" and prefs.funding_period == "days30"
        budget.refresh_from_db()
        create_payment(budget, None, "Проверка", 1, JAN)
        with pytest.raises(IrreversibleError):
            MigrationExecutor(connection).migrate([("envelopes", "0005_journal_sources")])
    finally:
        MigrationExecutor(connection).migrate(latest)
