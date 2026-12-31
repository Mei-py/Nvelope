from datetime import date, time
from decimal import Decimal
from uuid import uuid4

import pytest
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.db.models import ProtectedError
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from categories.deletion import preview_category_delete
from categories.models import ExpenseCategory, IncomeSource, SpendingType
from categories.selectors import catalogue_overview
from transactions.models import ExpenseLine, Submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def account():
    owner = create_user("cash_example")
    return create_account(
        owner,
        name="Основной",
        account_type="debit",
        icon_id="finance-card",
        color_id="01",
        opening_amount=45000,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=owner.budget.revision,
    )


def movement(account, kind, amount, **changes):
    return account.movements.create(
        movement_type=kind,
        amount=amount,
        effective_date=account.budget.local_date(),
        effective_time=time(23, 59),
        **changes,
    )


def category(budget):
    return ExpenseCategory.objects.create(
        budget=budget,
        name="Продукты",
        color_id="01",
        icon_id="home-house",
        spending_type=SpendingType.EVERYDAY,
    )


def source(budget):
    return IncomeSource.objects.create(
        budget=budget, name="Зарплата", icon_id="finance-wallet", color_id="01"
    )


def test_new_tables_are_private_and_empty(account):
    for model in (ExpenseLine, Submission):
        assert not model.objects.exists()
        assert not admin.site.is_registered(model)


def test_receipts_allow_no_source_and_retain_archived_source(account):
    salary = source(account.budget)
    receipt = movement(account, "income", "15 000,01", income_source=salary, comment="Аванс")
    anonymous = movement(account, "income", "0.01")
    receipt.refresh_from_db()
    assert receipt.amount == Decimal("15000.01")
    assert receipt.comment == "Аванс"
    assert receipt.effective_time == time(23, 59)
    assert anonymous.income_source_id is None
    with pytest.raises(ProtectedError):
        salary.delete()
    IncomeSource.objects.filter(pk=salary.pk).update(archived_at=timezone.now())
    with pytest.raises(ValidationError):
        movement(account, "income", 1, income_source=salary)
    receipt.refresh_from_db()
    receipt.comment = "Изменено"
    receipt.save()
    assert receipt.income_source_id == salary.pk


@pytest.mark.parametrize(
    ("kind", "value", "hour"),
    [
        ("opening", 1, time(10)),
        ("income", 0, time(10)),
        ("income", -1, time(10)),
        ("expense", 0, time(10)),
        ("expense", 1, time(10)),
        ("expense", -1, None),
        ("income", 1, None),
    ],
)
def test_movement_sign_and_time_enforced_by_model_and_database(account, kind, value, hour):
    row = account.movements.get()
    changes = {"movement_type": kind, "amount": value, "effective_time": hour}
    for field, new_value in changes.items():
        setattr(row, field, new_value)
    with pytest.raises(ValidationError):
        row.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        account.movements.update(**changes)


def test_source_scope_type_and_comment_constraints(account):
    other = source(create_user("other_cash_example").budget)
    with pytest.raises(ValidationError):
        movement(account, "income", 10, income_source=other)
    salary = source(account.budget)
    expense = movement(account, "expense", -1)
    for row in (expense, account.movements.get(movement_type="opening")):
        row.income_source = salary
        with pytest.raises(ValidationError):
            row.save()
        with pytest.raises(IntegrityError), transaction.atomic():
            AccountMovement.objects.filter(pk=row.pk).update(income_source=salary)
    with pytest.raises(ValidationError):
        movement(account, "expense", -1, comment="А" * 1001)
    with pytest.raises(IntegrityError), transaction.atomic():
        account.movements.update(comment="А" * 1001)


def test_one_line_per_debit_can_reference_a_subcategory(account):
    parent = category(account.budget)
    child = ExpenseCategory.objects.create(
        budget=account.budget, parent=parent, name="Фрукты", icon_id="home-house"
    )
    debit = movement(account, "expense", "-1 500,01")
    line = ExpenseLine.objects.create(movement=debit, category=child, amount="1 500,01")
    line.refresh_from_db()
    assert line.amount == -debit.amount == Decimal("1500.01")
    assert line.category.parent == parent
    with pytest.raises(IntegrityError), transaction.atomic():
        ExpenseLine.objects.create(movement=debit, category=parent, amount=line.amount)
    for protected in (debit, child):
        with pytest.raises(ProtectedError):
            protected.delete()
    ExpenseCategory.objects.filter(pk=child.pk).update(
        archived_at=timezone.now(), archive_batch=uuid4()
    )
    line.refresh_from_db()
    line.save()
    with pytest.raises(ValidationError):
        ExpenseLine.objects.create(
            movement=movement(account, "expense", -1), category=child, amount=1
        )


def test_used_subcategory_cannot_be_deleted_even_in_archive(account):
    budget = account.budget
    parent = category(budget)
    child = budget.expense_categories.create(parent=parent, name="Фрукты", icon_id="home-house")
    ExpenseLine.objects.create(movement=movement(account, "expense", -1), category=child, amount=1)
    budget.refresh_from_db()
    with pytest.raises(ValidationError, match="расходами"):
        preview_category_delete(budget.owner, child.pk, revision=budget.revision)
    batch = uuid4()
    budget.expense_categories.filter(pk=child.pk).update(
        archived_at=timezone.now(), archive_batch=batch
    )
    assert not catalogue_overview(budget.owner).archived_individual_categories[0].can_delete
    budget.expense_categories.filter(pk=parent.pk).update(
        archived_at=timezone.now(), archive_batch=batch
    )
    group = catalogue_overview(budget.owner).archived_category_groups[0]
    assert not group.can_delete and not group.children[0].can_delete


def test_debit_cannot_move_to_another_budget(account):
    owner = create_user("other_account_example")
    other = create_account(
        owner,
        name="Кошелёк",
        account_type="cash",
        icon_id="finance-wallet",
        color_id="01",
        opening_amount=0,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=owner.budget.revision,
    )
    debit = movement(account, "expense", -1)
    ExpenseLine.objects.create(movement=debit, category=category(account.budget), amount=1)
    debit.account = other
    with pytest.raises(ValidationError):
        debit.save(update_fields=["account"])
    debit.refresh_from_db()
    assert debit.account_id == account.pk


def test_line_rejects_foreign_or_archived_parent(account):
    root = category(account.budget)
    child = ExpenseCategory.objects.create(
        budget=account.budget, parent=root, name="Фрукты", icon_id="home-house"
    )
    debit = movement(account, "expense", -1)
    foreign = category(create_user("other_parent_example").budget)
    ExpenseCategory.objects.filter(pk=root.pk).update(
        archived_at=timezone.now(), archive_batch=uuid4()
    )
    for parent in (root, foreign):
        ExpenseCategory.objects.filter(pk=child.pk).update(parent=parent)
        with pytest.raises(ValidationError):
            ExpenseLine.objects.create(movement=debit, category=child, amount=1)


def test_line_requires_owned_category_and_matching_debit(account):
    root = category(account.budget)
    foreign = category(create_user("other_category_example").budget)
    opening = account.movements.get()
    income = movement(account, "income", 1)
    debit = movement(account, "expense", -1)
    for row, selected, amount in (
        (opening, root, opening.amount),
        (income, root, 1),
        (debit, foreign, 1),
        (debit, root, 2),
        (debit, root, "1.001"),
        (debit, root, 1.0),
    ):
        with pytest.raises(ValidationError):
            ExpenseLine.objects.create(movement=row, category=selected, amount=amount)
    assert not ExpenseLine.objects.exists()
    ExpenseLine.objects.create(movement=debit, category=root, amount=1)
    for invalid in (0, -1):
        with pytest.raises(IntegrityError), transaction.atomic():
            ExpenseLine.objects.update(amount=invalid)
    with connection.cursor() as cursor, pytest.raises(IntegrityError), transaction.atomic():
        cursor.execute("UPDATE transactions_expenseline SET amount = 'NaN'::numeric")


def test_submission_key_is_unique_per_budget_and_outlives_result(account):
    receipt = movement(account, "income", 1)
    data = {"action": "income", "key": uuid4(), "digest": "a" * 64, "result_id": receipt.pk}
    saved = Submission.objects.create(budget=account.budget, **data)
    assert timezone.is_aware(saved.created_at)
    with pytest.raises(IntegrityError), transaction.atomic():
        Submission.objects.create(budget=account.budget, **(data | {"action": "expense"}))
    Submission.objects.create(budget=account.budget, **(data | {"key": uuid4()}))
    Submission.objects.create(budget=create_user("other_submit_example").budget, **data)
    receipt.delete()
    saved.refresh_from_db()
    assert saved.result_id == data["result_id"]
    assert Submission.objects.count() == 3


@pytest.mark.parametrize("changes", [{"action": "opening"}, {"digest": "z" * 64}, {"result_id": 0}])
def test_submission_constraints(account, changes):
    data = {
        "budget": account.budget,
        "action": "expense",
        "key": uuid4(),
        "digest": "a" * 64,
        "result_id": 1,
    }
    with pytest.raises(ValidationError):
        Submission.objects.create(**(data | changes))
    Submission.objects.create(**data)
    with pytest.raises(IntegrityError), transaction.atomic():
        Submission.objects.update(**changes)


@pytest.mark.django_db(transaction=True)
def test_cash_migrations_preserve_the_opening_and_block_loss_of_posting_data():
    from migration_helpers import legacy_accounts

    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    previous = [("accounts", "0001_initial")]
    tables = {"transactions_expenseline", "transactions_submission"}
    try:
        old_apps = executor.migrate(previous).apps
        assert tables.isdisjoint(connection.introspection.table_names())
        _, (original,) = legacy_accounts(old_apps, (45000,))
        previous_row = original.movements.values().get()
        MigrationExecutor(connection).migrate(latest)
        assert tables.issubset(connection.introspection.table_names())
        account = Account.objects.get(pk=original.pk)
        current = account.movements.values().get()
        assert {field: current[field] for field in previous_row} == previous_row
        assert current["transaction_uuid"]
        assert current["effective_time"] is None and current["income_source_id"] is None
        assert current["comment"] == ""
        debit = movement(account, "expense", -1)
        line = ExpenseLine.objects.create(
            movement=debit, category=category(account.budget), amount=1
        )
        with pytest.raises(IrreversibleError), transaction.atomic():
            MigrationExecutor(connection).migrate([("transactions", None)])
        line.refresh_from_db()
        line.delete()
        saved = Submission.objects.create(
            budget=account.budget,
            action="expense",
            key=uuid4(),
            digest="a" * 64,
            result_id=debit.pk,
        )
        with pytest.raises(IrreversibleError), transaction.atomic():
            MigrationExecutor(connection).migrate([("transactions", None)])
        saved.refresh_from_db()
        saved.delete()
        with pytest.raises(IrreversibleError), transaction.atomic():
            MigrationExecutor(connection).migrate(previous)
        debit.refresh_from_db()
        assert debit.amount == -1
    finally:
        MigrationExecutor(connection).migrate(latest)
