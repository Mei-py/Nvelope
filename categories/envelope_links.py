"""Default envelopes for a two-level expense catalogue, shared by both editors."""

import json
import re
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.http import Http404
from django.utils.crypto import constant_time_compare
from django.utils.timezone import now

from budgets.models import Budget
from envelopes.models import Envelope

from .models import ExpenseCategory


class ReassignmentRequired(Exception):
    def __init__(self, preview: dict) -> None:
        self.preview = preview
        super().__init__("Подтвердите смену конверта.")


def set_choice(budget: Budget, category: ExpenseCategory, choice: str) -> None:
    """Set a draft choice under the budget lock. Empty explicitly opts out."""
    target = None
    if choice != "" and not (choice == "inherit" and category.parent_id is not None):
        if not isinstance(choice, str) or not re.fullmatch(r"[1-9][0-9]{0,18}", choice):
            raise ValidationError({"envelope_choice": "Проверьте выбор конверта."})
        try:
            target = budget.envelopes.select_for_update().get(
                pk=int(choice), archived_at__isnull=True
            )
        except Envelope.DoesNotExist:
            raise Http404 from None
    category.default_envelope = target
    category.exclude_from_parent = category.parent_id is not None and choice == ""


def _id(value: int | None) -> str | None:
    return str(value) if value is not None else None


def confirm_choice(
    budget: Budget,
    category: ExpenseCategory,
    old_id: int | None,
    confirmation: str | None,
) -> None:
    """Rebuild the signed proposal after validating the edit under the budget lock."""
    inherited, retained = [], []
    referenced = {old_id, category.effective_envelope_id}
    if category.parent_id is None:
        children = budget.expense_categories.filter(
            parent_id=category.pk, archived_at__isnull=True
        ).order_by("pk")
        for child in children:
            referenced.add(child.default_envelope_id)
            if child.default_envelope_id or child.exclude_from_parent:
                retained.append({"name": child.name, "envelope_id": _id(child.default_envelope_id)})
            else:
                inherited.append(child.name)
    referenced.discard(None)
    if budget.envelopes.filter(pk__in=referenced, archived_at__isnull=True).count() != len(
        referenced
    ):
        raise Http404
    preview = {
        "id": str(category.pk),
        "name": category.name,
        "old_id": _id(old_id),
        "new_id": _id(category.effective_envelope_id),
        "inherited": inherited,
        "retained": retained,
    }
    proposal = [
        budget.owner_id,
        budget.pk,
        budget.revision,
        category.parent_id,
        category.default_envelope_id,
        category.exclude_from_parent,
        category.icon_id,
        category.color_id,
        category.spending_type,
        preview,
    ]
    token = Signer(salt="categories.envelope-reassignment").signature(json.dumps(proposal))
    if confirmation is None:
        raise ReassignmentRequired({**preview, "confirmation": token})
    if not (
        isinstance(confirmation, str)
        and confirmation.isascii()
        and constant_time_compare(confirmation, token)
    ):
        raise ValidationError({"confirmation": "Подтвердите смену конверта заново."})


def list_links(budget: Budget, *, lock: bool = False) -> list[ExpenseCategory]:
    rows = (
        budget.expense_categories.filter(archived_at__isnull=True)
        .select_related("default_envelope", "parent__default_envelope")
        .order_by("pk")
    )
    if lock:
        rows = rows.select_for_update(of=("self",))
    result = list(rows)
    for row in result:
        if row.parent_id and (
            row.parent.budget_id != budget.pk or row.parent.archived_at is not None
        ):
            raise Http404
        if row.default_envelope_id and (
            row.default_envelope.budget_id != budget.pk
            or row.default_envelope.archived_at is not None
        ):
            raise Http404
    return result


@dataclass(frozen=True)
class _Change:
    row: ExpenseCategory
    assign: bool = False
    exclude: bool = False
    keep_id: int | None = None


@dataclass(frozen=True)
class LinkPlan:
    budget_id: int
    envelope_id: int | None
    conflicts: list[dict]
    changes: list[_Change]
    locked: bool

    @property
    def changed(self) -> bool:
        return bool(self.changes)

    def apply(self, envelope: Envelope) -> None:
        """Called only after confirming the locked plan and saving the envelope."""
        if not self.locked or envelope.pk is None:
            raise ValueError("A locked plan and saved envelope are required.")
        if (
            envelope.budget_id != self.budget_id
            or envelope.archived_at is not None
            or (self.envelope_id is not None and envelope.pk != self.envelope_id)
        ):
            raise Http404
        stamp = now()
        for change in self.changes:
            row = change.row
            row.default_envelope_id = envelope.pk if change.assign else change.keep_id
            row.exclude_from_parent = change.exclude
            row.updated_at = stamp
        ExpenseCategory.objects.filter(budget_id=self.budget_id).bulk_update(
            [change.row for change in self.changes],
            ["default_envelope", "exclude_from_parent", "updated_at"],
        )


def _selection(ids: list[int]) -> set[int]:
    if not isinstance(ids, list) or any(type(i) is not int or i <= 0 for i in ids):
        raise ValidationError({"category_ids": "Проверьте выбор категорий."})
    selected = set(ids)
    if len(selected) != len(ids):
        raise ValidationError({"category_ids": "Категория выбрана дважды."})
    return selected


def plan_links(
    budget: Budget,
    envelope: Envelope | None,
    selected_ids: list[int],
    *,
    whole_ids: list[int] | None = None,
    lock: bool = False,
) -> LinkPlan:
    """Compare the complete picker draft to active rows before changing any parent."""
    if envelope and (envelope.budget_id != budget.pk or envelope.archived_at is not None):
        raise Http404
    target_id = envelope.pk if envelope else None
    selected = _selection(selected_ids)
    whole = _selection(whole_ids if whole_ids is not None else [])
    rows = {row.pk: row for row in list_links(budget, lock=lock)}
    if not (selected | whole) <= rows.keys():
        raise Http404
    if not whole <= selected or any(rows[i].parent_id for i in whole):
        raise ValidationError({"category_ids": "Проверьте выбор родительских категорий."})

    changes, conflicts = [], []
    for row in rows.values():
        previous = row.effective_envelope_id
        linked = target_id is not None and previous == target_id
        with_parent = row.parent_id in selected
        if row.pk in selected:
            # A matching explicit child remains independent on an unchanged draft.
            if linked and row.default_envelope_id and row.parent_id not in whole:
                continue
            if linked and not row.default_envelope_id and with_parent:
                continue
            changes.append(_Change(row, assign=not with_parent))
            if row.exclude_from_parent or (previous and (not linked or row.parent_id in whole)):
                previous_envelope = row.default_envelope
                if previous and not previous_envelope:
                    previous_envelope = row.parent.default_envelope
                conflicts.append(
                    {
                        "id": row.pk,
                        "name": row.name,
                        "envelope_id": previous,
                        "envelope_name": previous_envelope.name if previous_envelope else None,
                        "action": "inherit" if with_parent else "assign",
                    }
                )
        elif linked:
            if not row.default_envelope_id and not with_parent:
                # Removing the parent's choice already detaches an inheriting child.
                continue
            # Detaching an override must not silently activate a different parent default.
            other_parent = row.parent_id and row.parent.default_envelope_id not in (None, target_id)
            changes.append(_Change(row, exclude=bool(with_parent or other_parent)))
        elif with_parent and not row.default_envelope_id and not row.exclude_from_parent:
            # Retain an unchecked child's old default when its parent is reassigned.
            changes.append(_Change(row, exclude=previous is None, keep_id=previous))
    return LinkPlan(budget.pk, target_id, conflicts, changes, lock)
