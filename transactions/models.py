from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import F, Q
from django.db.models.lookups import Exact

from accounts.models import DIGEST_PATTERN, MAX_MONEY, AccountMovement, MovementType
from accounts.validators import parse_money
from categories.models import ExpenseCategory
from shared.models import TimestampedModel


class ExpenseLine(TimestampedModel):
    occurrence = models.ForeignKey(
        "envelopes.PaymentOccurrence",
        related_name="expense_lines",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    movement = models.ForeignKey(
        AccountMovement, on_delete=models.PROTECT, related_name="expense_lines", db_index=False
    )
    category = models.ForeignKey(
        ExpenseCategory,
        on_delete=models.PROTECT,
        related_name="expense_lines",
        null=True,
        blank=True,
    )
    outside_budget = models.BooleanField(default=False)
    deferred = models.BooleanField(default=False)
    envelope = models.ForeignKey(
        "envelopes.Envelope",
        on_delete=models.PROTECT,
        related_name="expense_lines",
        null=True,
        blank=True,
    )
    envelope_version = models.ForeignKey(
        "envelopes.EnvelopeVersion",
        on_delete=models.PROTECT,
        related_name="expense_lines",
        null=True,
        blank=True,
    )
    subcategory = models.ForeignKey(
        "envelopes.EnvelopeSubcategory",
        on_delete=models.PROTECT,
        related_name="expense_lines",
        null=True,
        blank=True,
    )
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(occurrence__isnull=True)
                | Q(envelope__isnull=False, outside_budget=False),
                name="expense_payment_needs_envelope",
            ),
            models.CheckConstraint(
                condition=Q(category__isnull=False, envelope__isnull=True, subcategory__isnull=True)
                | Q(category__isnull=True, envelope__isnull=False),
                name="expense_one_classification",
            ),
            # Replace this unique index with a regular index when split purchases ship.
            models.UniqueConstraint(fields=["movement"], name="expense_one_line_per_movement"),
            models.CheckConstraint(
                condition=Q(amount__gt=0, amount__lte=MAX_MONEY), name="expense_line_valid_amount"
            ),
            models.CheckConstraint(
                condition=Q(envelope_version__isnull=True) | Q(envelope__isnull=False),
                name="expense_version_needs_envelope",
            ),
            models.CheckConstraint(
                condition=Q(deferred=False) | Q(envelope__isnull=False, outside_budget=False),
                name="expense_deferral_needs_debit",
            ),
        ]

    def __str__(self) -> str:
        return f"Expense line {self.pk}"

    def clean_fields(self, exclude: set[str] | None = None) -> None:
        if not exclude or "amount" not in exclude:
            try:
                self.amount = parse_money(self.amount)
            except ValidationError as error:
                raise ValidationError({"amount": error}) from error
        super().clean_fields(exclude=exclude)

    def clean(self) -> None:
        # Django also calls clean() after a field failed validation.
        if not isinstance(self.movement_id, int) or not (self.category_id or self.envelope_id):
            return
        movement = (
            AccountMovement.objects.filter(pk=self.movement_id, movement_type=MovementType.EXPENSE)
            .values("account__budget_id", "amount")
            .first()
        )
        if movement is None:
            raise ValidationError({"movement": "Выберите расход."})
        if (
            isinstance(self.amount, Decimal)
            and self.amount.is_finite()
            and self.amount != -movement["amount"]
        ):
            raise ValidationError({"amount": "Сумма должна совпадать с суммой списания."})

        budget_id = movement["account__budget_id"]
        if self.occurrence_id:
            from envelopes.models import PaymentOccurrence

            choices = PaymentOccurrence.objects.filter(
                pk=self.occurrence_id, schedule__budget_id=budget_id
            )
            # Keep historical links after the schedule is reassigned or detached.
            if (
                self._state.adding
                or not ExpenseLine.objects.filter(
                    pk=self.pk, occurrence_id=self.occurrence_id, envelope_id=self.envelope_id
                ).exists()
            ):
                choices = choices.filter(schedule__envelope_id=self.envelope_id, cancelled=False)
            if not self.envelope_id or not choices.exists():
                raise ValidationError({"occurrence": "Проверьте выбранный платёж."})
        if self.envelope_id:
            from envelopes.models import Envelope

            envelopes = Envelope.objects.filter(budget_id=budget_id, pk=self.envelope_id)
            if self.envelope_version_id:
                envelopes = envelopes.filter(versions__pk=self.envelope_version_id)
            elif self._state.adding:
                raise ValidationError({"envelope_version": "Укажите версию конверта."})
            if self.subcategory_id:
                envelopes = envelopes.filter(subcategories__pk=self.subcategory_id)
            if self.category_id or not envelopes.exists():
                raise ValidationError("Проверьте конверт и категорию.")
            return
        categories = ExpenseCategory.objects.filter(
            pk=self.category_id, budget_id=budget_id
        ).filter(
            Q(parent__isnull=True) | Q(parent__budget_id=budget_id, parent__parent__isnull=True)
        )
        if not categories.filter(
            archived_at__isnull=True, parent__archived_at__isnull=True
        ).exists():
            # A historical expense may keep its archived category during an edit.
            if (
                self._state.adding
                or not categories.filter(
                    expense_lines__pk=self.pk, expense_lines__movement_id=self.movement_id
                ).exists()
            ):
                raise ValidationError({"category": "Выберите активную категорию своего бюджета."})

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)


class Transfer(TimestampedModel):
    outgoing = models.OneToOneField(
        AccountMovement, on_delete=models.PROTECT, related_name="outgoing_transfer"
    )
    incoming = models.OneToOneField(
        AccountMovement, on_delete=models.PROTECT, related_name="incoming_transfer"
    )
    fee = models.OneToOneField(
        AccountMovement,
        on_delete=models.PROTECT,
        related_name="fee_transfer",
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(outgoing=F("incoming"))
                & ~Q(fee=F("outgoing"))
                & ~Q(fee=F("incoming")),
                name="transfer_distinct_movements",
            ),
        ]

    def __str__(self) -> str:
        return f"Transfer {self.pk}"

    def clean(self) -> None:
        roles = {
            "outgoing": (self.outgoing_id, MovementType.TRANSFER_OUT),
            "incoming": (self.incoming_id, MovementType.TRANSFER_IN),
        }
        if self.fee_id is not None:
            roles["fee"] = (self.fee_id, MovementType.TRANSFER_FEE)

        # Re-read persisted rows together. Cached relations may predate an edit or archive.
        ids = [pk for pk, _ in roles.values() if isinstance(pk, int)]
        if len(ids) != len(roles):
            raise ValidationError("Укажите движения перевода.")
        movements = (
            AccountMovement.objects.select_related("account")
            .filter(account__archived_at__isnull=True, expense_lines__isnull=True)
            .in_bulk(ids)
        )
        for field, (pk, kind) in roles.items():
            if pk not in movements or movements[pk].movement_type != kind:
                raise ValidationError({field: "Недопустимое движение для перевода."})

        outgoing = movements[self.outgoing_id]
        incoming = movements[self.incoming_id]
        if outgoing.account_id == incoming.account_id:
            raise ValidationError({"incoming": "Выберите другой счёт для зачисления."})
        if outgoing.account.budget_id != incoming.account.budget_id:
            raise ValidationError({"incoming": "Счета должны принадлежать одному бюджету."})
        if self.pk is not None and (
            Transfer.objects.filter(pk=self.pk)
            .exclude(outgoing__account__budget_id=outgoing.account.budget_id)
            .exists()
        ):
            raise ValidationError("Нельзя перенести перевод в другой бюджет.")
        if outgoing.amount != -incoming.amount:
            raise ValidationError({"incoming": "Суммы списания и зачисления должны совпадать."})
        if self.fee_id is not None and movements[self.fee_id].account_id != outgoing.account_id:
            raise ValidationError({"fee": "Комиссия списывается со счёта отправителя."})
        if len({(m.effective_date, m.effective_time) for m in movements.values()}) != 1:
            raise ValidationError("Дата и время всех движений перевода должны совпадать.")

    def save(self, **kwargs: Any) -> None:
        # Persist the same complete set of links that clean() validates.
        if kwargs.get("update_fields") is not None:
            raise ValidationError("Сохраняйте все движения перевода вместе.")
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(**kwargs)


class SubmissionAction(models.TextChoices):
    INCOME = "income", "Доход"
    EXPENSE = "expense", "Расход"
    TRANSFER = "transfer", "Перевод"
    RECONCILIATION = "reconciliation", "Сверка баланса"
    ALLOCATION = "allocation", "Распределение"
    OPENING_SAVINGS = "opening_savings", "Начальные накопления"
    REALLOCATION = "reallocation", "Перераспределение"


class Submission(models.Model):
    budget = models.ForeignKey(
        "budgets.Budget", on_delete=models.PROTECT, related_name="submissions"
    )
    key = models.UUIDField()
    digest = models.CharField(max_length=64, validators=[RegexValidator(DIGEST_PATTERN)])
    action = models.CharField(max_length=32, choices=SubmissionAction)
    # Keep a retry record even if the original movement is later deleted.
    result_id = models.PositiveBigIntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["budget", "key"], name="submission_unique_budget_key"),
            models.CheckConstraint(
                condition=Q(digest__regex=DIGEST_PATTERN), name="submission_digest_format"
            ),
            models.CheckConstraint(
                condition=Q(action__in=SubmissionAction.values), name="submission_valid_action"
            ),
            models.CheckConstraint(condition=Q(result_id__gt=0), name="submission_positive_result"),
        ]

    def __str__(self) -> str:
        return f"Submission {self.pk}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)


class RevisionAction(models.TextChoices):
    CREATE = "create", "Создание"
    EDIT = "edit", "Исправление"
    DELETE = "delete", "Удаление"


def _snapshot_present(field: str) -> Q:
    # SQL NULL means absent. JSON null, arrays and scalars are not operation snapshots.
    kind = models.Func(field, function="jsonb_typeof", output_field=models.CharField())
    return Q(**{f"{field}__isnull": False}) & Q(Exact(kind, models.Value("object")))


class TransactionRevision(models.Model):
    """Private history independent of the lifetime of the live operation."""

    Action = RevisionAction
    budget = models.ForeignKey(
        "budgets.Budget", on_delete=models.PROTECT, related_name="transaction_revisions"
    )
    budget_revision = models.PositiveBigIntegerField()
    transaction_uuid = models.UUIDField()
    operation_kind = models.CharField(max_length=32, choices=MovementType)
    actor_id = models.PositiveBigIntegerField()
    recorded_at = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=16, choices=RevisionAction)
    schema_version = models.PositiveSmallIntegerField(default=1)
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["budget", "transaction_uuid", "budget_revision"],
                name="revision_one_per_operation",
            ),
            models.CheckConstraint(
                condition=Q(budget_revision__gt=0, actor_id__gt=0, schema_version__gt=0),
                name="revision_positive_identifiers",
            ),
            models.CheckConstraint(
                condition=Q(
                    operation_kind__in=[
                        MovementType.OPENING,
                        MovementType.INCOME,
                        MovementType.EXPENSE,
                        MovementType.TRANSFER_OUT,
                        MovementType.ADJUSTMENT,
                    ]
                ),
                name="revision_operation_root",
            ),
            models.CheckConstraint(
                condition=(
                    Q(action=RevisionAction.CREATE, before__isnull=True)
                    & _snapshot_present("after")
                )
                | (
                    Q(action=RevisionAction.EDIT)
                    & _snapshot_present("before")
                    & _snapshot_present("after")
                )
                | (
                    Q(action=RevisionAction.DELETE, after__isnull=True)
                    & _snapshot_present("before")
                ),
                name="revision_action_snapshots",
            ),
        ]
        indexes = [
            models.Index(
                fields=["recorded_at"],
                condition=Q(action=RevisionAction.DELETE),
                name="revision_deletion_time",
            ),
        ]

    def __str__(self) -> str:
        return f"Transaction revision {self.pk}"
