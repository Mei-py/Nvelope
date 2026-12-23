import json
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.utils.crypto import constant_time_compare

from budgets.models import Budget

from .models import ExpenseCategory


@dataclass(frozen=True)
class CategoryPreviewEntry:
    id: int
    name: str
    proposed_name: str


@dataclass(frozen=True)
class CategoryPreview:
    entries: tuple[CategoryPreviewEntry, ...]
    revision: int
    token: str
    retained_names: tuple[str, ...] = ()

    @property
    def count(self) -> int:
        return len(self.entries)

    def verify(self, confirmation: str | None) -> None:
        if not (
            isinstance(confirmation, str)
            and confirmation.isascii()
            and constant_time_compare(self.token, confirmation)
        ):
            raise ValidationError({"confirmation": "Проверьте изменения и подтвердите их заново."})


def category_preview_entries(
    affected: list[ExpenseCategory], names: dict[int, str]
) -> tuple[CategoryPreviewEntry, ...]:
    return tuple(CategoryPreviewEntry(row.pk, row.name, names[row.pk]) for row in affected)


def build_category_preview(
    budget: Budget,
    category_id: int,
    action: str,
    affected: list[ExpenseCategory],
    names: dict[int, str],
    *,
    retained_names: tuple[str, ...] = (),
) -> CategoryPreview:
    entries = category_preview_entries(affected, names)
    message = json.dumps(
        [
            budget.owner_id,
            budget.pk,
            budget.revision,
            category_id,
            action,
            [
                (row.pk, row.parent_id, row.name, names[row.pk], row.archived_at, row.archive_batch)
                for row in affected
            ],
        ],
        default=str,
        sort_keys=True,
    )
    token = Signer(salt="categories.archive-preview").signature(message)
    return CategoryPreview(entries, budget.revision, token, retained_names)
