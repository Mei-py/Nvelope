"""Bill definitions and materialized due dates. Expenses remain the sole payment journal."""

from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from shared.models import TimestampedModel
from shared.money import MAX_MONEY, parse_money
from shared.names import CANONICAL_NAME, normalize_name

ZERO = Decimal("0.00")


class PaymentFrequency(models.TextChoices):
    ONCE = "once", "Не повторять"
    MONTHLY = "monthly", "Ежемесячно"


def _rules(prefix: str) -> list[models.CheckConstraint]:
    return [
        models.CheckConstraint(condition=Q(name__regex=CANONICAL_NAME), name=f"{prefix}_name"),
        models.CheckConstraint(
            condition=Q(frequency__in=PaymentFrequency.values), name=f"{prefix}_frequency"
        ),
        models.CheckConstraint(condition=Q(monthly_day__range=(1, 31)), name=f"{prefix}_day"),
    ]


class PaymentSchedule(TimestampedModel):
    budget = models.ForeignKey(
        "budgets.Budget", on_delete=models.PROTECT, related_name="payment_schedules"
    )
    envelope = models.ForeignKey(
        "envelopes.Envelope",
        on_delete=models.PROTECT,
        related_name="payment_schedules",
        blank=True,
        null=True,
    )
    name = models.CharField(max_length=100)
    frequency = models.CharField(max_length=7, choices=PaymentFrequency)
    start_date = models.DateField()
    # Permanent identity anchor. Revised due days live on the versions.
    monthly_day = models.PositiveSmallIntegerField()
    end_date = models.DateField(blank=True, null=True)

    class Meta:
        constraints = [
            *_rules("bill_schedule"),
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gte=models.F("start_date")),
                name="bill_valid_end",
            ),
        ]

    def __str__(self) -> str:
        return f"Payment schedule {self.pk}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.name = normalize_name(self.name)
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)

    def clean(self) -> None:
        if self.envelope_id:
            from .models import Envelope, EnvelopeType

            if not Envelope.objects.filter(
                pk=self.envelope_id,
                budget_id=self.budget_id,
                archived_at__isnull=True,
                envelope_type__in=[
                    EnvelopeType.REQUIRED,
                    EnvelopeType.EVERYDAY,
                    EnvelopeType.DISCRETIONARY,
                ],
            ).exists():
                raise ValidationError({"envelope": "Выберите доступный конверт для платежа."})


class PaymentScheduleVersion(TimestampedModel):
    schedule = models.ForeignKey(PaymentSchedule, on_delete=models.PROTECT, related_name="versions")
    effective_date = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    name = models.CharField(max_length=100)
    monthly_day = models.PositiveSmallIntegerField()
    frequency = models.CharField(max_length=7, choices=PaymentFrequency)

    class Meta:
        constraints = [
            *_rules("bill_version"),
            models.CheckConstraint(
                condition=Q(amount__gt=0, amount__lte=MAX_MONEY), name="bill_positive_amount"
            ),
            models.UniqueConstraint(
                fields=["schedule", "effective_date"], name="bill_version_start"
            ),
            models.UniqueConstraint(fields=["schedule", "id"], name="bill_version_identity"),
        ]

    def __str__(self) -> str:
        return f"Payment version {self.pk}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.name = normalize_name(self.name)
        self.amount = parse_money(self.amount)
        if self.amount <= ZERO:
            raise ValidationError("Введите сумму больше нуля.")
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)


class PaymentOccurrence(TimestampedModel):
    schedule = models.ForeignKey(
        PaymentSchedule, on_delete=models.PROTECT, related_name="occurrences"
    )
    version = models.ForeignKey(
        PaymentScheduleVersion, on_delete=models.PROTECT, related_name="occurrences"
    )
    original_due_date = models.DateField()
    revised_date = models.DateField(null=True, blank=True)
    individual_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    individual_name = models.CharField(max_length=100, blank=True, default="")
    cancelled = models.BooleanField(default=False)
    cancelled_by_frequency = models.BooleanField(default=False)
    closed_for_less = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "original_due_date"], name="bill_one_per_date"
            ),
            models.CheckConstraint(
                condition=Q(cancelled_by_frequency=False) | Q(cancelled=True),
                name="bill_frequency_cancellation",
            ),
            models.CheckConstraint(
                condition=Q(individual_amount__isnull=True)
                | Q(individual_amount__gt=0, individual_amount__lte=MAX_MONEY),
                name="bill_positive_override",
            ),
            models.CheckConstraint(
                condition=Q(individual_name="") | Q(individual_name__regex=CANONICAL_NAME),
                name="bill_override_name",
            ),
            models.CheckConstraint(
                condition=Q(cancelled=False) | Q(closed_for_less=False), name="bill_one_closure"
            ),
        ]

    def __str__(self) -> str:
        return f"Payment occurrence {self.pk}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.individual_name:
            self.individual_name = normalize_name(self.individual_name)
        if self.individual_amount is not None:
            self.individual_amount = parse_money(self.individual_amount)
            if self.individual_amount <= ZERO:
                raise ValidationError("Введите сумму больше нуля.")
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)

    def clean(self) -> None:
        if (
            self.version_id
            and not PaymentScheduleVersion.objects.filter(
                pk=self.version_id, schedule_id=self.schedule_id
            ).exists()
        ):
            raise ValidationError("Версия не соответствует платежу.")

    @property
    def name(self) -> str:
        return self.individual_name or self.version.name

    @property
    def envelope_id(self) -> int | None:
        return self.schedule.envelope_id

    @property
    def due_date(self) -> date:
        day = self.original_due_date
        return self.revised_date or day.replace(
            day=min(self.version.monthly_day, monthrange(day.year, day.month)[1])
        )

    @property
    def amount(self) -> Decimal:
        return self.individual_amount if self.individual_amount is not None else self.version.amount

    @property
    def paid(self) -> Decimal:
        lines = getattr(self, "_owned_lines", None)
        if lines is None:
            lines = self.expense_lines.filter(
                movement__account__budget_id=self.schedule.budget_id,
                envelope__budget_id=self.schedule.budget_id,
            )
        return sum((line.amount for line in lines), ZERO)

    def refresh_from_db(self, *args: Any, **kwargs: Any) -> None:
        # Django clears relation caches, but not Prefetch(to_attr=...) lists.
        self.__dict__.pop("_owned_lines", None)
        super().refresh_from_db(*args, **kwargs)

    @property
    def outstanding(self) -> Decimal:
        if self.closed_for_less or self.cancelled:
            return ZERO
        return max(ZERO, self.amount - self.paid)
