"""Confirmed independent assignments. These operations never post cash."""

import hashlib
import json
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from budgets.models import Budget
from shared.money import parse_money
from transactions.models import SubmissionAction
from transactions.services import (
    check_revision,
    finish_posting,
    lock_budget,
    positive_amount,
    saved_result_id,
    validate_reference_ids,
    validate_submission,
)

from .funding import ZERO, balances, position
from .models import EnvelopeEntry, EnvelopeType, FundingEvent

Money = Decimal | str | int


def allocate(
    user: User | AnonymousUser, *, envelope_id: int, amount: Money, key: UUID, revision: int
) -> FundingEvent:
    validate_reference_ids(envelope_id)
    return _post(user, key, revision, SubmissionAction.ALLOCATION, {envelope_id: amount})


def distribute(
    user: User | AnonymousUser, *, destinations: dict[int, Money], key: UUID, revision: int
) -> FundingEvent:
    """Commit a reviewed group of independent assignments as one journal event."""
    return _post(user, key, revision, SubmissionAction.ALLOCATION, destinations)


def opening_savings(
    user: User | AnonymousUser, *, destinations: dict[int, Money], key: UUID, revision: int
) -> FundingEvent:
    """Set aside the specified additional amounts once, at confirmation time."""
    return _post(user, key, revision, SubmissionAction.OPENING_SAVINGS, destinations)


def reallocate(
    user: User | AnonymousUser,
    *,
    source_id: int,
    destinations: dict[int, Money],
    key: UUID,
    revision: int,
    release: Money = 0,
    comment: str = "",
    confirm_required: bool = False,
) -> FundingEvent:
    """Release is the portion returned to free funds, with no destination entry."""
    validate_reference_ids(source_id)
    return _post(
        user,
        key,
        revision,
        SubmissionAction.REALLOCATION,
        destinations,
        source_id=source_id,
        release=release,
        comment=comment,
        confirm_required=confirm_required,
    )


def _validate_entries(
    budget: Budget,
    action: SubmissionAction,
    entries: dict[int, Decimal],
    source_id: int | None,
    confirm_required: bool,
) -> None:
    types = dict(
        budget.envelopes.filter(pk__in=entries, archived_at=None).values_list("pk", "envelope_type")
    )
    if types.keys() != entries.keys():
        raise Http404
    amounts = balances(budget)
    for pk, amount in entries.items():
        parse_money(amounts.get(pk, ZERO) + amount)
    if source_id is not None:
        # D407 permits independent coverage during a gap. The source must have
        # enough actual assignments, even if the transfer only repays a deficit.
        if -entries[source_id] > amounts.get(source_id, ZERO):
            raise ValidationError("В исходном конверте недостаточно денег.")
        if types[source_id] == EnvelopeType.REQUIRED and not confirm_required:
            raise ValidationError("Подтвердите снятие денег с обязательного конверта.")
        return
    if action == SubmissionAction.OPENING_SAVINGS and any(
        kind not in (EnvelopeType.SAVINGS, EnvelopeType.RESERVE) for kind in types.values()
    ):
        raise ValidationError("Выберите накопительный или резервный конверт.")
    current = position(budget, amounts)
    if current.blocked or sum(entries.values(), ZERO) > current.free:
        raise ValidationError("Распределение недоступно. Проверьте остатки и свободные средства.")


@transaction.atomic(durable=True)
def _post(
    user: User | AnonymousUser,
    key: UUID,
    revision: int,
    action: SubmissionAction,
    destinations: dict[int, Money],
    *,
    source_id: int | None = None,
    release: Money = 0,
    comment: str = "",
    confirm_required: bool = False,
) -> FundingEvent:
    validate_submission(user, key, comment)
    if not isinstance(destinations, dict) or type(confirm_required) is not bool:
        raise ValidationError("Проверьте параметры распределения.")
    validate_reference_ids(*destinations)
    entries = {pk: positive_amount(value) for pk, value in destinations.items()}
    if source_id is not None:
        returned = parse_money(release)
        if source_id in entries or returned < ZERO:
            raise ValidationError("Проверьте конверты и сумму возврата.")
        entries[source_id] = -positive_amount(sum(entries.values(), returned))
    if not entries:
        raise ValidationError("Укажите сумму для распределения.")

    # Canonical signed entries include the release implicitly. The confirmation
    # timestamp and revision are never supplied by a retry as financial choices.
    signed = [(pk, format(value, ".2f")) for pk, value in sorted(entries.items())]
    digest = hashlib.sha256(
        json.dumps([action, signed, comment, confirm_required]).encode()
    ).hexdigest()
    budget = lock_budget(user)
    result_id = saved_result_id(budget, key, action, digest)
    if result_id is not None:
        try:
            return budget.funding_events.get(pk=result_id, kind=action, line=None)
        except FundingEvent.DoesNotExist:
            raise ValidationError({"submission_key": "Сохранённая операция недоступна."}) from None

    check_revision(budget, revision)
    _validate_entries(budget, action, entries, source_id, confirm_required)
    local = timezone.localtime(timezone=ZoneInfo(budget.timezone))
    event = record_assignment(budget, local, action, entries, comment)
    finish_posting(budget, key, action, digest, event.pk)
    return event


def record_assignment(
    budget: Budget,
    local: datetime,
    action: SubmissionAction,
    entries: dict[int, Decimal],
    comment: str = "",
) -> FundingEvent:
    """Write validated entries within the caller's locked budget revision."""
    event = FundingEvent.objects.create(
        budget=budget,
        kind=action,
        effective_date=local.date(),
        effective_time=local.time(),
        budget_revision=budget.revision + 1,
        comment=comment,
    )
    EnvelopeEntry.objects.bulk_create(
        [EnvelopeEntry(event=event, envelope_id=pk, amount=value) for pk, value in entries.items()]
    )
    return event
