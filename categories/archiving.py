from collections import Counter
from uuid import uuid4

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.db import connections
from django.db.models import Q
from django.http import Http404
from django.utils import timezone

from budgets.models import Budget
from budgets.selectors import get_budget
from shared.names import normalize_name, normalized_name

from .confirmations import (
    CategoryPreview,
    CategoryPreviewEntry,
    build_category_preview,
    category_preview_entries,
)
from .models import ExpenseCategory
from .transactions import advance_revision, catalogue_transaction, check_revision


def _branch(
    budget: Budget, category_id: int, *, lock: bool
) -> tuple[ExpenseCategory, ExpenseCategory | None, list[ExpenseCategory]]:
    if type(category_id) is not int:
        raise Http404
    categories = budget.expense_categories.all()
    parent_ids = categories.filter(pk=category_id).values("parent_id")
    rows = categories.filter(
        Q(pk=category_id) | Q(parent_id=category_id) | Q(pk__in=parent_ids)
    ).order_by("pk")
    if lock:
        rows = rows.select_for_update()
    by_id = {row.pk: row for row in rows}
    target = by_id.get(category_id)
    if target is None:
        raise Http404
    parent = by_id.get(target.parent_id)
    if target.parent_id is not None and parent is None:
        raise Http404
    children = [row for row in by_id.values() if row.parent_id == target.pk]
    return target, parent, children


def _validate_parent(
    target: ExpenseCategory, parent: ExpenseCategory | None, children: list[ExpenseCategory]
) -> None:
    if target.parent_id is not None:
        if parent is None or parent.archived_at is not None:
            raise ValidationError({"parent": "Сначала восстановите родительскую категорию."})
        if parent.parent_id is not None or children:
            raise ValidationError({"parent": "Допускаются только два уровня категорий."})


def _prepare_archive(
    budget: Budget, category_id: int, revision: int, *, lock: bool
) -> CategoryPreview:
    target, parent, children = _branch(budget, category_id, lock=lock)
    check_revision(budget, revision)
    if target.archived_at is not None:
        raise ValidationError({"category": "Категория уже в архиве."})
    _validate_parent(target, parent, children)
    affected = sorted(
        [target, *(row for row in children if row.archived_at is None)], key=lambda row: row.pk
    )
    return build_category_preview(
        budget,
        target.pk,
        "archive",
        affected,
        {row.pk: row.name for row in affected},
        retained_names=tuple(row.name for row in children if row.archived_at is not None),
    )


def _replacement_names(
    budget: Budget, affected: list[ExpenseCategory], replacements: dict[int, str] | None
) -> dict[int, str]:
    if replacements is None:
        replacements = {}
    if not isinstance(replacements, dict) or any(type(key) is not int for key in replacements):
        raise ValidationError({"replacement_names": "Некорректный список новых названий."})

    names = {row.pk: row.name for row in affected}
    extra = replacements.keys() - names.keys()
    if extra:
        owned_count = budget.expense_categories.filter(pk__in=extra).count()
        if owned_count != len(extra):
            raise Http404
        raise ValidationError(
            {"replacement_names": "Укажите названия только восстанавливаемых категорий."}
        )

    errors = {}
    for pk, value in replacements.items():
        try:
            name = normalize_name(value)
            if "\x00" in name:
                raise ValidationError("Недопустимый символ в названии.")
            if len(name) > 100:
                raise ValidationError("Не более 100 символов.")
            names[pk] = name
        except ValidationError as error:
            errors[f"names.{pk}"] = error.messages
    if errors:
        raise ValidationError(errors)
    return names


def _check_restore_names(budget: Budget, names: dict[int, str]) -> None:
    categories = budget.expense_categories.all()
    # Normalize proposed names with PostgreSQL lower, just like the partial unique index.
    # WITH ORDINALITY keeps the returned keys aligned with the proposal IDs.
    with connections[categories.db].cursor() as cursor:
        cursor.execute(
            "SELECT lower(value) FROM unnest(%s::text[]) WITH ORDINALITY "
            "AS names(value, ordinal) ORDER BY ordinal",
            [list(names.values())],
        )
        keys = [row[0] for row in cursor.fetchall()]
    active = set(
        categories.filter(archived_at__isnull=True)
        .annotate(key=normalized_name("name"))
        .filter(key__in=keys)
        .values_list("key", flat=True)
    )
    counts = Counter(keys)
    errors = {
        f"names.{pk}": "Активная категория с таким названием уже существует. Выберите другое."
        for pk, key in zip(names, keys, strict=True)
        if key in active or counts[key] > 1
    }
    if errors:
        raise ValidationError(errors)


class RestoreNameConflict(ValidationError):
    """An unsigned proposal with owned affected rows for correcting conflicting names."""

    def __init__(
        self,
        error: ValidationError,
        entries: tuple[CategoryPreviewEntry, ...],
        retained_names: tuple[str, ...],
    ) -> None:
        super().__init__(error)
        self.entries = entries
        self.retained_names = retained_names


def _prepare_restore(
    budget: Budget,
    category_id: int,
    revision: int,
    replacements: dict[int, str] | None,
    *,
    lock: bool,
) -> CategoryPreview:
    target, parent, children = _branch(budget, category_id, lock=lock)
    # Check replacement IDs against the owned branch before inspecting the revision.
    affected = sorted(
        [
            target,
            *(
                row
                for row in children
                if row.archived_at is not None and row.archive_batch == target.archive_batch
            ),
        ],
        key=lambda row: row.pk,
    )
    names = _replacement_names(budget, affected, replacements)
    check_revision(budget, revision)
    if target.archived_at is None:
        raise ValidationError({"category": "Категория уже активна."})
    _validate_parent(target, parent, children)
    affected_ids = set(names)
    retained_names = tuple(
        row.name for row in children if row.archived_at is not None and row.pk not in affected_ids
    )
    try:
        _check_restore_names(budget, names)
    except ValidationError as error:
        raise RestoreNameConflict(
            error, category_preview_entries(affected, names), retained_names
        ) from None
    return build_category_preview(
        budget, target.pk, "restore", affected, names, retained_names=retained_names
    )


def preview_category_archive(
    user: User | AnonymousUser, category_id: int, *, revision: int
) -> CategoryPreview:
    return _prepare_archive(get_budget(user), category_id, revision, lock=False)


def archive_category(
    user: User | AnonymousUser,
    category_id: int,
    *,
    revision: int,
    confirmation: str | None = None,
) -> tuple[int, ...]:
    with catalogue_transaction(user) as budget:
        preview = _prepare_archive(budget, category_id, revision, lock=True)
        preview.verify(confirmation)
        ids = tuple(entry.id for entry in preview.entries)
        timestamp = timezone.now()
        budget.expense_categories.filter(pk__in=ids).update(
            archived_at=timestamp, archive_batch=uuid4(), updated_at=timestamp
        )
        advance_revision(budget)
        return ids


def preview_category_restore(
    user: User | AnonymousUser,
    category_id: int,
    *,
    revision: int,
    replacement_names: dict[int, str] | None = None,
) -> CategoryPreview:
    return _prepare_restore(get_budget(user), category_id, revision, replacement_names, lock=False)


def restore_category(
    user: User | AnonymousUser,
    category_id: int,
    *,
    revision: int,
    replacement_names: dict[int, str] | None = None,
    confirmation: str | None = None,
) -> tuple[int, ...]:
    with catalogue_transaction(user) as budget:
        preview = _prepare_restore(budget, category_id, revision, replacement_names, lock=True)
        preview.verify(confirmation)
        ids = tuple(entry.id for entry in preview.entries)
        timestamp = timezone.now()
        names = {entry.id: entry.proposed_name for entry in preview.entries}
        rows = list(budget.expense_categories.filter(pk__in=ids).order_by("pk"))
        for row in rows:
            row.name = names[row.pk]
            row.archived_at = None
            row.archive_batch = None
            row.updated_at = timestamp
        budget.expense_categories.bulk_update(
            rows, ["name", "archived_at", "archive_batch", "updated_at"]
        )
        advance_revision(budget)
        return ids
