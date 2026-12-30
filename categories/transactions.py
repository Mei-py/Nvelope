from contextlib import AbstractContextManager

from django.contrib.auth.models import AnonymousUser, User

from budgets.models import Budget
from budgets.transactions import advance_revision, budget_transaction, check_revision

__all__ = ["advance_revision", "catalogue_transaction", "check_revision"]

_NAME_CONFLICTS = {
    "category_unique_active_name": ("name", "Активная категория с таким названием уже существует."),
    "source_unique_active_name": ("name", "Активный источник с таким названием уже существует."),
}


def catalogue_transaction(user: User | AnonymousUser) -> AbstractContextManager[Budget]:
    return budget_transaction(user, conflicts=_NAME_CONFLICTS)
