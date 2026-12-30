from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.db.models import Q, Value
from django.http import Http404

from budgets.models import Budget
from shared.names import normalize_name, normalized_name

from .envelope_links import confirm_choice, set_choice
from .models import ExpenseCategory
from .transactions import advance_revision, catalogue_transaction, check_revision

_EDIT_FIELDS = {"name", "icon_id", "color_id", "spending_type"}
_INHERITED_FIELDS = {"color_id", "spending_type"}


def check_category_name(budget: Budget, name: str, *, exclude_pk: int | None = None) -> None:
    if (
        budget.expense_categories.filter(archived_at__isnull=True)
        .exclude(pk=exclude_pk)
        .alias(key=normalized_name("name"))
        .filter(key=normalized_name(Value(name)))
        .exists()
    ):
        raise ValidationError({"name": "Активная категория с таким названием уже существует."})


def _validate_text(field: str, value: str | None) -> None:
    if value is None and field in _INHERITED_FIELDS:
        return
    if not isinstance(value, str) or "\x00" in value:
        raise ValidationError({field: "Неверное текстовое значение."})


def _category_name(value: str) -> str:
    _validate_text("name", value)
    try:
        return normalize_name(value)
    except ValidationError as error:
        raise ValidationError({"name": error}) from error


def _locked_parent(budget: Budget, parent_id: int) -> ExpenseCategory:
    if type(parent_id) is not int:
        raise Http404
    try:
        return budget.expense_categories.select_for_update().get(
            pk=parent_id, archived_at__isnull=True
        )
    except ExpenseCategory.DoesNotExist:
        raise Http404 from None


def create_category(
    user: User | AnonymousUser,
    *,
    revision: int,
    name: str,
    icon_id: str,
    parent_id: int | None = None,
    color_id: str | None = None,
    spending_type: str | None = None,
    envelope_choice: str | None = None,
) -> ExpenseCategory:
    """Create an independent root or a child with inherited branch attributes."""
    with catalogue_transaction(user) as budget:
        parent = None if parent_id is None else _locked_parent(budget, parent_id)
        check_revision(budget, revision)
        if parent is not None and parent.parent_id is not None:
            raise ValidationError({"parent_id": "Допускаются только два уровня категорий."})
        name = _category_name(name)
        _validate_text("icon_id", icon_id)
        _validate_text("color_id", color_id)
        _validate_text("spending_type", spending_type)
        check_category_name(budget, name)
        category = ExpenseCategory(
            budget=budget,
            parent=parent,
            name=name,
            icon_id=icon_id,
            color_id=color_id,
            spending_type=spending_type,
        )
        if envelope_choice is not None:
            set_choice(budget, category, envelope_choice)
        category.save()
        advance_revision(budget)
        return category


def _locked_category(budget: Budget, category_id: int) -> ExpenseCategory:
    if type(category_id) is not int:
        raise Http404
    try:
        parent_id = (
            budget.expense_categories.filter(archived_at__isnull=True)
            .values_list("parent_id", flat=True)
            .get(pk=category_id)
        )
    except ExpenseCategory.DoesNotExist:
        raise Http404 from None

    # Root style and type also affect existing children, including archived ones.
    locked = {
        row.pk: row
        for row in budget.expense_categories.filter(
            Q(pk=category_id) | Q(pk=parent_id) | Q(parent_id=category_id)
        )
        .select_for_update()
        .order_by("pk")
    }
    category = locked.get(category_id)
    if category is None or category.archived_at is not None:
        raise Http404
    if parent_id is not None:
        parent = locked.get(parent_id)
        if parent is None or parent.archived_at is not None:
            raise Http404
        category.parent = parent
    return category


def edit_category(
    user: User | AnonymousUser,
    category_id: int,
    *,
    revision: int,
    envelope_choice: str | None = None,
    confirmation: str | None = None,
    **changes: str | None,
) -> ExpenseCategory:
    """Apply changes to an active category without moving its parent."""
    with catalogue_transaction(user) as budget:
        category = _locked_category(budget, category_id)
        check_revision(budget, revision)
        changed = set()
        old_id = category.effective_envelope_id
        was_excluded = category.exclude_from_parent
        if envelope_choice is not None:
            direct_id = category.default_envelope_id
            set_choice(budget, category, envelope_choice)
            if (
                category.default_envelope_id != direct_id
                or category.exclude_from_parent != was_excluded
            ):
                changed.update(("default_envelope", "exclude_from_parent"))
        for field, value in changes.items():
            if field not in _EDIT_FIELDS:
                raise ValidationError({field: "Это поле нельзя изменить."})
            if category.parent_id is not None and field in _INHERITED_FIELDS:
                raise ValidationError({field: "Это поле наследуется от родительской категории."})
            if field == "name":
                value = _category_name(value)
            else:
                _validate_text(field, value)
            if value != getattr(category, field):
                setattr(category, field, value)
                changed.add(field)

        reassign = old_id != category.effective_envelope_id and (old_id is not None or was_excluded)
        if confirmation is not None and not reassign:
            raise ValidationError({"confirmation": "Проверьте выбор конверта заново."})
        if changed:
            if "name" in changed:
                check_category_name(budget, category.name, exclude_pk=category.pk)
            if reassign:
                category.full_clean(validate_unique=False, validate_constraints=False)
                confirm_choice(budget, category, old_id, confirmation)
            category.save(update_fields=[*changed, "updated_at"])
            advance_revision(budget)
        return category
