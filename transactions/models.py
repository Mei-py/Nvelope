from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import F, Q

from accounts.models import DIGEST_PATTERN, MAX_MONEY, AccountMovement, MovementType
from accounts.validators import parse_money
from categories.models import ExpenseCategory
from shared.models import TimestampedModel


class ExpenseLine(TimestampedModel):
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
    envelope = models.ForeignKey(
        "envelopes.Envelope",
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
                condition=Q(category__isnull=False, envelope__isnull=True, subcategory__isnull=True)
                | Q(category__isnull=True, envelope__isnull=False),
                name="expense_one_classification",
            ),
            # Replace this unique index with a regular index when split purchases ship.
            models.UniqueConstraint(fields=["movement"], name="expense_one_line_per_movement"),
            models.CheckConstraint(
                condition=Q(amount__gt=0, amount__lte=MAX_MONEY), name="expense_line_valid_amount"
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
        if self.envelope_id:
            from envelopes.models import Envelope

            envelopes = Envelope.objects.filter(budget_id=budget_id, pk=self.envelope_id)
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
