from collections import defaultdict
from dataclasses import dataclass

from django.contrib.auth.models import AnonymousUser, User
from django.db.models import Exists, OuterRef, Q

from budgets.selectors import get_budget
from transactions.models import ExpenseLine

from .models import ExpenseCategory, IncomeSource


@dataclass(frozen=True)
class CategoryGroup:
    category: ExpenseCategory
    children: tuple[ExpenseCategory, ...]
    can_delete: bool


@dataclass(frozen=True)
class ArchivedIndividualCategory:
    category: ExpenseCategory
    parent: ExpenseCategory
    can_delete: bool


@dataclass(frozen=True)
class CatalogueOverview:
    category_groups: tuple[CategoryGroup, ...]
    income_sources: tuple[IncomeSource, ...]
    category_archive_count: int
    income_archive_count: int
    catalogue_revision: str
    archived_category_groups: tuple[CategoryGroup, ...]
    archived_individual_categories: tuple[ArchivedIndividualCategory, ...]
    archived_income_sources: tuple[IncomeSource, ...]


def catalogue_overview(user: User | AnonymousUser) -> CatalogueOverview:
    budget = get_budget(user)
    # Keep each list and its archive count on the same statement snapshot.
    categories = list(
        budget.expense_categories.annotate(
            can_delete=~Exists(ExpenseLine.objects.filter(category_id=OuterRef("pk")))
            & ~Exists(ExpenseCategory.objects.filter(parent_id=OuterRef("pk")))
            & Q(default_envelope__isnull=True)
            & (Q(exclude_from_parent=True) | Q(parent__default_envelope__isnull=True))
        ).order_by("created_at", "pk")
    )
    sources = list(budget.income_sources.order_by("created_at", "pk"))
    active_categories = [category for category in categories if category.archived_at is None]
    archived_categories = [category for category in categories if category.archived_at is not None]
    archived_sources = tuple(source for source in sources if source.archived_at is not None)
    roots = [category for category in active_categories if category.parent_id is None]
    active_roots = {category.pk: category for category in roots}
    archived_roots = {
        category.pk: category for category in archived_categories if category.parent_id is None
    }
    children = defaultdict(list)
    # Group only direct children of active roots already loaded from this budget.
    for category in active_categories:
        if category.parent_id in active_roots:
            children[category.parent_id].append(category)

    archived_children = defaultdict(list)
    individual = []
    for category in archived_categories:
        if category.parent_id in archived_roots:
            archived_children[category.parent_id].append(category)
        elif category.parent_id in active_roots:
            individual.append(
                ArchivedIndividualCategory(
                    category, active_roots[category.parent_id], category.can_delete
                )
            )

    return CatalogueOverview(
        category_groups=tuple(
            CategoryGroup(category, tuple(children[category.pk]), category.can_delete)
            for category in roots
        ),
        income_sources=tuple(source for source in sources if source.archived_at is None),
        category_archive_count=len(archived_categories),
        income_archive_count=len(archived_sources),
        catalogue_revision=str(budget.revision),
        archived_category_groups=tuple(
            CategoryGroup(category, tuple(archived_children[category.pk]), category.can_delete)
            for category in archived_roots.values()
        ),
        archived_individual_categories=tuple(individual),
        archived_income_sources=archived_sources,
    )
