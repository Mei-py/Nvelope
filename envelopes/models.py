from __future__ import annotations

from datetime import date, datetime
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Length
from django.db.models.lookups import LessThanOrEqual
from django.utils import timezone

from shared.models import TimestampedModel
from shared.money import MAX_MONEY, parse_money
from shared.names import CANONICAL_NAME, normalize_name, normalized_name
from shared.validators import validate_color, validate_icon

FAVORITE_LIMIT = 6


class EnvelopeType(models.TextChoices):
    REQUIRED = "required", "Обязательный"
    EVERYDAY = "everyday", "Повседневный"
    DISCRETIONARY = "discretionary", "Свободный"
    SAVINGS = "savings", "Накопительный"
    RESERVE = "reserve", "Резервный"


def _settings_constraints(prefix: str) -> list[models.CheckConstraint]:
    return [
        models.CheckConstraint(
            condition=Q(name__regex=CANONICAL_NAME), name=f"{prefix}_canonical_name"
        ),
        models.CheckConstraint(
            condition=Q(envelope_type__in=EnvelopeType.values), name=f"{prefix}_valid_type"
        ),
        # PostgreSQL numeric NaN compares greater than every finite amount.
        models.CheckConstraint(
            condition=Q(target_amount__isnull=True)
            | Q(target_amount__gt=0, target_amount__lte=MAX_MONEY),
            name=f"{prefix}_positive_target",
        ),
        models.CheckConstraint(
            condition=(
                Q(envelope_type=EnvelopeType.SAVINGS, target_amount__isnull=False)
                | Q(envelope_type=EnvelopeType.RESERVE, deadline__isnull=True)
                | (
                    ~Q(envelope_type=EnvelopeType.SAVINGS)
                    & Q(target_amount__isnull=True, deadline__isnull=True)
                )
            ),
            name=f"{prefix}_goal_by_type",
        ),
    ]


def _normalize_settings(record: Envelope | EnvelopeVersion, exclude: set[str] | None) -> None:
    exclude = exclude or set()
    text_fields = ["name", "envelope_type"]
    if isinstance(record, Envelope):
        text_fields.extend(["icon_id", "color_id", "description"])
    for field in text_fields:
        if field in exclude:
            continue
        value = getattr(record, field)
        if not isinstance(value, str) or "\x00" in value:
            raise ValidationError({field: "Неверное текстовое значение."})
    if "deadline" not in exclude and type(record.deadline) not in (date, str, type(None)):
        raise ValidationError({"deadline": "Укажите дату без времени."})
    if "name" not in exclude:
        try:
            record.name = normalize_name(record.name)
        except ValidationError as error:
            raise ValidationError({"name": error}) from error
    if "target_amount" not in exclude and record.target_amount is not None:
        try:
            record.target_amount = parse_money(record.target_amount)
            if record.target_amount <= 0:
                raise ValidationError("Сумма цели должна быть больше нуля.")
        except ValidationError as error:
            raise ValidationError({"target_amount": error}) from error


def _validate_goal(record: Envelope | EnvelopeVersion) -> None:
    if record.envelope_type == EnvelopeType.SAVINGS:
        if record.target_amount is None:
            raise ValidationError({"target_amount": "Укажите сумму цели."})
        return
    errors = {}
    if record.envelope_type != EnvelopeType.RESERVE and record.target_amount is not None:
        errors["target_amount"] = "Для этого типа конверта нельзя задать сумму цели."
    if record.deadline is not None:
        errors["deadline"] = "Срок можно задать только для накопительного конверта."
    if errors:
        raise ValidationError(errors)


class _StoredQuerySet(models.QuerySet):
    """Keep normal ORM updates and deletes from bypassing the versioned write path."""

    def update(self, **kwargs: Any) -> int:
        raise ValidationError("Изменяйте конверт через сервис конвертов.")

    def delete(self) -> tuple[int, dict[str, int]]:
        raise ValidationError("Нельзя удалить конверт или его историю напрямую.")


class Envelope(TimestampedModel):
    budget = models.ForeignKey("budgets.Budget", on_delete=models.PROTECT, related_name="envelopes")
    name = models.CharField(max_length=100)
    envelope_type = models.CharField(max_length=32, choices=EnvelopeType)
    icon_id = models.CharField(max_length=64, validators=[validate_icon])
    color_id = models.CharField(max_length=2, validators=[validate_color])
    description = models.TextField(
        max_length=1000, validators=[MaxLengthValidator(1000)], blank=True, default=""
    )
    target_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)
    favorite_slot = models.SmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(FAVORITE_LIMIT)], null=True, blank=True
    )
    archived_at = models.DateTimeField(null=True, blank=True)

    objects = _StoredQuerySet.as_manager()

    class Meta:
        constraints = [
            *_settings_constraints("envelope"),
            models.UniqueConstraint(
                "budget",
                normalized_name("name"),
                condition=Q(archived_at__isnull=True),
                name="envelope_unique_active_name",
            ),
            models.CheckConstraint(
                condition=Q(icon_id__regex=r"^[a-z0-9-]+$"), name="envelope_icon_format"
            ),
            models.CheckConstraint(
                condition=Q(color_id__regex=r"^[0-9]{2}$"), name="envelope_color_format"
            ),
            models.CheckConstraint(
                condition=LessThanOrEqual(Length("description"), 1000),
                name="envelope_description_limit",
            ),
            models.CheckConstraint(
                condition=Q(favorite_slot__isnull=True)
                | Q(archived_at__isnull=True, favorite_slot__range=(1, FAVORITE_LIMIT)),
                name="envelope_valid_favorite_slot",
            ),
            models.UniqueConstraint(
                fields=["budget", "favorite_slot"],
                condition=Q(favorite_slot__isnull=False),
                name="envelope_unique_favorite_slot",
            ),
        ]

    def __str__(self) -> str:
        return f"Envelope {self.pk}"

    @property
    def is_favorite(self) -> bool:
        return self.favorite_slot is not None

    def clean_fields(self, exclude: set[str] | None = None) -> None:
        _normalize_settings(self, exclude)
        super().clean_fields(exclude=exclude)

    def clean(self) -> None:
        _validate_goal(self)
        if self.archived_at is not None and self.is_favorite:
            raise ValidationError(
                {"favorite_slot": "Архивный конверт нельзя добавить в избранное."}
            )

    def save(self, **kwargs: Any) -> None:
        # A normal save must never overwrite a row without its revision and history.
        if (
            not self._state.adding
            or kwargs.get("force_update")
            or kwargs.get("update_fields") is not None
        ):
            raise ValidationError("Изменяйте конверт через сервис конвертов.")
        kwargs["force_insert"] = True
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(**kwargs)

    def _save_locked(self, changed: set[str]) -> None:
        """Only for the service holding the budget and envelope locks."""
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(update_fields=changed | {"updated_at"})


class EnvelopeSubcategory(TimestampedModel):
    """Optional one-level spending detail. Colour, type and balance belong to the envelope."""

    envelope = models.ForeignKey(Envelope, on_delete=models.PROTECT, related_name="subcategories")
    name = models.CharField(max_length=100)
    icon_id = models.CharField(max_length=64, validators=[validate_icon])
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(name__regex=CANONICAL_NAME), name="envelope_child_canonical_name"
            ),
            models.CheckConstraint(
                condition=Q(icon_id__regex=r"^[a-z0-9-]+$"), name="envelope_child_icon_format"
            ),
            models.UniqueConstraint(
                "envelope",
                normalized_name("name"),
                condition=Q(archived_at__isnull=True),
                name="envelope_child_active_name",
            ),
            # Composite foreign keys can enforce parentage on transaction and mapping rows.
            models.UniqueConstraint(fields=["envelope", "id"], name="envelope_child_parent_id"),
        ]

    def clean_fields(self, exclude: set[str] | None = None) -> None:
        if not exclude or "name" not in exclude:
            try:
                self.name = normalize_name(self.name)
            except ValidationError as error:
                raise ValidationError({"name": error}) from error
        super().clean_fields(exclude=exclude)

    def __str__(self) -> str:
        return f"Envelope subcategory {self.pk}"


class EnvelopeVersion(models.Model):
    # The unique revision index also serves lookups by envelope.
    envelope = models.ForeignKey(
        Envelope, on_delete=models.PROTECT, related_name="versions", db_index=False
    )
    budget_revision = models.BigIntegerField(validators=[MinValueValidator(1)])
    effective_date = models.DateField()
    created_at = models.DateTimeField()
    name = models.CharField(max_length=100)
    envelope_type = models.CharField(max_length=32, choices=EnvelopeType)
    target_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)

    objects = _StoredQuerySet.as_manager()

    class Meta:
        constraints = [
            *_settings_constraints("envelope_version"),
            models.CheckConstraint(
                condition=Q(budget_revision__gt=0), name="envelope_version_positive_revision"
            ),
            models.UniqueConstraint(
                fields=["envelope", "budget_revision"], name="envelope_version_unique_revision"
            ),
            # Target for the composite expense-line FK, like the child-parent link.
            models.UniqueConstraint(fields=["envelope", "id"], name="envelope_version_parent_key"),
        ]

    def __str__(self) -> str:
        return f"EnvelopeVersion {self.pk}"

    def save(self, **kwargs: Any) -> None:
        if (
            not self._state.adding
            or kwargs.get("update_fields") is not None
            or kwargs.get("force_update")
        ):
            raise ValidationError("Сохранённую версию конверта нельзя изменять.")
        kwargs["force_insert"] = True
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(**kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Нельзя удалить отдельную версию конверта.")

    def clean_fields(self, exclude: set[str] | None = None) -> None:
        _normalize_settings(self, exclude)
        super().clean_fields(exclude=exclude)

    def clean(self) -> None:
        _validate_goal(self)
        if not isinstance(self.created_at, datetime) or timezone.is_naive(self.created_at):
            raise ValidationError({"created_at": "Укажите время сохранения с часовым поясом."})


from .funding_models import EnvelopeEntry, FundingEvent  # noqa: E402, F401
from .payment_models import (  # noqa: E402, F401
    PaymentFrequency,
    PaymentOccurrence,
    PaymentSchedule,
    PaymentScheduleVersion,
)
