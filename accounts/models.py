from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, RegexValidator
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
    INCOME = "income", "Доход"
    EXPENSE = "expense", "Расход"
    TRANSFER_OUT = "transfer_out", "Исходящий перевод"
    TRANSFER_IN = "transfer_in", "Входящий перевод"
    TRANSFER_FEE = "transfer_fee", "Комиссия за перевод"


CREDIT_TYPES = (MovementType.INCOME, MovementType.TRANSFER_IN)
DEBIT_TYPES = (MovementType.EXPENSE, MovementType.TRANSFER_OUT, MovementType.TRANSFER_FEE)
NO_COMMENT_TYPES = (MovementType.TRANSFER_IN, MovementType.TRANSFER_FEE)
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
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    effective_date = models.DateField()
    effective_time = models.TimeField(null=True, blank=True)
    income_source = models.ForeignKey(
        "categories.IncomeSource",
        on_delete=models.PROTECT,
        related_name="movements",
        null=True,
        blank=True,
    )
    comment = models.TextField(
        max_length=1000, validators=[MaxLengthValidator(1000)], blank=True, default=""
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(movement_type__in=MovementType.values), name="movement_valid_type"
            ),
            models.CheckConstraint(
                condition=Q(amount__lte=MAX_MONEY)
                & (
                    Q(movement_type=MovementType.OPENING, amount__gte=0)
                    | Q(movement_type__in=CREDIT_TYPES, amount__gt=0)
                    | Q(movement_type__in=DEBIT_TYPES, amount__lt=0)
                ),
                name="movement_valid_amount",
            ),
            models.CheckConstraint(
                condition=Q(movement_type=MovementType.OPENING, effective_time__isnull=True)
                | (~Q(movement_type=MovementType.OPENING) & Q(effective_time__isnull=False)),
                name="movement_valid_time",
            ),
            models.CheckConstraint(
                condition=Q(movement_type=MovementType.INCOME) | Q(income_source__isnull=True),
                name="movement_valid_source",
            ),
            models.CheckConstraint(
                condition=~Q(movement_type__in=NO_COMMENT_TYPES) | Q(comment=""),
                name="movement_transfer_comment",
            ),
            models.CheckConstraint(
                condition=LessThanOrEqual(Length("comment"), 1000), name="movement_comment_limit"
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
                if self.movement_type == MovementType.OPENING and self.amount < 0:
                    raise ValidationError("Начальный остаток не может быть отрицательным.")
                if self.movement_type in CREDIT_TYPES and self.amount <= 0:
                    raise ValidationError("Зачисление должно быть больше нуля.")
                if self.movement_type in DEBIT_TYPES and self.amount >= 0:
                    raise ValidationError("Списание должно быть отрицательным.")
            except ValidationError as error:
                raise ValidationError({"amount": error}) from error
        super().clean_fields(exclude=exclude)

    def clean(self) -> None:
        if self.movement_type in NO_COMMENT_TYPES and self.comment:
            raise ValidationError({"comment": "Укажите комментарий в исходящем переводе."})
        if self.movement_type == MovementType.OPENING:
            if self.effective_time is not None:
                raise ValidationError(
                    {"effective_time": "Для начального остатка время не требуется."}
                )
        elif self.effective_time is None:
            raise ValidationError({"effective_time": "Укажите время операции."})

        if self.pk is not None:
            target_budget = Account.objects.filter(pk=self.account_id).values("budget_id")
            if (
                AccountMovement.objects.filter(pk=self.pk)
                .exclude(account__budget_id__in=target_budget)
                .exists()
            ):
                raise ValidationError({"account": "Нельзя перенести операцию в другой бюджет."})

        if self.income_source_id is None:
            return
        if self.movement_type != MovementType.INCOME:
            raise ValidationError({"income_source": "Источник можно указать только для дохода."})
        # A cached related object can predate an archive or ownership change.
        try:
            archived_at = (
                Account.objects.filter(
                    pk=self.account_id, budget__income_sources__pk=self.income_source_id
                )
                .values_list("budget__income_sources__archived_at", flat=True)
                .get()
            )
        except Account.DoesNotExist as error:
            raise ValidationError(
                {"income_source": "Источник должен принадлежать бюджету счёта."}
            ) from error
        if archived_at is not None and (
            self._state.adding
            or not AccountMovement.objects.filter(
                pk=self.pk, income_source_id=self.income_source_id
            ).exists()
        ):
            raise ValidationError({"income_source": "Выберите активный источник дохода."})

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)
