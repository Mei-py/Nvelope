from collections.abc import Iterator
from contextlib import contextmanager

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction

from budgets.models import Budget

_NAME_CONFLICTS = {
    "category_unique_active_name": "Активная категория с таким названием уже существует.",
    "source_unique_active_name": "Активный источник с таким названием уже существует.",
}


@contextmanager
def catalogue_transaction(user: User | AnonymousUser) -> Iterator[Budget]:
    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied
    try:
        with transaction.atomic(durable=True):
            try:
                budget = Budget.objects.select_for_update(of=("self",)).get(
                    owner_id=user.pk, owner__is_active=True
                )
            except Budget.DoesNotExist:
                raise PermissionDenied from None
            yield budget
    except IntegrityError as error:
        diag = getattr(error.__cause__, "diag", None)
        message = _NAME_CONFLICTS.get(getattr(diag, "constraint_name", None))
        if message is None:
            raise
        raise ValidationError({"name": message}) from None


def check_revision(budget: Budget, revision: int) -> None:
    if type(revision) is not int or budget.revision != revision:
        raise ValidationError({"revision": "Бюджет изменился. Обновите данные."})


def advance_revision(budget: Budget) -> None:
    budget.revision += 1
    budget.save(update_fields=["revision"])
