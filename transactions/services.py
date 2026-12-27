import hashlib
import json
from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal
from uuid import UUID, uuid4

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.signing import Signer
from django.db import transaction
from django.db.models import Max, Min, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils.crypto import constant_time_compare

from accounts.models import Account, AccountMovement, MovementType
from accounts.validators import parse_money
from budgets.models import Budget
from budgets.selectors import get_budget

from .models import ExpenseLine, Submission, SubmissionAction


@dataclass(frozen=True)
class BalancePreview:
    current_balance: Decimal
    projected_balance: Decimal


@dataclass(frozen=True)
class ExpensePreview(BalancePreview):
    confirmation: str | None


@dataclass(frozen=True)
class _Draft:
    action: SubmissionAction
    account_id: int
    amount: Decimal
    day: date
    clock: time
    key: UUID
    revision: int
    comment: str
    category_id: int | None = None
    income_source_id: int | None = None

    def digest(self) -> str:
        # A retry can arrive after other writes. Revision is only a write precondition.
        data = [
            self.action,
            self.account_id,
            format(self.amount, ".2f"),
            self.day.isoformat(),
            self.clock.isoformat(),
            self.comment,
            self.category_id,
            self.income_source_id,
        ]
        return hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


def new_submission_key() -> UUID:
    """Keep this key until the draft succeeds or is discarded."""
    return uuid4()


def _validate(user: User | AnonymousUser, draft: _Draft) -> None:
    ids = [draft.account_id]
    if draft.category_id is not None:
        ids.append(draft.category_id)
    if draft.income_source_id is not None:
        ids.append(draft.income_source_id)
    validate_posting(user, draft.key, draft.day, draft.clock, draft.comment, *ids)


def validate_posting(
    user: User | AnonymousUser, key: UUID, day: date, clock: time, comment: str, *ids: int
) -> None:
    validate_submission(user, key, comment)
    validate_reference_ids(*ids)
    if type(day) is not date:
        raise ValidationError({"effective_date": "Укажите дату операции."})
    if type(clock) is not time or clock.tzinfo is not None:
        raise ValidationError({"effective_time": "Укажите местное время операции."})


def validate_submission(user: User | AnonymousUser, key: UUID, comment: str) -> None:
    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied
    if not isinstance(key, UUID) or key.version != 4:
        raise ValidationError({"submission_key": "Неверный ключ операции."})
    if not isinstance(comment, str) or len(comment) > 1000 or "\x00" in comment:
        raise ValidationError({"comment": "Введите комментарий длиной до 1 000 символов."})


def validate_reference_ids(*ids: int) -> None:
    if any(type(pk) is not int or not 0 < pk < 2**63 for pk in ids):
        raise Http404


def positive_amount(value: Decimal | str | int, field: str = "amount") -> Decimal:
    try:
        amount = parse_money(value)
    except ValidationError as error:
        raise ValidationError({field: error}) from error
    if amount <= 0:
        raise ValidationError({field: "Сумма должна быть больше нуля."})
    return amount


def check_revision(budget: Budget, revision: int) -> None:
    if type(revision) is not int or revision != budget.revision:
        raise ValidationError({"revision": "Бюджет изменился. Обновите данные."})


def project_balance(
    account: Account, day: date, today: date, delta: Decimal, field: str = "account_id"
) -> BalancePreview:
    history = account.movements.aggregate(
        opening=Min("effective_date", filter=Q(movement_type=MovementType.OPENING)),
        earliest=Min("effective_date"),
        latest=Max("effective_date"),
        balance=Sum("amount"),
    )
    if (
        history["opening"] is None
        or history["earliest"] != history["opening"]
        or history["latest"] > today
        or history["balance"] != account.current_balance
    ):
        raise ValidationError({field: "Проверьте историю и остаток счёта."})
    if not history["opening"] <= day <= today:
        raise ValidationError({"effective_date": "Укажите дату от открытия счёта до сегодня."})
    try:
        projected = parse_money(account.current_balance + delta)
    except ValidationError as error:
        raise ValidationError({"amount": "Остаток счёта выйдет за допустимые пределы."}) from error
    return BalancePreview(account.current_balance, projected)


def _project(budget: Budget, draft: _Draft, today: date, *, lock: bool) -> tuple[Account, Decimal]:
    check_revision(budget, draft.revision)
    accounts = budget.accounts.filter(archived_at__isnull=True)
    if lock:
        accounts = accounts.select_for_update()
    account = get_object_or_404(accounts, pk=draft.account_id)
    preview = project_balance(account, draft.day, today, draft.amount)
    # Catalogue writes take the same budget lock. These references are read-only.
    if draft.category_id is not None:
        categories = budget.expense_categories.filter(
            Q(parent__isnull=True) | Q(parent__budget=budget, parent__parent__isnull=True),
            archived_at__isnull=True,
            parent__archived_at__isnull=True,
        )
        get_object_or_404(categories, pk=draft.category_id)
    if draft.income_source_id is not None:
        get_object_or_404(
            budget.income_sources, pk=draft.income_source_id, archived_at__isnull=True
        )
    return account, preview.projected_balance


def _expense_preview(
    budget: Budget, draft: _Draft, today: date, current: Decimal, projected: Decimal
) -> ExpensePreview:
    token = None
    if projected < 0 and draft.category_id is not None:
        data = [
            budget.owner_id,
            budget.pk,
            budget.revision,
            today.isoformat(),
            str(draft.key),
            draft.digest(),
            format(current, ".2f"),
            format(projected, ".2f"),
        ]
        token = Signer(salt="transactions.overdraft").signature(json.dumps(data))
    return ExpensePreview(current, projected, token)


def lock_budget(user: User | AnonymousUser) -> Budget:
    try:
        return Budget.objects.select_for_update(of=("self",)).get(
            owner_id=user.pk, owner__is_active=True
        )
    except Budget.DoesNotExist:
        raise PermissionDenied from None


def saved_result_id(budget: Budget, key: UUID, action: SubmissionAction, digest: str) -> int | None:
    saved = budget.submissions.filter(key=key).first()
    if saved is None:
        return None
    if saved.action != action or saved.digest != digest:
        raise ValidationError({"submission_key": "Ключ уже использован для другой операции."})
    return saved.result_id


def finish_posting(
    budget: Budget, key: UUID, action: SubmissionAction, digest: str, result_id: int
) -> None:
    budget.revision += 1
    budget.save(update_fields=["revision"])
    Submission.objects.create(
        budget=budget, key=key, action=action, digest=digest, result_id=result_id
    )


def require_confirmation(expected: str | None, confirmation: str | None, message: str) -> None:
    if expected is None and confirmation is None:
        return
    if not (
        expected
        and isinstance(confirmation, str)
        and confirmation.isascii()
        and constant_time_compare(expected, confirmation)
    ):
        raise ValidationError({"confirmation": message})


@transaction.atomic(durable=True)
def _post(
    user: User | AnonymousUser, draft: _Draft, confirmation: str | None = None
) -> AccountMovement:
    _validate(user, draft)
    if draft.action == SubmissionAction.EXPENSE and draft.category_id is None:
        raise ValidationError({"category_id": "Выберите категорию."})
    budget = lock_budget(user)
    digest = draft.digest()
    result_id = saved_result_id(budget, draft.key, draft.action, digest)
    if result_id is not None:
        try:
            return AccountMovement.objects.get(
                account__budget=budget, pk=result_id, movement_type=draft.action
            )
        except AccountMovement.DoesNotExist:
            raise ValidationError({"submission_key": "Сохранённая операция недоступна."}) from None

    today = budget.local_date()
    account, projected = _project(budget, draft, today, lock=True)
    if draft.action == SubmissionAction.EXPENSE:
        expected = _expense_preview(
            budget, draft, today, account.current_balance, projected
        ).confirmation
        require_confirmation(expected, confirmation, "Проверьте остаток и подтвердите расход.")

    movement = AccountMovement.objects.create(
        account=account,
        movement_type=draft.action,
        amount=draft.amount,
        effective_date=draft.day,
        effective_time=draft.clock,
        income_source_id=draft.income_source_id,
        comment=draft.comment,
    )
    if draft.action == SubmissionAction.EXPENSE:
        ExpenseLine.objects.create(
            movement=movement, category_id=draft.category_id, amount=-draft.amount
        )
    account.current_balance = projected
    account.save(update_fields=["current_balance", "updated_at"])
    finish_posting(budget, draft.key, draft.action, digest, movement.pk)
    return movement


def post_income(
    user: User | AnonymousUser,
    *,
    account_id: int,
    amount: Decimal | str | int,
    effective_date: date,
    effective_time: time,
    submission_key: UUID,
    revision: int,
    income_source_id: int | None = None,
    comment: str = "",
) -> AccountMovement:
    draft = _Draft(
        SubmissionAction.INCOME,
        account_id,
        positive_amount(amount),
        effective_date,
        effective_time,
        submission_key,
        revision,
        comment,
        income_source_id=income_source_id,
    )
    return _post(user, draft)


def preview_income(
    user: User | AnonymousUser,
    *,
    account_id: int,
    amount: Decimal | str | int,
    effective_date: date,
    effective_time: time,
    submission_key: UUID,
    revision: int,
    income_source_id: int | None = None,
    comment: str = "",
) -> BalancePreview:
    draft = _Draft(
        SubmissionAction.INCOME,
        account_id,
        positive_amount(amount),
        effective_date,
        effective_time,
        submission_key,
        revision,
        comment,
        income_source_id=income_source_id,
    )
    _validate(user, draft)
    budget = get_budget(user)
    account, projected = _project(budget, draft, budget.local_date(), lock=False)
    return BalancePreview(account.current_balance, projected)


def preview_expense(
    user: User | AnonymousUser,
    *,
    account_id: int,
    amount: Decimal | str | int,
    effective_date: date,
    effective_time: time,
    submission_key: UUID,
    revision: int,
    category_id: int | None = None,
    comment: str = "",
) -> ExpensePreview:
    """Allow a live balance before category selection, without issuing confirmation."""
    draft = _Draft(
        SubmissionAction.EXPENSE,
        account_id,
        -positive_amount(amount),
        effective_date,
        effective_time,
        submission_key,
        revision,
        comment,
        category_id=category_id,
    )
    _validate(user, draft)
    budget = get_budget(user)
    today = budget.local_date()
    account, projected = _project(budget, draft, today, lock=False)
    return _expense_preview(budget, draft, today, account.current_balance, projected)


def post_expense(
    user: User | AnonymousUser,
    *,
    account_id: int,
    amount: Decimal | str | int,
    effective_date: date,
    effective_time: time,
    submission_key: UUID,
    revision: int,
    category_id: int,
    comment: str = "",
    confirmation: str | None = None,
) -> AccountMovement:
    draft = _Draft(
        SubmissionAction.EXPENSE,
        account_id,
        -positive_amount(amount),
        effective_date,
        effective_time,
        submission_key,
        revision,
        comment,
        category_id=category_id,
    )
    return _post(user, draft, confirmation)
