"""Signed archive, restore and permanent deletion for the owner's budget."""

import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.db.models import ProtectedError
from django.http import Http404
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from budgets.models import Budget
from budgets.selectors import get_budget
from budgets.transactions import advance_revision, budget_transaction, check_revision
from categories.models import ExpenseCategory
from shared.names import normalize_name

from .models import Envelope, EnvelopeVersion, PaymentSchedule
from .payments import active_links, occurrences
from .services import _CONFLICTS, _NAME_TAKEN, _lookup, _name_taken, _save

_DELETE_BLOCKED = "Конверт используется. Вместо удаления отправьте его в архив."


def current_balance(envelope: Envelope) -> Decimal:
    from .funding import balance

    return balance(envelope)


def has_history(envelope: Envelope) -> bool:
    return (
        envelope.entries.exists()
        or envelope.expense_lines.exists()
        or envelope.legacy_category_maps.exists()
    )


def deletion_reason(envelope: Envelope) -> str:
    if envelope.archived_at is not None or current_balance(envelope) or has_history(envelope):
        return _DELETE_BLOCKED
    if envelope.subcategories.exists():
        return "Сначала удалите категории, включая архивные, или перенесите конверт в архив."
    if envelope.default_categories.exists():
        return "Конверт связан с прежними категориями. Вместо удаления перенесите его в архив."
    if PaymentSchedule.objects.filter(envelope=envelope).exists():
        return "Сначала отвяжите платежи или отправьте конверт в архив."
    return ""


def can_delete(envelope: Envelope) -> bool:
    return not deletion_reason(envelope)


@dataclass(frozen=True)
class LifecyclePreview:
    envelope: Envelope
    name_conflict: bool
    name: str
    confirmation: str | None


def _links(envelope: Envelope, *, lock: bool) -> list[ExpenseCategory]:
    # Archived categories retain their links too. Never change another budget's data.
    rows = envelope.default_categories.select_related("parent__default_envelope").order_by("pk")
    if lock:
        rows = rows.select_for_update(of=("self",))
    result = list(rows)
    for row in result:
        if row.budget_id != envelope.budget_id:
            raise Http404
        if row.parent_id:
            parent = row.parent
            if parent.budget_id != envelope.budget_id or parent.parent_id:
                raise Http404
            default = parent.default_envelope
            if default and (default.budget_id != envelope.budget_id or default.archived_at):
                raise Http404
    return result


def _prepare(
    budget: Budget,
    envelope_id: int,
    *,
    revision: int,
    action: str,
    name: str | None,
    at: datetime,
    lock: bool,
) -> tuple[LifecyclePreview, list[ExpenseCategory]]:
    if action not in ("archive", "restore", "delete"):
        raise ValidationError({"action": "Недопустимое действие."})
    envelope = _lookup(budget, envelope_id, lock=lock, archived=action == "restore")
    check_revision(budget, revision)
    if action == "delete" and not can_delete(envelope):
        raise ValidationError(_DELETE_BLOCKED)
    balance = current_balance(envelope)
    if balance:
        if balance < 0:
            raise ValidationError("Сначала покройте дефицит конверта.")
        raise ValidationError("Сначала перераспределите остаток конверта.")
    if action == "archive" and envelope.payment_schedules.exists():
        today = budget.local_date(at)
        items = occurrences(budget, today, include_materialized=True, materialize=False)
        if any(s.envelope_id == envelope.pk for s in active_links(budget, today, items).values()):
            raise ValidationError("Сначала выберите, куда перенести платежи.")
    links = _links(envelope, lock=lock) if action == "archive" else []
    if action == "restore" and envelope.default_categories.exists():
        # A broken import must not silently reactivate links cleared on archive.
        raise Http404
    conflict = action == "restore" and _name_taken(budget, envelope.name)
    proposed = envelope.name
    if conflict:
        if name is None:
            return LifecyclePreview(envelope, True, proposed, None), links
        try:
            proposed = normalize_name(name)
        except ValidationError as error:
            raise ValidationError({"name": error}) from error
        if "\x00" in proposed or len(proposed) > Envelope._meta.get_field("name").max_length:
            raise ValidationError({"name": "Укажите название длиной до 100 символов."})
        if _name_taken(budget, proposed):
            raise ValidationError({"name": _NAME_TAKEN})
    elif name is not None:
        raise ValidationError({"name": "Название менять не требуется."})

    proposal = [
        budget.owner_id,
        budget.pk,
        budget.revision,
        budget.local_date(at),
        action,
        envelope.pk,
        envelope.archived_at,
        envelope.updated_at,
        envelope.name,
        envelope.favorite_slot,
        balance,
        proposed,
        [
            (row.pk, row.parent_id, row.parent.default_envelope_id if row.parent_id else None)
            for row in links
        ],
    ]
    token = Signer(salt="envelopes.lifecycle").signature(json.dumps(proposal, default=str))
    return LifecyclePreview(envelope, conflict, proposed, token), links


def preview_lifecycle(
    user: User | AnonymousUser,
    envelope_id: int,
    *,
    revision: int,
    action: str,
    name: str | None = None,
) -> LifecyclePreview:
    preview, _ = _prepare(
        get_budget(user),
        envelope_id,
        revision=revision,
        action=action,
        name=name,
        at=timezone.now(),
        lock=False,
    )
    return preview


def _archive(envelope: Envelope, links: list[ExpenseCategory], at: datetime) -> None:
    for row in links:
        # Removing a direct override must not silently switch to another envelope.
        row.exclude_from_parent = bool(
            row.parent_id and row.parent.default_envelope_id not in (None, envelope.pk)
        )
        row.default_envelope_id = None
        row.updated_at = at
    if links:
        envelope.budget.expense_categories.bulk_update(
            links, ["default_envelope", "exclude_from_parent", "updated_at"]
        )
    PaymentSchedule.objects.filter(budget=envelope.budget, envelope=envelope).update(envelope=None)
    envelope.archived_at = at
    envelope.favorite_slot = None
    _save(envelope.budget, envelope, at=at, changed={"archived_at", "favorite_slot"})


def archive_after_split(budget: Budget, envelope_id: int, at: datetime) -> None:
    """The caller holds the budget lock and has validated the full split and links."""
    envelope = _lookup(budget, envelope_id, lock=True)
    if current_balance(envelope):
        raise ValidationError("Перенесите весь остаток конверта.")
    _archive(envelope, _links(envelope, lock=True), at)


def _delete(envelope: Envelope) -> None:
    # Only this confirmed path may discard the technical snapshots. Refuse cascades.
    try:
        _, versions = EnvelopeVersion._base_manager.filter(envelope=envelope).delete()
        if versions.keys() - {EnvelopeVersion._meta.label}:
            raise ValidationError(_DELETE_BLOCKED)
        count, _ = envelope.delete()
        if count != 1:
            raise ValidationError(_DELETE_BLOCKED)
    except ProtectedError:
        raise ValidationError(_DELETE_BLOCKED) from None


def confirm_lifecycle(
    user: User | AnonymousUser,
    envelope_id: int,
    *,
    revision: int,
    action: str,
    confirmation: str,
    name: str | None = None,
) -> int:
    with budget_transaction(user, conflicts=_CONFLICTS) as budget:
        at = timezone.now()
        preview, links = _prepare(
            budget, envelope_id, revision=revision, action=action, name=name, at=at, lock=True
        )
        if not (
            preview.confirmation
            and isinstance(confirmation, str)
            and confirmation.isascii()
            and constant_time_compare(preview.confirmation, confirmation)
        ):
            raise ValidationError({"confirmation": "Проверьте действие и подтвердите его заново."})
        envelope = preview.envelope
        if action == "archive":
            _archive(envelope, links, at)
        elif action == "restore":
            envelope.archived_at = None
            changed = {"archived_at"}
            if preview.name_conflict:
                envelope.name = preview.name
                changed.add("name")
            _save(budget, envelope, at=at, changed=changed)
        else:
            _delete(envelope)
            advance_revision(budget)
        return budget.revision
