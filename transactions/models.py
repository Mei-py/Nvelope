from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q

from accounts.models import DIGEST_PATTERN, MAX_MONEY, AccountMovement, MovementType
from accounts.validators import parse_money
from categories.models import ExpenseCategory
from shared.models import TimestampedModel


class ExpenseLine(TimestampedModel):
    movement = models.ForeignKey(
        AccountMovement, on_delete=models.PROTECT, related_name="expense_lines", db_index=False
    )
    category = models.ForeignKey(
        ExpenseCategory, on_delete=models.PROTECT, related_name="expense_lines"
    )
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )

    class Meta:
        constraints = [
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
        if not isinstance(self.movement_id, int) or not isinstance(self.category_id, int):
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


class SubmissionAction(models.TextChoices):
    INCOME = "income", "Доход"
    EXPENSE = "expense", "Расход"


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
