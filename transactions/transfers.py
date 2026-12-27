"""Preview and post transfers between accounts in a single personal budget."""

import hashlib
import json
from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal
from uuid import UUID

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.db import transaction
from django.db.models import F, Q
from django.http import Http404

from accounts.models import Account, AccountMovement, MovementType
from budgets.models import Budget
from budgets.selectors import get_budget

from .models import SubmissionAction, Transfer
from .services import (
    BalancePreview,
    check_revision,
    finish_posting,
    lock_budget,
    positive_amount,
    project_balance,
    require_confirmation,
    saved_result_id,
    validate_posting,
)


@dataclass(frozen=True)
class TransferPreview:
    source: BalancePreview
    destination: BalancePreview
    total_debit: Decimal
    confirmation: str | None


@dataclass(frozen=True)
class _Draft:
    source_id: int
    destination_id: int
    amount: Decimal
    fee: Decimal | None
    day: date
    clock: time
    comment: str
    key: UUID
    revision: int

    def digest(self) -> str:
        # A retry after another write must match even when the revision has changed.
        data = [
            SubmissionAction.TRANSFER,
            self.source_id,
            self.destination_id,
            format(self.amount, ".2f"),
            format(self.fee, ".2f") if self.fee is not None else None,
            self.day.isoformat(),
            self.clock.isoformat(),
            self.comment,
        ]
        return hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


def _draft(
    user: User | AnonymousUser,
    source_id: int,
    destination_id: int,
    amount: Decimal | str | int,
    effective_date: date,
    effective_time: time,
    submission_key: UUID,
    revision: int,
    fee: Decimal | str | int | None,
    comment: str,
) -> _Draft:
    validate_posting(
        user, submission_key, effective_date, effective_time, comment, source_id, destination_id
    )
    if source_id == destination_id:
        raise ValidationError({"destination_id": "Выберите другой счёт для зачисления."})
    return _Draft(
        source_id,
        destination_id,
        positive_amount(amount),
        positive_amount(fee, "fee") if fee is not None else None,
        effective_date,
        effective_time,
        comment,
        submission_key,
        revision,
    )


def _project(
    budget: Budget, draft: _Draft, *, lock: bool
) -> tuple[Account, Account, TransferPreview]:
    check_revision(budget, draft.revision)
    accounts = budget.accounts.filter(
        pk__in=(draft.source_id, draft.destination_id), archived_at__isnull=True
    ).order_by("pk")
    if lock:
        accounts = accounts.select_for_update()
    owned = {account.pk: account for account in accounts}
    if len(owned) != 2:
        raise Http404
    source, destination = owned[draft.source_id], owned[draft.destination_id]
    today = budget.local_date()
    total = draft.amount + (draft.fee or Decimal(0))
    debit = project_balance(source, draft.day, today, -total, "source_id")
    credit = project_balance(destination, draft.day, today, draft.amount, "destination_id")
    token = None
    if debit.projected_balance < 0:
        data = [
            budget.owner_id,
            budget.pk,
            budget.revision,
            today.isoformat(),
            str(draft.key),
            draft.digest(),
            format(debit.current_balance, ".2f"),
            format(credit.current_balance, ".2f"),
        ]
        token = Signer(salt="transactions.transfer.overdraft").signature(json.dumps(data))
    return source, destination, TransferPreview(debit, credit, total, token)


def preview_transfer(
    user: User | AnonymousUser,
    *,
    source_id: int,
    destination_id: int,
    amount: Decimal | str | int,
    effective_date: date,
    effective_time: time,
    submission_key: UUID,
    revision: int,
    fee: Decimal | str | int | None = None,
    comment: str = "",
) -> TransferPreview:
    draft = _draft(
        user,
        source_id,
        destination_id,
        amount,
        effective_date,
        effective_time,
        submission_key,
        revision,
        fee,
        comment,
    )
    budget = get_budget(user)
    try:
        _, _, preview = _project(budget, draft, lock=False)
    except (ValidationError, Http404):
        # A concurrent write can make the journal newer than the balances just read.
        check_revision(get_budget(user), revision)
        raise
    check_revision(get_budget(user), revision)
    return preview


@transaction.atomic(durable=True)
def post_transfer(
    user: User | AnonymousUser,
    *,
    source_id: int,
    destination_id: int,
    amount: Decimal | str | int,
    effective_date: date,
    effective_time: time,
    submission_key: UUID,
    revision: int,
    fee: Decimal | str | int | None = None,
    comment: str = "",
    confirmation: str | None = None,
) -> Transfer:
    draft = _draft(
        user,
        source_id,
        destination_id,
        amount,
        effective_date,
        effective_time,
        submission_key,
        revision,
        fee,
        comment,
    )
    budget = lock_budget(user)
    digest = draft.digest()
    result_id = saved_result_id(budget, draft.key, SubmissionAction.TRANSFER, digest)
    if result_id is not None:
        try:
            return Transfer.objects.get(
                Q(fee=None) | Q(fee__account=F("outgoing__account")),
                pk=result_id,
                outgoing__account__budget=budget,
                incoming__account__budget=budget,
            )
        except Transfer.DoesNotExist:
            raise ValidationError({"submission_key": "Сохранённая операция недоступна."}) from None

    source, destination, preview = _project(budget, draft, lock=True)
    require_confirmation(
        preview.confirmation, confirmation, "Проверьте остаток и подтвердите перевод."
    )

    def record(
        account: Account, kind: MovementType, delta: Decimal, note: str = ""
    ) -> AccountMovement:
        return AccountMovement.objects.create(
            account=account,
            movement_type=kind,
            amount=delta,
            effective_date=draft.day,
            effective_time=draft.clock,
            comment=note,
        )

    transfer = Transfer.objects.create(
        outgoing=record(source, MovementType.TRANSFER_OUT, -draft.amount, draft.comment),
        incoming=record(destination, MovementType.TRANSFER_IN, draft.amount),
        fee=record(source, MovementType.TRANSFER_FEE, -draft.fee)
        if draft.fee is not None
        else None,
    )
    source.current_balance = preview.source.projected_balance
    destination.current_balance = preview.destination.projected_balance
    for account in (source, destination):
        account.save(update_fields=["current_balance", "updated_at"])
    finish_posting(budget, draft.key, SubmissionAction.TRANSFER, digest, transfer.pk)
    return transfer
