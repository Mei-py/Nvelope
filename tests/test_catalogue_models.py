from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connections, transaction
from django.db.models import ProtectedError
from django.utils.timezone import is_aware, now

from access.services import create_user
from categories.models import ExpenseCategory, IncomeSource, SpendingType


@pytest.fixture
def budget(db):
    return create_user("catalogue_example").budget


def root(budget, **overrides):
    return ExpenseCategory(
        **(
            {
                "budget": budget,
                "name": "Питание",
                "icon_id": "home-house",
                "color_id": "01",
                "spending_type": SpendingType.EVERYDAY,
            }
            | overrides
        )
    )


def child(parent, **overrides):
    return ExpenseCategory(
        **(
            {
                "budget": parent.budget,
                "parent": parent,
                "name": "Продукты",
                "icon_id": "finance-card",
            }
            | overrides
        )
    )


def source(budget, **overrides):
    return IncomeSource(
        **(
            {
                "budget": budget,
                "name": "Зарплата",
                "icon_id": "finance-wallet",
                "color_id": "01",
            }
            | overrides
        )
    )


def test_empty_catalogues_and_branch_inheritance(budget):
    # Settings / D248-D249: the parent supplies color and spending type only.
    assert not budget.expense_categories.exists()
    assert not budget.income_sources.exists()
    assert not admin.site.is_registered(ExpenseCategory)
    assert not admin.site.is_registered(IncomeSource)
    assert set(SpendingType.values) == {"required", "everyday", "discretionary"}
    parent = root(budget)
    parent.save()
    item = child(parent)
    item.save()
    source(budget, name="  МоЯ   Зарплата ").save()
    item = budget.expense_categories.get(parent=parent)
    assert item.color_id is None and item.spending_type is None
    assert item.icon_id != parent.icon_id
    assert item.effective_color_id == parent.color_id == "01"
    assert item.effective_spending_type == SpendingType.EVERYDAY
    parent.color_id = "18"
    parent.spending_type = SpendingType.REQUIRED
    parent.save()
    item.refresh_from_db()
    assert item.effective_color_id == "18"
    assert item.effective_spending_type == SpendingType.REQUIRED
    saved_income = budget.income_sources.get()
    assert saved_income.name == "МоЯ Зарплата"
    assert saved_income.color_id == "01"
    for row in (item, parent, saved_income):
        assert is_aware(row.created_at)
        assert is_aware(row.updated_at)
    with pytest.raises(ProtectedError):
        parent.delete()
    with pytest.raises(ProtectedError):
        budget.delete()


def test_category_parent_validation_and_archive_invariants(budget):
    parent = root(budget)
    parent.save()
    item = child(parent)
    item.save()
    other = create_user("another_catalogue_example").budget
    for invalid in (
        child(item),
        child(parent, budget=other),
        child(parent, color_id="02"),
        child(parent, spending_type=SpendingType.REQUIRED),
        child(parent, archive_batch=uuid4()),
        root(budget, name="Нет цвета", color_id=None),
        root(budget, name="Нет типа", spending_type=None),
    ):
        with pytest.raises(ValidationError):
            invalid.save()

    parent.parent = parent
    with pytest.raises(ValidationError):
        parent.save()
    parent.refresh_from_db()
    timestamp = now()
    batch = uuid4()
    item.archived_at = timestamp
    item.archive_batch = batch
    item.save()
    parent.archived_at = timestamp
    parent.archive_batch = batch
    parent.save()
    with pytest.raises(ValidationError):
        child(parent, name="Новый ребёнок").save()
    assert budget.expense_categories.count() == 2


@pytest.mark.parametrize(
    "changes",
    [
        {"name": ""},
        {"name": "Я\nБ"},
        {"name": "Я" * 101},
        {"icon_id": "unknown-example"},
        {"color_id": "99"},
    ],
)
def test_models_validate_shared_names_and_style_catalogues(budget, changes):
    for row in (root(budget, **changes), source(budget, **changes)):
        with pytest.raises(ValidationError):
            row.save()
    assert not budget.expense_categories.exists()
    assert not budget.income_sources.exists()


@pytest.mark.parametrize(
    "changes",
    [
        {"color_id": None},
        {"spending_type": None},
        {"spending_type": "unknown"},
        {"color_id": "１"},
        {"archived_at": now()},
        {"archive_batch": uuid4()},
        {"name": "  "},
        {"name": "Две  карты"},
        {"name": "Две\u00a0карты"},
        {"icon_id": ""},
        {"icon_id": "A"},
    ],
)
def test_category_database_constraints(budget, changes):
    parent = root(budget)
    parent.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        ExpenseCategory.objects.filter(pk=parent.pk).update(**changes)


def test_child_database_constraints_disallow_local_style_and_self_parent(budget):
    parent = root(budget)
    parent.save()
    item = child(parent)
    item.save()
    for changes in (
        {"color_id": "01"},
        {"spending_type": SpendingType.REQUIRED},
        {"parent_id": None},
        {"parent_id": item.pk},
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            ExpenseCategory.objects.filter(pk=item.pk).update(**changes)


@pytest.mark.parametrize(
    "changes",
    [
        {"name": ""},
        {"name": "Два  слова"},
        {"name": "Два\u00a0слова"},
        {"name": "Без источника"},
        {"name": "БеЗ ИСТОЧНИКА"},
        {"icon_id": ""},
        {"icon_id": "А"},
        {"color_id": "1"},
        {"color_id": "０１"},
        {"color_id": None},
    ],
)
def test_income_source_database_constraints(budget, changes):
    income = source(budget)
    income.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        IncomeSource.objects.filter(pk=income.pk).update(**changes)


@pytest.mark.parametrize("name", ["без источника", "  БЕЗ   ИСТОЧНИКА ", "Без\tисточника"])
def test_reserved_income_source_after_normalization(budget, name):
    with pytest.raises(ValidationError):
        source(budget, name=name).save()


def test_active_category_names_span_levels_and_respect_budget_and_archive(budget):
    # Settings / D247 and D270: one active name space per budget across levels.
    parent = root(budget, name="  МоЯ   Ёлка ")
    parent.save()
    other_parent = root(budget, name="Другой раздел")
    other_parent.save()
    for duplicate in (
        root(budget, name="моя ёЛКА"),
        child(parent, name="моя ёЛКА"),
        child(other_parent, name="моя ёЛКА"),
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            duplicate.save()
    leaf = child(parent, name="моя елка")
    leaf.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        child(other_parent, name="МОЯ ЕЛКА").save()
    other_budget = create_user("other_category_example").budget
    root(other_budget, name="моя ёлка").save()
    source(budget, name=parent.name).save()
    leaf.archived_at = now()
    leaf.archive_batch = uuid4()
    leaf.save()
    replacement = child(other_parent, name="МОЯ ЕЛКА")
    replacement.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        ExpenseCategory.objects.filter(pk=leaf.pk).update(archived_at=None, archive_batch=None)
    parent.refresh_from_db()
    assert parent.name == "МоЯ Ёлка"
    assert budget.expense_categories.filter(archived_at__isnull=True).count() == 3


def test_active_income_names_respect_budget_category_and_archive(budget):
    # Settings / D254: separate namespace, reserved labels, Cyrillic case pairing.
    first = source(budget, name="  МоЯ   Ёлка ")
    first.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        source(budget, name="моя ёЛКА").save()
    source(budget, name="моя елка").save()
    other_budget = create_user("other_source_example").budget
    source(other_budget, name="моя ёлка").save()
    root(budget, name=first.name).save()
    first.archived_at = now()
    first.save()
    source(budget, name="МОЯ ЁЛКА").save()
    with pytest.raises(IntegrityError), transaction.atomic():
        IncomeSource.objects.filter(pk=first.pk).update(archived_at=None)
    assert budget.income_sources.filter(archived_at__isnull=True).count() == 2


@pytest.mark.django_db(transaction=True)
def test_catalogue_missing_foreign_keys_fail_on_commit():
    budget = create_user("catalogue_fk_example").budget
    parent = root(budget)
    parent.save()
    item = child(parent)
    item.save()
    income = source(budget)
    income.save()
    for row, changes in (
        (parent, {"budget_id": -1}),
        (income, {"budget_id": -1}),
        (item, {"parent_id": -1}),
    ):
        with pytest.raises(IntegrityError) as error, transaction.atomic():
            type(row).objects.filter(pk=row.pk).update(**changes)
        assert error.value.__cause__.sqlstate == "23503"
    with connections["default"].cursor() as cursor:
        with pytest.raises(IntegrityError) as error, transaction.atomic():
            cursor.execute("DELETE FROM categories_expensecategory WHERE id = %s", [parent.pk])
        assert error.value.__cause__.sqlstate == "23503"


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("catalogue", ["category", "source"])
def test_concurrent_active_name_inserts_have_one_winner(catalogue):
    budget = create_user("catalogue_race_example").budget
    if catalogue == "category":
        parent = root(budget)
        parent.save()
        rows = [root(budget, name="Ёлка"), child(parent, name="ёЛКА")]
    else:
        rows = [source(budget, name="Ёлка"), source(budget, name="ёЛКА")]
    barrier = Barrier(2)

    def insert(row):
        try:
            with transaction.atomic():
                barrier.wait(timeout=10)
                row.save()
            return True
        except IntegrityError as error:
            assert error.__cause__.sqlstate == "23505"
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(insert, rows, timeout=20)) == [False, True]
    assert type(rows[0]).objects.filter(budget=budget, name__in=["Ёлка", "ёЛКА"]).count() == 1
