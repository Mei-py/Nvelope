import json
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.db.models import Value
from django.http import Http404
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from budgets.models import Budget
from budgets.selectors import get_budget
from budgets.transactions import advance_revision, budget_transaction, check_revision
from categories.envelope_links import LinkPlan, ReassignmentRequired, plan_links
from shared.names import normalized_name

from .bill_links import apply_bill_links
from .models import FAVORITE_LIMIT, Envelope, EnvelopeSubcategory, EnvelopeVersion
from .subcategories import TAKEN, child_changes

_VERSION_FIELDS = ("name", "envelope_type", "target_amount", "deadline")
_DRAFT_FIELDS = (*_VERSION_FIELDS, "icon_id", "color_id", "description")
_NAME_TAKEN = "Активный конверт с таким названием уже существует."
_NO_SLOT = f"В избранном уже {FAVORITE_LIMIT} конвертов. Сначала сними одну звёздочку."
_CONFIRM_AGAIN = "Проверьте смену типа и подтвердите её заново."
_CONFLICTS = {
    "envelope_child_active_name": ("subcategories", TAKEN),
    "envelope_unique_active_name": ("name", _NAME_TAKEN),
    "envelope_unique_favorite_slot": ("is_favorite", "Избранное изменилось. Обновите данные."),
}


@dataclass(frozen=True, kw_only=True)
class EnvelopeDraft:
    """The entire requested state. Ownership, slots and archive status stay server-side."""

    name: str
    envelope_type: str
    icon_id: str
    color_id: str
    description: str = ""
    target_amount: Decimal | str | int | None = None
    deadline: date | None = None
    is_favorite: bool = False
    category_ids: list[int] | None = None
    whole_ids: list[int] | None = None
    subcategories: list[dict] | None = None
    bill_links: list[dict] | None = None


@dataclass(frozen=True)
class TypeChangePreview:
    previous_type: str
    proposed_type: str
    target_amount: Decimal | None
    deadline: date | None
    token: str
    balance: Decimal = Decimal("0.00")


def _lookup(budget: Budget, envelope_id: int, *, lock: bool, archived: bool = False) -> Envelope:
    if type(envelope_id) is not int or not 0 < envelope_id < 2**63:
        raise Http404
    rows = budget.envelopes.filter(archived_at__isnull=not archived)
    if lock:
        rows = rows.select_for_update()
    try:
        return rows.get(pk=envelope_id)
    except Envelope.DoesNotExist:
        raise Http404 from None


def get_envelope(
    user: User | AnonymousUser, envelope_id: int, *, archived: bool = False
) -> Envelope:
    return _lookup(get_budget(user), envelope_id, lock=False, archived=archived)


def _set_star(
    budget: Budget, envelope: Envelope, desired: bool, *, target_slot: int | None = None
) -> None:
    if type(desired) is not bool:
        raise ValidationError({"is_favorite": "Проверьте отметку избранного."})
    if target_slot is not None:
        if not desired or type(target_slot) is not int or not 1 <= target_slot <= FAVORITE_LIMIT:
            raise ValidationError({"is_favorite": "Проверьте выбранное место в избранном."})
        if envelope.favorite_slot == target_slot:
            return
        if envelope.is_favorite or budget.envelopes.filter(favorite_slot=target_slot).exists():
            raise ValidationError({"revision": "Избранное изменилось. Обновите данные."})
        envelope.favorite_slot = target_slot
        return
    if desired == envelope.is_favorite:
        return
    if not desired:
        envelope.favorite_slot = None
        return
    occupied = set(
        budget.envelopes.filter(favorite_slot__isnull=False).values_list("favorite_slot", flat=True)
    )
    for slot in range(1, FAVORITE_LIMIT + 1):
        if slot not in occupied:
            envelope.favorite_slot = slot
            return
    raise ValidationError({"is_favorite": _NO_SLOT})


def _apply_draft(
    budget: Budget, envelope: Envelope, draft: EnvelopeDraft, *, target_slot: int | None = None
) -> None:
    for field in _DRAFT_FIELDS:
        setattr(envelope, field, getattr(draft, field))
    _set_star(budget, envelope, draft.is_favorite, target_slot=target_slot)
    # Normalize before comparing, signing or checking the active name.
    envelope.full_clean(exclude={"budget"}, validate_unique=False, validate_constraints=False)
    if _name_taken(budget, envelope.name, exclude_pk=envelope.pk):
        raise ValidationError({"name": _NAME_TAKEN})


def _name_taken(budget: Budget, name: str, *, exclude_pk: int | None = None) -> bool:
    return (
        budget.envelopes.filter(archived_at__isnull=True)
        .exclude(pk=exclude_pk)
        .alias(key=normalized_name("name"))
        .filter(key=normalized_name(Value(name)))
        .exists()
    )


def _preview(
    budget: Budget, envelope: Envelope, previous_type: str, day: date, draft: EnvelopeDraft
) -> TypeChangePreview:
    from .funding import balance

    if previous_type == envelope.envelope_type:
        raise ValidationError({"confirmation": _CONFIRM_AGAIN})
    current_balance = balance(envelope)
    if current_balance < 0:
        raise ValidationError({"envelope_type": "Сначала покройте дефицит конверта."})
    message = json.dumps(
        [
            budget.owner_id,
            budget.pk,
            budget.revision,
            day,
            envelope.pk,
            previous_type,
            envelope.name,
            envelope.envelope_type,
            format(envelope.target_amount, ".2f") if envelope.target_amount is not None else None,
            envelope.deadline,
            envelope.icon_id,
            envelope.color_id,
            envelope.description,
            envelope.favorite_slot,
            draft.category_ids,
            draft.whole_ids,
            draft.subcategories,
            draft.bill_links,
        ],
        default=str,
        sort_keys=True,
    )
    token = Signer(salt="envelopes.type-change").signature(message)
    return TypeChangePreview(
        previous_type,
        envelope.envelope_type,
        envelope.target_amount,
        envelope.deadline,
        token,
        current_balance,
    )


def preview_type_change(
    user: User | AnonymousUser, envelope_id: int, *, revision: int, draft: EnvelopeDraft
) -> TypeChangePreview:
    budget = get_budget(user)
    envelope = _lookup(budget, envelope_id, lock=False)
    check_revision(budget, revision)
    previous_type = envelope.envelope_type
    _apply_draft(budget, envelope, draft)
    child_changes(envelope, draft.subcategories, at=timezone.now(), lock=False)
    return _preview(budget, envelope, previous_type, budget.local_date(), draft)


def _category_plan(
    budget: Budget, envelope: Envelope, draft: EnvelopeDraft, confirmation: str | None
) -> LinkPlan | None:
    if draft.category_ids is None:
        if draft.whole_ids is not None or confirmation is not None:
            raise ValidationError({"confirmation": "Проверьте выбор категорий."})
        return None

    plan = plan_links(
        budget,
        envelope if envelope.pk else None,
        draft.category_ids,
        whole_ids=draft.whole_ids,
        lock=True,
    )
    if plan.conflicts or confirmation is not None:
        message = json.dumps(
            [
                budget.owner_id,
                budget.pk,
                budget.revision,
                envelope.pk,
                [getattr(envelope, field) for field in _DRAFT_FIELDS],
                envelope.favorite_slot,
                draft.category_ids,
                draft.whole_ids,
                draft.subcategories,
                draft.bill_links,
                plan.conflicts,
            ],
            default=str,
        )
        token = Signer(salt="envelopes.category-change").signature(message)
        if confirmation is None:
            raise ReassignmentRequired(
                {"category_confirmation": token, "conflicts": plan.conflicts}
            )
        if not (
            plan.conflicts
            and isinstance(confirmation, str)
            and confirmation.isascii()
            and constant_time_compare(confirmation, token)
        ):
            raise ValidationError({"confirmation": "Подтвердите смену конверта заново."})
    return plan


def _save(
    budget: Budget, envelope: Envelope, *, at: datetime, changed: set[str] | None = None
) -> None:
    if changed is None:
        envelope.save()
    else:
        envelope._save_locked(changed)
    advance_revision(budget)
    if changed is None or not changed.isdisjoint(_VERSION_FIELDS):
        _version(envelope, at, budget.revision)


def _version(envelope: Envelope, at: datetime, revision: int) -> None:
    EnvelopeVersion.objects.create(
        envelope=envelope,
        budget_revision=revision,
        effective_date=envelope.budget.local_date(at),
        created_at=at,
        **{field: getattr(envelope, field) for field in _VERSION_FIELDS},
    )


def create_locked_envelope(budget: Budget, draft: EnvelopeDraft, *, at: datetime) -> Envelope:
    """Create a root for an inline purchase. The locked caller advances revision once."""
    if (
        draft.category_ids is not None
        or draft.whole_ids is not None
        or draft.subcategories
        or draft.bill_links
    ):
        raise ValidationError("При покупке можно создать только конверт.")
    envelope = Envelope(budget=budget)
    _apply_draft(budget, envelope, draft)
    envelope.save()
    _version(envelope, at, budget.revision + 1)
    return envelope


def create_envelope(
    user: User | AnonymousUser,
    *,
    revision: int,
    draft: EnvelopeDraft,
    target_slot: int | None = None,
    category_confirmation: str | None = None,
) -> Envelope:
    with budget_transaction(user, conflicts=_CONFLICTS) as budget:
        check_revision(budget, revision)
        envelope = Envelope(budget=budget)
        _apply_draft(budget, envelope, draft, target_slot=target_slot)
        plan = _category_plan(budget, envelope, draft, category_confirmation)
        at = timezone.now()
        children = child_changes(envelope, draft.subcategories, at=at, lock=True)
        _save(budget, envelope, at=at)
        if draft.bill_links:
            apply_bill_links(budget, envelope, draft.bill_links)
        children.apply(envelope, at)
        if plan and plan.changed:
            plan.apply(envelope)
        return envelope


def edit_envelope(
    user: User | AnonymousUser,
    envelope_id: int,
    *,
    revision: int,
    draft: EnvelopeDraft,
    confirmation: str | None = None,
    category_confirmation: str | None = None,
) -> Envelope:
    with budget_transaction(user, conflicts=_CONFLICTS) as budget:
        envelope = _lookup(budget, envelope_id, lock=True)
        check_revision(budget, revision)
        before = {field: getattr(envelope, field) for field in (*_DRAFT_FIELDS, "favorite_slot")}
        _apply_draft(budget, envelope, draft)
        changed = {field for field, value in before.items() if getattr(envelope, field) != value}
        at = timezone.now()
        children = child_changes(envelope, draft.subcategories, at=at, lock=True)
        if "envelope_type" in changed or confirmation is not None:
            preview = _preview(
                budget, envelope, before["envelope_type"], budget.local_date(at), draft
            )
            if not (
                isinstance(confirmation, str)
                and confirmation.isascii()
                and constant_time_compare(confirmation, preview.token)
            ):
                raise ValidationError({"confirmation": _CONFIRM_AGAIN})
        plan = _category_plan(budget, envelope, draft, category_confirmation)
        if changed:
            _save(budget, envelope, at=at, changed=changed)
        children_changed = children.apply(envelope, at)
        if plan and plan.changed:
            plan.apply(envelope)
        bills_changed = False
        if draft.bill_links or "envelope_type" in changed:
            bills_changed = apply_bill_links(budget, envelope, draft.bill_links)
        if not changed and (children_changed or bills_changed or (plan and plan.changed)):
            advance_revision(budget)
        return envelope


def add_child(
    user: User | AnonymousUser, envelope_id: int, *, revision: int, name: str, icon_id: str
) -> Envelope:
    """Append one child without replacing siblings or editing the envelope draft."""
    with budget_transaction(user, conflicts=_CONFLICTS) as budget:
        envelope = _lookup(budget, envelope_id, lock=True)
        check_revision(budget, revision)
        child = EnvelopeSubcategory(envelope=envelope, name=name, icon_id=icon_id)
        child.full_clean(exclude={"envelope"}, validate_unique=False, validate_constraints=False)
        child.save()
        advance_revision(budget)
        return envelope


def set_favorite(
    user: User | AnonymousUser,
    envelope_id: int,
    *,
    revision: int,
    is_favorite: bool,
    target_slot: int | None = None,
) -> Envelope:
    """Set the desired state explicitly so a retry cannot toggle the star again."""
    with budget_transaction(user, conflicts=_CONFLICTS) as budget:
        envelope = _lookup(budget, envelope_id, lock=True)
        check_revision(budget, revision)
        previous = envelope.favorite_slot
        _set_star(budget, envelope, is_favorite, target_slot=target_slot)
        if previous != envelope.favorite_slot:
            _save(budget, envelope, at=timezone.now(), changed={"favorite_slot"})
        return envelope
