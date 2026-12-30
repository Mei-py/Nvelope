"""A complete child list is validated and committed with the enclosing envelope draft."""

import re
from dataclasses import dataclass
from datetime import datetime

from django.core.exceptions import ValidationError
from django.db.models import Exists, OuterRef, ProtectedError
from django.http import Http404

from shared.templatetags.catalogue_style import icon_path

from .models import Envelope, EnvelopeSubcategory

INVALID = "Проверьте список категорий."
TAKEN = "Категория с таким названием уже есть в этом конверте."
USED = "У категории есть расходы. Вместо удаления перенесите её в архив."


def _used_ids(envelope: Envelope) -> set[int]:
    from transactions.models import ExpenseLine

    # Avoid multiplying mapped historical lines by current purchases in the same child.
    direct = ExpenseLine.objects.filter(subcategory_id=OuterRef("pk"))
    mapped = ExpenseLine.objects.filter(category__legacy_map__subcategory_id=OuterRef("pk"))
    return set(
        envelope.subcategories.filter(Exists(direct) | Exists(mapped)).values_list("pk", flat=True)
    )


def child_details(child: EnvelopeSubcategory) -> dict:
    return {
        "id": str(child.pk),
        "name": child.name,
        "icon_id": child.icon_id,
        "icon_path": icon_path(child.icon_id),
        "archived": child.archived_at is not None,
    }


def editor_children(envelope: Envelope) -> list[dict]:
    children = list(envelope.subcategories.order_by("name", "pk"))
    used = _used_ids(envelope) if children else set()
    return [
        {
            **child_details(child),
            "used": child.pk in used,
            "can_delete": child.pk not in used and envelope.archived_at is None,
        }
        for child in sorted(children, key=lambda row: row.archived_at is not None)
    ]


@dataclass(frozen=True)
class ChildChanges:
    removed: set[int]
    changed: list[EnvelopeSubcategory]

    def apply(self, envelope: Envelope, at: datetime) -> bool:
        if self.removed:
            try:
                envelope.subcategories.filter(pk__in=self.removed).delete()
            except ProtectedError:
                raise ValidationError({"subcategories": USED}) from None
        # Free changed names together to allow swaps under the partial unique index.
        existing = [row.pk for row in self.changed if row.pk]
        if existing:
            envelope.subcategories.filter(pk__in=existing).update(archived_at=at)
        for row in self.changed:
            row.envelope = envelope
            row.save()
        return bool(self.removed or self.changed)


def _id(value: object) -> int | None:
    if value is None:
        return None
    if (
        type(value) not in (str, int)
        or not re.fullmatch("[1-9][0-9]{0,18}", str(value))
        or int(value) >= 2**63
    ):
        raise ValidationError({"subcategories": INVALID})
    return int(value)


def child_changes(
    envelope: Envelope, rows: list[dict] | None, *, at: datetime, lock: bool
) -> ChildChanges:
    if rows is None:
        return ChildChanges(set(), [])
    if not isinstance(rows, list):
        raise ValidationError({"subcategories": INVALID})
    current = {}
    if envelope.pk:
        children = envelope.subcategories.order_by("pk")
        if lock:
            children = children.select_for_update()
        current = {row.pk: row for row in children}
    changed = []
    active_names = set()
    for data in rows:
        if (
            not isinstance(data, dict)
            or data.keys() - {"id", "name", "icon_id", "archived"}
            or not isinstance(data.get("name"), str)
            or re.search(r"[\ud800-\udfff]", data["name"])
            or not isinstance(data.get("icon_id"), str)
            or type(data.get("archived", False)) is not bool
        ):
            raise ValidationError({"subcategories": INVALID})
        pk = _id(data.get("id"))
        if pk is not None and pk not in current:
            raise Http404
        child = current.pop(pk) if pk else EnvelopeSubcategory(envelope=envelope)
        before = (child.name, child.icon_id, child.archived_at)
        child.name = data["name"]
        child.icon_id = data["icon_id"]
        child.archived_at = (child.archived_at or at) if data.get("archived") else None
        try:
            child.full_clean(
                exclude={"envelope"}, validate_unique=False, validate_constraints=False
            )
        except ValidationError as error:
            raise ValidationError({"subcategories": error.messages}) from error
        if child.archived_at is None:
            key = child.name.lower()
            if key in active_names:
                raise ValidationError({"subcategories": TAKEN})
            active_names.add(key)
        if not pk or before != (child.name, child.icon_id, child.archived_at):
            changed.append(child)
    if current and current.keys() & _used_ids(envelope):
        raise ValidationError({"subcategories": USED})
    return ChildChanges(set(current), changed)
