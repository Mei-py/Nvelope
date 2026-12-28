"""Compare observed and recorded account balances and confirm one check."""

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import Account, AccountMovement, MovementType, Reconciliation
from accounts.validators import parse_money
from budgets.models import Budget
from budgets.selectors import get_budget

from .models import SubmissionAction
from .services import (
    check_revision,
    finish_posting,
    lock_budget,
    project_balance,
    saved_result_id,
    validate_reference_ids,
    validate_submission,
)


@dataclass(frozen=True)
class ReconciliationPreview:
    recorded_balance: Decimal
    observed_balance: Decimal
    difference: Decimal


def _observed(value: Decimal | str | int) -> Decimal:
    try:
        return parse_money(value) or Decimal(0)
    except ValidationError as error:
        raise ValidationError({"observed_balance": error}) from error


def _project(account: Account, observed: Decimal, today: date) -> ReconciliationPreview:
    # Two valid balances of opposite signs can exceed a single movement's range.
    try:
        delta = parse_money(observed - account.current_balance)
    except ValidationError as error:
        raise ValidationError({"observed_balance": "Разница слишком велика."}) from error
    balance = project_balance(account, today, today, delta)
    return ReconciliationPreview(balance.current_balance, balance.projected_balance, delta)


def preview_reconciliation(
    user: User | AnonymousUser,
    *,
    account_id: int,
    observed_balance: Decimal | str | int,
    revision: int,
) -> ReconciliationPreview:
    budget = get_budget(user)
    validate_reference_ids(account_id)
    check_revision(budget, revision)
    observed = _observed(observed_balance)
    try:
        account = get_object_or_404(budget.accounts, pk=account_id, archived_at__isnull=True)
        preview = _project(account, observed, budget.local_date())
    except (ValidationError, Http404):
        # A concurrent write can change the journal between the two reads.
        check_revision(get_budget(user), revision)
        raise
    check_revision(get_budget(user), revision)
    return preview


def _saved_check(
    budget: Budget, result_id: int, account_id: int, observed: Decimal, adjust: bool, comment: str
) -> Reconciliation:
    checks = Reconciliation.objects.filter(
        pk=result_id,
        account__budget=budget,
        account_id=account_id,
        observed_balance=observed,
        voided_at=None,
    )
    if adjust:
        checks = checks.filter(
            adjustment__account_id=account_id,
            adjustment__movement_type=MovementType.ADJUSTMENT,
            adjustment__amount=F("observed_balance") - F("recorded_balance"),
            adjustment__comment=comment,
            adjustment__expense_lines__isnull=True,
        )
    else:
        checks = checks.filter(adjustment=None, recorded_balance=observed)
    try:
        return checks.get()
    except Reconciliation.DoesNotExist:
        raise ValidationError({"submission_key": "Сохранённая сверка недоступна."}) from None


@transaction.atomic(durable=True)
def post_reconciliation(
    user: User | AnonymousUser,
    *,
    account_id: int,
    observed_balance: Decimal | str | int,
    revision: int,
    submission_key: UUID,
    adjust: bool = False,
    comment: str = "",
) -> Reconciliation:
    validate_submission(user, submission_key, comment)
    validate_reference_ids(account_id)
    if type(adjust) is not bool:
        raise ValidationError({"adjust": "Выберите действие для сверки."})
    if not adjust and comment:
        raise ValidationError({"comment": "Комментарий допустим только для корректировки."})
    observed = _observed(observed_balance)
    action = SubmissionAction.RECONCILIATION
    # Only user inputs identify the request. A retry may arrive on another day.
    data = [action, account_id, format(observed, ".2f"), adjust, comment]
    digest = hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()
    budget = lock_budget(user)
    result_id = saved_result_id(budget, submission_key, action, digest)
    if result_id is not None:
        return _saved_check(budget, result_id, account_id, observed, adjust, comment)

    check_revision(budget, revision)
    account = get_object_or_404(
        budget.accounts.select_for_update(), pk=account_id, archived_at__isnull=True
    )
    now = timezone.localtime(timezone.now(), ZoneInfo(budget.timezone))
    preview = _project(account, observed, now.date())
    if adjust != bool(preview.difference):
        raise ValidationError({"adjust": "Проверьте разницу и подтвердите действие."})

    adjustment = None
    if adjust:
        adjustment = AccountMovement.objects.create(
            account=account,
            movement_type=MovementType.ADJUSTMENT,
            amount=preview.difference,
            effective_date=now.date(),
            effective_time=now.time(),
            comment=comment,
        )
        account.current_balance = preview.observed_balance
        account.save(update_fields=["current_balance", "updated_at"])
    check = Reconciliation.objects.create(
        account=account,
        confirmed_at=now,
        recorded_balance=preview.recorded_balance,
        observed_balance=preview.observed_balance,
        adjustment=adjustment,
    )
    finish_posting(budget, submission_key, action, digest, check.pk)
    return check
