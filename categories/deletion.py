from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.http import Http404

from budgets.models import Budget
from budgets.selectors import get_budget

from .confirmations import CategoryPreview, build_category_preview
from .models import ExpenseCategory
from .transactions import advance_revision, catalogue_transaction, check_revision


def _prepare_delete(
    budget: Budget, category_id: int, revision: int, *, lock: bool
) -> tuple[ExpenseCategory, CategoryPreview]:
    if type(category_id) is not int:
        raise Http404
    categories = budget.expense_categories.all()
    if lock:
        categories = categories.select_for_update()
    try:
        target = categories.get(pk=category_id)
    except ExpenseCategory.DoesNotExist:
        raise Http404 from None
    check_revision(budget, revision)
    # Include archived children. A malformed foreign reference must also prevent deletion.
    if target.children.exists():
        raise ValidationError(
            {"category": "Категорию с активными или архивными подкатегориями удалить нельзя."}
        )
    if target.expense_lines.exists():
        raise ValidationError({"category": "Категорию с расходами удалить нельзя."})
    if target.effective_envelope_id is not None:
        raise ValidationError({"category": "Сначала снимите привязку категории к конверту."})
    preview = build_category_preview(
        budget, target.pk, "delete", [target], {target.pk: target.name}
    )
    return target, preview


def preview_category_delete(
    user: User | AnonymousUser, category_id: int, *, revision: int
) -> CategoryPreview:
    _, preview = _prepare_delete(get_budget(user), category_id, revision, lock=False)
    return preview


def delete_category(
    user: User | AnonymousUser,
    category_id: int,
    *,
    revision: int,
    confirmation: str | None = None,
) -> int:
    with catalogue_transaction(user) as budget:
        target, preview = _prepare_delete(budget, category_id, revision, lock=True)
        preview.verify(confirmation)
        try:
            deleted, _ = target.delete()
        except ProtectedError:
            raise ValidationError(
                {"category": "Категория используется. Удаление невозможно."}
            ) from None
        if deleted != 1:
            raise ValidationError({"category": "Категория связана с другими записями."})
        advance_revision(budget)
        return category_id
