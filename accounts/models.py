from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Length
from django.db.models.lookups import LessThanOrEqual

from shared.models import TimestampedModel
from shared.names import CANONICAL_NAME, normalize_name, normalized_name

from .validators import parse_money, validate_color, validate_icon


class AccountType(models.TextChoices):
    DEBIT = "debit", "Дебетовая карта"
    CASH = "cash", "Наличные"
    SAVINGS = "savings", "Накопительный счёт"
    OTHER = "other", "Другой"


class MovementType(models.TextChoices):
    OPENING = "opening", "Начальный остаток"


MAX_MONEY = Decimal("9999999999.99")
DIGEST_PATTERN = r"^[0-9a-f]{64}$"


class Account(TimestampedModel):
    budget = models.ForeignKey("budgets.Budget", on_delete=models.PROTECT, related_name="accounts")
    name = models.CharField(max_length=100)
    account_type = models.CharField(max_length=32, choices=AccountType)
    bank_name = models.CharField(max_length=150, blank=True, default="")
    comment = models.TextField(
        max_length=1000, validators=[MaxLengthValidator(1000)], blank=True, default=""
    )
    icon_id = models.CharField(max_length=64, validators=[validate_icon])
    color_id = models.CharField(max_length=2, validators=[validate_color])
    include_in_total = models.BooleanField()
    include_in_budget = models.BooleanField()
    is_default = models.BooleanField()
    current_balance = models.DecimalField(max_digits=12, decimal_places=2)
    creation_key = models.UUIDField()
    creation_digest = models.CharField(max_length=64, validators=[RegexValidator(DIGEST_PATTERN)])
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(account_type__in=AccountType.values), name="account_valid_type"
            ),
            models.CheckConstraint(
                condition=Q(archived_at__isnull=True) | Q(is_default=False),
                name="account_archived_not_default",
            ),
            models.UniqueConstraint(
                fields=["budget"],
                condition=Q(archived_at__isnull=True, is_default=True),
                name="account_one_active_default",
            ),
            models.UniqueConstraint(
                fields=["budget", "creation_key"], name="account_unique_creation_key"
            ),
            models.UniqueConstraint(
                "budget",
                normalized_name("name"),
                condition=Q(archived_at__isnull=True),
                name="account_unique_active_name",
            ),
            models.CheckConstraint(
                condition=Q(name__regex=CANONICAL_NAME),
                name="account_canonical_name",
            ),
            models.CheckConstraint(
                condition=LessThanOrEqual(Length("comment"), 1000), name="account_comment_limit"
            ),
            models.CheckConstraint(
                condition=Q(icon_id__regex=r"^[a-z0-9-]+$"), name="account_icon_format"
            ),
            models.CheckConstraint(
                condition=Q(color_id__regex=r"^[0-9]{2}$"), name="account_color_format"
            ),
            models.CheckConstraint(
                condition=Q(creation_digest__regex=DIGEST_PATTERN), name="account_digest_format"
            ),
            # PostgreSQL numeric NaN compares greater than every finite amount.
            models.CheckConstraint(
                condition=Q(current_balance__lte=MAX_MONEY), name="account_finite_balance"
            ),
        ]

    def __str__(self) -> str:
        return f"Account {self.pk}"

    def clean_fields(self, exclude: set[str] | None = None) -> None:
        exclude = exclude or set()
        if "name" not in exclude:
            try:
                self.name = normalize_name(self.name)
            except ValidationError as error:
                raise ValidationError({"name": error}) from error
        if "bank_name" not in exclude and self.bank_name:
            self.bank_name = self.bank_name.strip()
        if "current_balance" not in exclude:
            try:
                self.current_balance = parse_money(self.current_balance)
            except ValidationError as error:
                raise ValidationError({"current_balance": error}) from error
        super().clean_fields(exclude=exclude)

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)


class AccountMovement(TimestampedModel):
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="movements")
    movement_type = models.CharField(max_length=32, choices=MovementType)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    effective_date = models.DateField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(movement_type__in=MovementType.values), name="movement_valid_type"
            ),
            models.CheckConstraint(
                condition=Q(amount__gte=0, amount__lte=MAX_MONEY), name="movement_valid_amount"
            ),
            models.UniqueConstraint(
                fields=["account"],
                condition=Q(movement_type=MovementType.OPENING),
                name="movement_one_opening",
            ),
        ]

    def __str__(self) -> str:
        return f"Account movement {self.pk}"

    def clean_fields(self, exclude: set[str] | None = None) -> None:
        if not exclude or "amount" not in exclude:
            try:
                self.amount = parse_money(self.amount)
            except ValidationError as error:
                raise ValidationError({"amount": error}) from error
        super().clean_fields(exclude=exclude)

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)
