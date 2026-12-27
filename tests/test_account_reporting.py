from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta
from decimal import Decimal
from io import StringIO

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError, connection, connections, transaction
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.selectors import account_overview, bank_suggestions
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.models import SpendingType
from transactions.models import Transfer

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner():
    return create_user("mira_example")


def add(user, name, amount, **changes):
    return create_account(
        user,
        **{
            "name": name,
            "account_type": "debit",
            "icon_id": "home-house",
            "color_id": "01",
            "opening_date": date(2020, 1, 1),
            "opening_amount": amount,
            "creation_key": new_creation_key(),
            "revision": Budget.objects.get(owner=user).revision,
            **changes,
        },
    )


def test_empty_overview(owner):
    result = account_overview(owner)
    assert result.totals.total == result.totals.budget == Decimal("0")
    assert not result.groups
    assert bank_suggestions(owner) == ()


def test_overview_reads_all_active_cards_once_and_sums_independent_switches(owner):
    first = add(owner, "Основная", "1.01", opening_date=date(2022, 1, 1))
    older = add(owner, "Бюджет", "2.02", include_in_total=False)
    newer = add(owner, "Резерв", "3.03", include_in_budget=False)
    Account.objects.filter(pk=newer.pk).update(created_at=older.created_at)
    newest = add(owner, "Отдельная", "4.04", include_in_total=False, include_in_budget=False)
    add(owner, "Накопления", "5.05", account_type="savings")
    archived = add(owner, "Архив", 200, account_type="other")
    Account.objects.filter(pk=archived.pk).update(archived_at=timezone.now())
    add(create_user("igor_example"), "Основная", 800)
    with CaptureQueriesContext(connection) as queries:
        result = account_overview(owner)
        assert result.totals.total == Decimal("9.09")
        assert result.totals.budget == Decimal("3.03")
        assert set(result.groups) == {"debit", "savings"}
        debit = result.groups["debit"]
        assert debit.total == Decimal("10.10")
        assert result.groups["savings"].total == Decimal("5.05")
        assert debit.accounts == (first, newest, newer, older)
    selects = [q["sql"] for q in queries if 'FROM "accounts_account"' in q["sql"]]
    assert len(queries) == 2
    assert len(selects) == 1
    assert all("FOR UPDATE" not in q["sql"] for q in queries)


def test_negative_balance_reduces_both_totals(owner):
    add(owner, "Карта", 10000)
    debt = add(owner, "Овердрафт", 0)
    Account.objects.filter(pk=debt.pk).update(current_balance=-2000)
    result = account_overview(owner)
    assert result.totals.total == result.totals.budget == result.groups["debit"].total == 8000


def test_suggestions_use_current_budget_only_and_include_past_banks(owner):
    add(owner, "Карта", 0, bank_name="Банк А")
    add(owner, "Запас", 0, bank_name="Банк А")
    add(owner, "Кошелёк", 0, account_type="cash")
    row = add(owner, "Старая", 0, bank_name="Банк Б")
    Account.objects.filter(pk=row.pk).update(archived_at=timezone.now())
    add(create_user("ira_example"), "Счёт", 0, bank_name="Банк В")
    assert sorted(bank_suggestions(owner)) == ["Банк А", "Банк Б"]


@pytest.mark.parametrize("read", [account_overview, bank_suggestions])
def test_financial_reads_require_a_budget_and_active_user(owner, read):
    with pytest.raises(PermissionDenied):
        read(AnonymousUser())
    owner.is_active = False
    with pytest.raises(PermissionDenied):
        read(owner)
    owner.is_active = True
    type(owner).objects.filter(pk=owner.pk).update(is_active=False)
    with pytest.raises(PermissionDenied):
        read(owner)
    type(owner).objects.filter(pk=owner.pk).update(is_active=True)
    Budget.objects.filter(owner=owner).delete()
    with pytest.raises(PermissionDenied):
        read(owner)


def verify():
    output = StringIO()
    call_command("verify_balances", stdout=output)
    return output.getvalue().strip()


def test_verification_sees_all_budgets_and_archives_in_one_select(owner, django_assert_num_queries):
    assert verify() == "checked=0 mismatches=0"
    add(owner, "Карта", 100)
    archived = add(owner, "Архив", 0)
    Account.objects.filter(pk=archived.pk).update(archived_at=timezone.now())
    add(create_user("ira_example"), "Карта", "0.01")
    with django_assert_num_queries(1):
        assert verify() == "checked=3 mismatches=0"


def test_verification_counts_signed_movements_through_today(owner, django_assert_num_queries):
    row = add(owner, "Основной", 100)
    today = row.budget.local_date()
    row.movements.create(
        movement_type="income", effective_date=today, effective_time=time(23, 59), amount=50
    )
    debit = row.movements.create(
        movement_type="expense", effective_date=today, effective_time=time(10), amount=-160
    )
    Account.objects.filter(pk=row.pk).update(current_balance=-10)
    with pytest.raises(CommandError, match="mismatches=1"):
        verify()
    category = row.budget.expense_categories.create(
        name="Продукты", color_id="01", icon_id="home-house", spending_type=SpendingType.EVERYDAY
    )
    debit.expense_lines.create(category=category, amount=160)
    debit.expense_lines.update(amount=159)
    with pytest.raises(CommandError, match="mismatches=1"):
        verify()
    debit.expense_lines.update(amount=160)
    with django_assert_num_queries(1):
        assert verify() == "checked=1 mismatches=0"


@pytest.mark.parametrize("with_fee", [False, True])
def test_verification_checks_transfer_links_even_when_balances_match(owner, with_fee):
    sender = add(owner, "Основной", 45000)
    recipient = add(owner, "Для покупок", 8000)
    stamp = {"effective_date": date(2024, 1, 1), "effective_time": time(14, 30)}
    outgoing = sender.movements.create(movement_type="transfer_out", amount=-10000, **stamp)
    incoming = recipient.movements.create(movement_type="transfer_in", amount=10000, **stamp)
    fee = None
    if with_fee:
        fee = sender.movements.create(movement_type="transfer_fee", amount=-100, **stamp)
    Account.objects.filter(pk=sender.pk).update(current_balance=34900 if with_fee else 35000)
    Account.objects.filter(pk=recipient.pk).update(current_balance=18000)
    with pytest.raises(CommandError, match="mismatches=2"):
        verify()
    Transfer.objects.create(outgoing=outgoing, incoming=incoming, fee=fee)
    assert verify() == "checked=2 mismatches=0"

    changed = fee if with_fee else incoming
    AccountMovement.objects.filter(pk=changed.pk).update(effective_time=time(15))
    with pytest.raises(CommandError, match="mismatches=2"):
        verify()


@pytest.mark.parametrize("when", ["before_opening", "tomorrow"])
def test_verification_rejects_misdated_activity_even_when_balance_matches(owner, when):
    row = add(owner, "Основной", 100)
    day = (
        date(2019, 12, 31)
        if when == "before_opening"
        else row.budget.local_date() + timedelta(days=1)
    )
    row.movements.create(
        movement_type="income", effective_date=day, effective_time=time(12), amount=5
    )
    Account.objects.filter(pk=row.pk).update(current_balance=105)
    with pytest.raises(CommandError, match="mismatches=1"):
        verify()


def test_verification_reports_only_counts_and_never_repairs(owner, django_assert_num_queries):
    row = add(owner, "Частные данные", "1234.56")
    archived = add(owner, "Архив", 0)
    Account.objects.filter(pk=row.pk).update(current_balance=5678)
    Account.objects.filter(pk=archived.pk).update(archived_at=timezone.now())
    archived.movements.all().delete()
    output = StringIO()
    with django_assert_num_queries(1), pytest.raises(CommandError) as error:
        call_command("verify_balances", stdout=output, stderr=output)
    report = output.getvalue() + str(error.value)
    assert "checked=2 mismatches=2" in report
    for private in [owner.username, row.name, "1234", "5678", archived.name]:
        assert private not in report
    row.refresh_from_db()
    assert row.current_balance == 5678
    assert not archived.movements.exists()


def test_verification_database_error_does_not_expose_details():
    def interrupt(execute, sql, params, many, context):
        raise OperationalError("private database details")

    with connection.execute_wrapper(interrupt), pytest.raises(CommandError) as error:
        verify()
    assert "private database details" not in str(error.value)


def test_verification_checks_opening_day_in_each_budget_zone(owner):
    west = create_user("igor_example")
    east_row = add(owner, "Карта", 100)
    west_row = add(west, "Карта", 100)
    # These zones are a full day apart, so the same date is tomorrow for the west.
    Budget.objects.filter(owner=owner).update(timezone="Pacific/Kiritimati")
    Budget.objects.filter(owner=west).update(timezone="Pacific/Honolulu")
    today = Budget.objects.get(owner=owner).local_date()
    AccountMovement.objects.filter(account__in=[east_row, west_row]).update(effective_date=today)
    with pytest.raises(CommandError, match="checked=2 mismatches=1"):
        verify()


def test_verification_reads_one_committed_snapshot_during_balance_change(owner):
    row = add(owner, "Счёт", 10)

    def inspect():
        try:
            return verify()
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=1) as pool:
        with transaction.atomic():
            AccountMovement.objects.filter(account=row).update(amount=11)
            assert pool.submit(inspect).result(timeout=10) == "checked=1 mismatches=0"
            Account.objects.filter(pk=row.pk).update(current_balance=11)
    assert verify() == "checked=1 mismatches=0"
