from collections.abc import Iterator, Mapping
from contextlib import contextmanager

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction

from .models import Budget


@contextmanager
def budget_transaction(
    user: User | AnonymousUser, *, conflicts: Mapping[str, tuple[str, str]]
) -> Iterator[Budget]:
    """Serialize writes per active owner and translate only known constraint violations."""
    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied
    try:
        with transaction.atomic(durable=True):
            try:
                budget = Budget.objects.select_for_update(of=("self",)).get(
                    owner_id=user.pk, owner__is_active=True, free_funds_started_at__isnull=False
                )
            except Budget.DoesNotExist:
                raise PermissionDenied from None
            yield budget
    except IntegrityError as error:
        diag = getattr(error.__cause__, "diag", None)
        conflict = conflicts.get(getattr(diag, "constraint_name", None))
        if conflict is None:
            raise
        field, message = conflict
        raise ValidationError({field: message}) from None


def check_revision(budget: Budget, revision: int) -> None:
    if type(revision) is not int or budget.revision != revision:
        raise ValidationError({"revision": "Бюджет изменился. Обновите данные."})


def advance_revision(budget: Budget) -> None:
    budget.revision += 1
    budget.save(update_fields=["revision"])
