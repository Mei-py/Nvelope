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
from django.db.models import Q, Value
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from accounts.confirmations import preview_funding
from accounts.models import Account, AccountMovement
from accounts.services import check_account_journal
from accounts.validators import parse_money
from budgets.models import Budget
from budgets.selectors import get_budget
from envelopes.forms import EnvelopeForm
from envelopes.funding import current_version, funding_preview, record_purchase
from envelopes.models import EnvelopeSubcategory
from envelopes.services import EnvelopeDraft, create_locked_envelope
from envelopes.subcategories import TAKEN
from shared.names import normalized_name

from .bill_payments import purchase_payment
from .models import ExpenseLine, Submission, SubmissionAction
from .revisions import record_revision


@dataclass(frozen=True)
class BalancePreview:
    current_balance: Decimal
    projected_balance: Decimal


@dataclass(frozen=True)
class IncomePreview(BalancePreview):
    free_before: Decimal
    free_after: Decimal
    gap_before: Decimal
    gap_after: Decimal


@dataclass(frozen=True)
class ExpensePreview(BalancePreview):
    confirmation: str | None
    funding: dict | None = None
    payment: dict | None = None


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

    envelope_id: int | None = None
    subcategory_id: int | None = None
    new_subcategory: dict | None = None
    new_envelope: dict | None = None
    use_free: bool = False
    defer_coverage: bool = False
    contributions: dict[int, Decimal] | None = None
    confirm_required: bool = False
    occurrence_id: int | None = None
    remainder: str = ""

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
        if self.envelope_id or self.new_envelope or self.subcategory_id or self.use_free:
            data.extend(
                [
                    self.envelope_id,
                    self.subcategory_id,
                    sorted((self.new_envelope or {}).items()),
                    self.use_free,
                ]
            )
        if self.new_subcategory is not None:
            data.append(sorted(self.new_subcategory.items()))
        if self.contributions is not None:
            data.append(
                [
                    "sources",
                    sorted((pk, format(v, ".2f")) for pk, v in self.contributions.items()),
                    self.confirm_required,
                ]
            )
        if self.defer_coverage:
            data.append("defer_coverage")
        if self.occurrence_id is not None:
            data.append(["payment", self.occurrence_id, self.remainder])
        return hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


def new_submission_key() -> UUID:
    """Keep this key until the draft succeeds or is discarded."""
    return uuid4()


def _contributions(values: dict | None) -> dict[int, Decimal] | None:
    if values is None:
        return None
    if not isinstance(values, dict) or any(
        type(pk) is not int or not 0 <= pk < 2**63 for pk in values
    ):
        raise ValidationError("Проверьте источники покрытия.")
    return {pk: positive_amount(value, "contributions") for pk, value in values.items()}


def _validate(user: User | AnonymousUser, draft: _Draft) -> None:
    if (
        type(draft.defer_coverage) is not bool
        or type(draft.confirm_required) is not bool
        or (draft.confirm_required and not draft.contributions)
        or (
            draft.contributions is not None
            and (
                draft.use_free
                or draft.defer_coverage
                or not (draft.envelope_id or draft.new_envelope)
            )
        )
        or type(draft.use_free) is not bool
        or (draft.defer_coverage and draft.use_free)
        or (
            (draft.defer_coverage or draft.use_free)
            and not (draft.envelope_id or draft.new_envelope)
        )
    ):
        raise ValidationError("Выберите один способ покрытия расхода.")
    ids = [draft.account_id]
    if draft.category_id is not None:
        ids.append(draft.category_id)
    if draft.income_source_id is not None:
        ids.append(draft.income_source_id)
    if draft.remainder not in ("", "later", "close") or (
        draft.remainder and not draft.occurrence_id
    ):
        raise ValidationError("Проверьте решение по остатку платежа.")
    if draft.occurrence_id and (not draft.envelope_id or draft.new_envelope):
        raise ValidationError("Выберите конверт для платежа.")
    for reference in (draft.envelope_id, draft.subcategory_id, draft.occurrence_id):
        if reference is not None:
            ids.append(reference)
    if draft.category_id is not None and (
        draft.envelope_id or draft.subcategory_id or draft.new_envelope
    ):
        raise ValidationError("Выберите одно назначение расхода.")
    child = draft.new_subcategory
    if child is not None and (
        draft.subcategory_id is not None
        or not (draft.envelope_id or draft.new_envelope)
        or not isinstance(child, dict)
        or set(child) != {"name", "icon_id"}
        or not all(isinstance(value, str) and "\x00" not in value for value in child.values())
    ):
        raise ValidationError(
            {"new_subcategory": "Проверьте данные категории и выберите один конверт."}
        )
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
    opening = check_account_journal(account, today, field)
    if not opening <= day <= today:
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


def _purchase_funding(budget: Budget, draft: _Draft) -> dict | None:
    if draft.envelope_id is None and draft.new_envelope is None and draft.subcategory_id is None:
        return None
    return funding_preview(
        budget,
        -draft.amount,
        draft.envelope_id,
        draft.subcategory_id,
        new=draft.new_envelope is not None,
        use_free=draft.use_free,
        defer_coverage=draft.defer_coverage,
        contributions=draft.contributions,
        confirm_required=draft.confirm_required,
    )


def _inline_child(draft: _Draft) -> EnvelopeSubcategory | None:
    # Called after funding_preview has checked the parent against this budget.
    if draft.new_subcategory is None:
        return None
    child = EnvelopeSubcategory(envelope_id=draft.envelope_id, **draft.new_subcategory)
    try:
        child.full_clean(exclude={"envelope"}, validate_unique=False, validate_constraints=False)
    except ValidationError as error:
        raise ValidationError({"new_subcategory": error.messages}) from error
    if (
        draft.envelope_id
        and EnvelopeSubcategory.objects.filter(envelope_id=draft.envelope_id, archived_at=None)
        .alias(key=normalized_name("name"))
        .filter(key=normalized_name(Value(child.name)))
        .exists()
    ):
        raise ValidationError({"new_subcategory": TAKEN})
    return child


def _inline_envelope(budget: Budget, values: dict) -> int:
    form = EnvelopeForm({**values, "revision": str(budget.revision)})
    if not form.is_valid():
        raise ValidationError(
            {"new_envelope": [msg for errors in form.errors.values() for msg in errors]}
        )
    fields = (
        "name",
        "envelope_type",
        "icon_id",
        "color_id",
        "description",
        "target_amount",
        "deadline",
    )
    draft = EnvelopeDraft(**{field: form.cleaned_data[field] for field in fields})
    return create_locked_envelope(budget, draft, at=timezone.now()).pk


def _expense_preview(
    budget: Budget, draft: _Draft, today: date, current: Decimal, projected: Decimal
) -> ExpensePreview:
    token = None
    if projected < 0 and (draft.category_id or draft.envelope_id or draft.new_envelope):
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
            owner_id=user.pk, owner__is_active=True, free_funds_started_at__isnull=False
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
    user: User | AnonymousUser,
    draft: _Draft,
    confirmation: str | None = None,
    *,
    retry_only: bool = False,
) -> AccountMovement:
    _validate(user, draft)
    if (
        draft.action == SubmissionAction.EXPENSE
        and draft.category_id is None
        and not (draft.envelope_id or draft.new_envelope)
    ):
        raise ValidationError({"envelope_id": "Выберите конверт."})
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

    if retry_only:
        raise ValidationError({"envelope_id": "Для нового расхода выберите конверт."})
    if (
        draft.category_id is not None
        and budget.expense_categories.filter(legacy_map__isnull=False).exists()
    ):
        raise ValidationError({"envelope_id": "После переноса выберите конверт."})
    today = budget.local_date()
    account, projected = _project(budget, draft, today, lock=True)
    if draft.action == SubmissionAction.EXPENSE:
        expected = _expense_preview(
            budget, draft, today, account.current_balance, projected
        ).confirmation
        require_confirmation(expected, confirmation, "Проверьте остаток и подтвердите расход.")

    funding = _purchase_funding(budget, draft)
    if funding and not funding["can_save"]:
        raise ValidationError("Выберите, покрыть расход сейчас или позже.")
    if draft.occurrence_id:
        purchase_payment(
            budget,
            draft.occurrence_id,
            draft.envelope_id,
            -draft.amount,
            draft.remainder,
            save=True,
        )
    child = _inline_child(draft)
    envelope_id = (
        _inline_envelope(budget, draft.new_envelope) if draft.new_envelope else draft.envelope_id
    )
    if child is not None:
        child.envelope_id = envelope_id
        child.save()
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
        line = ExpenseLine.objects.create(
            movement=movement,
            occurrence_id=draft.occurrence_id,
            envelope_version=current_version(budget, envelope_id) if envelope_id else None,
            deferred=bool(funding and funding["addition"] < funding["needed"]),
            category_id=draft.category_id,
            envelope_id=envelope_id,
            subcategory_id=child.pk if child is not None else draft.subcategory_id,
            amount=-draft.amount,
        )
        if funding:
            record_purchase(budget, line, funding["addition"], funding["contributions"])
    account.current_balance = projected
    account.save(update_fields=["current_balance", "updated_at"])
    record_revision(budget, movement)
    finish_posting(budget, draft.key, draft.action, digest, movement.pk)
    movement.newly_posted = True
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
) -> IncomePreview:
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
    funding = preview_funding(budget, draft.amount)
    return IncomePreview(
        account.current_balance,
        projected,
        funding.before.free,
        funding.after.free,
        funding.before.gap,
        funding.after.gap,
    )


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
    envelope_id: int | None = None,
    subcategory_id: int | None = None,
    new_subcategory: dict | None = None,
    new_envelope: dict | None = None,
    use_free: bool = False,
    defer_coverage: bool = False,
    contributions: dict[int, Decimal] | None = None,
    confirm_required: bool = False,
    occurrence_id: int | None = None,
    remainder: str = "",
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
        envelope_id=envelope_id,
        subcategory_id=subcategory_id,
        new_envelope=new_envelope,
        new_subcategory=new_subcategory,
        use_free=use_free,
        defer_coverage=defer_coverage,
        contributions=_contributions(contributions),
        confirm_required=confirm_required,
        occurrence_id=occurrence_id,
        remainder=remainder,
    )
    _validate(user, draft)
    budget = get_budget(user)
    today = budget.local_date()
    account, projected = _project(budget, draft, today, lock=False)
    preview = _expense_preview(budget, draft, today, account.current_balance, projected)
    funding = _purchase_funding(budget, draft)
    _inline_child(draft)
    payment = purchase_payment(
        budget, draft.occurrence_id, draft.envelope_id, -draft.amount, draft.remainder, save=False
    )
    if funding and payment and not payment["ready"]:
        funding["can_save"] = False
    return ExpensePreview(
        preview.current_balance,
        preview.projected_balance,
        preview.confirmation,
        funding,
        payment,
    )


def post_expense(
    user: User | AnonymousUser,
    *,
    retry_only: bool = False,
    account_id: int,
    amount: Decimal | str | int,
    effective_date: date,
    effective_time: time,
    submission_key: UUID,
    revision: int,
    category_id: int | None = None,
    envelope_id: int | None = None,
    subcategory_id: int | None = None,
    new_subcategory: dict | None = None,
    new_envelope: dict | None = None,
    use_free: bool = False,
    defer_coverage: bool = False,
    contributions: dict[int, Decimal] | None = None,
    confirm_required: bool = False,
    occurrence_id: int | None = None,
    remainder: str = "",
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
        envelope_id=envelope_id,
        subcategory_id=subcategory_id,
        new_envelope=new_envelope,
        new_subcategory=new_subcategory,
        use_free=use_free,
        defer_coverage=defer_coverage,
        contributions=_contributions(contributions),
        confirm_required=confirm_required,
        occurrence_id=occurrence_id,
        remainder=remainder,
    )
    return _post(user, draft, confirmation, retry_only=retry_only)
