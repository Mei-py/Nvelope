from typing import Any

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q, Value
from django.db.models.lookups import Exact

from shared.models import TimestampedModel
from shared.names import CANONICAL_NAME, normalize_name, normalized_name
from shared.validators import validate_color, validate_icon


class SpendingType(models.TextChoices):
    REQUIRED = "required", "Обязательные"
    EVERYDAY = "everyday", "Повседневные"
    DISCRETIONARY = "discretionary", "Необязательные"


class ExpenseCategory(TimestampedModel):
    budget = models.ForeignKey(
        "budgets.Budget", on_delete=models.PROTECT, related_name="expense_categories"
    )
    parent = models.ForeignKey(
        "self", on_delete=models.PROTECT, related_name="children", null=True, blank=True
    )
    default_envelope = models.ForeignKey(
        "envelopes.Envelope",
        on_delete=models.PROTECT,
        related_name="default_categories",
        null=True,
        blank=True,
    )
    exclude_from_parent = models.BooleanField(default=False)
    name = models.CharField(max_length=100)
    icon_id = models.CharField(max_length=64, validators=[validate_icon])
    # NULL denotes inheritance from the parent (D248–D260).
    color_id = models.CharField(max_length=2, validators=[validate_color], null=True, blank=True)  # noqa: DJ001
    spending_type = models.CharField(max_length=32, choices=SpendingType, null=True, blank=True)  # noqa: DJ001
    archived_at = models.DateTimeField(null=True, blank=True)
    archive_batch = models.UUIDField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(exclude_from_parent=False)
                | Q(parent__isnull=False, default_envelope__isnull=True),
                name="category_valid_envelope_exclusion",
            ),
            models.CheckConstraint(
                condition=Q(parent__isnull=True) | ~Q(parent=F("pk")),
                name="category_not_self_parent",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        parent__isnull=True,
                        color_id__isnull=False,
                        spending_type__isnull=False,
                        spending_type__in=SpendingType.values,
                    )
                    | Q(parent__isnull=False, color_id__isnull=True, spending_type__isnull=True)
                ),
                name="category_root_style_and_type",
            ),
            models.CheckConstraint(
                condition=(
                    Q(archived_at__isnull=True, archive_batch__isnull=True)
                    | Q(archived_at__isnull=False, archive_batch__isnull=False)
                ),
                name="category_archive_pair",
            ),
            models.UniqueConstraint(
                "budget",
                normalized_name("name"),
                condition=Q(archived_at__isnull=True),
                name="category_unique_active_name",
            ),
            models.CheckConstraint(
                condition=Q(name__regex=CANONICAL_NAME),
                name="category_canonical_name",
            ),
            models.CheckConstraint(
                condition=Q(icon_id__regex=r"^[a-z0-9-]+$"),
                name="category_icon_format",
            ),
            models.CheckConstraint(
                condition=Q(color_id__isnull=True) | Q(color_id__regex=r"^[0-9]{2}$"),
                name="category_color_format",
            ),
        ]

    def __str__(self) -> str:
        return f"ExpenseCategory {self.pk}"

    @property
    def effective_envelope_id(self) -> int | None:
        if self.default_envelope_id is not None or not self.parent_id or self.exclude_from_parent:
            return self.default_envelope_id
        return self.parent.default_envelope_id

    @property
    def effective_color_id(self) -> str | None:
        return self.parent.color_id if self.parent_id is not None else self.color_id

    @property
    def effective_spending_type(self) -> str | None:
        return self.parent.spending_type if self.parent_id is not None else self.spending_type

    def clean_fields(self, exclude: set[str] | None = None) -> None:
        if "name" not in (exclude or set()):
            try:
                self.name = normalize_name(self.name)
            except ValidationError as error:
                raise ValidationError({"name": error}) from error
        super().clean_fields(exclude=exclude)

    def clean(self) -> None:
        errors: dict[str, str] = {}
        if (self.archived_at is None) != (self.archive_batch is None):
            errors["archive_batch"] = "Укажите дату и идентификатор архивирования вместе."
        if self.exclude_from_parent and (not self.parent_id or self.default_envelope_id):
            errors["exclude_from_parent"] = "Исключить можно только подкатегорию без конверта."
        if self.default_envelope_id is not None:
            from envelopes.models import Envelope

            try:
                target = self.default_envelope
            except Envelope.DoesNotExist:
                target = None
            if not target or target.budget_id != self.budget_id or target.archived_at is not None:
                errors["default_envelope"] = "Выберите активный конверт этого бюджета."

        try:
            parent = self.parent
        except ExpenseCategory.DoesNotExist:
            parent = None
            errors["parent"] = "Родительская категория не найдена."

        if parent is None and self.parent_id is None:
            if not self.color_id:
                errors["color_id"] = "Выберите цвет категории."
            if not self.spending_type:
                errors["spending_type"] = "Выберите тип расходов."
        elif parent is not None:
            if parent is self or (self.pk is not None and parent.pk == self.pk):
                errors["parent"] = "Категория не может быть собственным родителем."
            elif parent.pk is None:
                errors["parent"] = "Сначала сохраните родительскую категорию."
            elif parent.budget_id != self.budget_id:
                errors["parent"] = "Родительская категория должна принадлежать тому же бюджету."
            elif parent.parent_id is not None:
                errors["parent"] = "Допускаются только два уровня категорий."
            elif self.archived_at is None and parent.archived_at is not None:
                errors["parent"] = "Активная подкатегория должна иметь активного родителя."

            if self.color_id is not None:
                errors["color_id"] = "Подкатегория наследует цвет родительской категории."
            if self.spending_type is not None:
                errors["spending_type"] = "Подкатегория наследует тип расходов родителя."

        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)


class IncomeSource(TimestampedModel):
    budget = models.ForeignKey(
        "budgets.Budget", on_delete=models.PROTECT, related_name="income_sources"
    )
    name = models.CharField(max_length=100)
    icon_id = models.CharField(max_length=64, validators=[validate_icon])
    color_id = models.CharField(max_length=2, validators=[validate_color])
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                "budget",
                normalized_name("name"),
                condition=Q(archived_at__isnull=True),
                name="source_unique_active_name",
            ),
            models.CheckConstraint(
                condition=Q(name__regex=CANONICAL_NAME),
                name="source_canonical_name",
            ),
            models.CheckConstraint(
                condition=~Q(Exact(normalized_name("name"), Value("без источника"))),
                name="source_not_reserved_name",
            ),
            models.CheckConstraint(
                condition=Q(icon_id__regex=r"^[a-z0-9-]+$"),
                name="source_icon_format",
            ),
            models.CheckConstraint(
                condition=Q(color_id__regex=r"^[0-9]{2}$"),
                name="source_color_format",
            ),
        ]

    def __str__(self) -> str:
        return f"IncomeSource {self.pk}"

    def clean_fields(self, exclude: set[str] | None = None) -> None:
        if "name" not in (exclude or set()):
            try:
                self.name = normalize_name(self.name)
            except ValidationError as error:
                raise ValidationError({"name": error}) from error
            if self.name.lower() == "без источника":
                raise ValidationError({"name": "Это название зарезервировано."})
        super().clean_fields(exclude=exclude)

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean(validate_unique=False, validate_constraints=False)
        super().save(*args, **kwargs)


class LegacyCategoryMap(models.Model):
    """Approved search correspondence only. Never a source of funds."""

    category = models.OneToOneField(
        ExpenseCategory, on_delete=models.PROTECT, related_name="legacy_map"
    )
    envelope = models.ForeignKey(
        "envelopes.Envelope", on_delete=models.PROTECT, related_name="legacy_category_maps"
    )
    subcategory = models.ForeignKey(
        "envelopes.EnvelopeSubcategory",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="legacy_category_maps",
    )
    reviewed_revision = models.PositiveBigIntegerField()

    def __str__(self) -> str:
        return f"LegacyCategoryMap {self.pk}"
