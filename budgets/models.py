from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import models
from django.utils.timezone import localdate, now

from .validators import validate_timezone


class Budget(models.Model):
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="budget", null=False
    )
    timezone = models.CharField(
        max_length=64, default="Europe/Moscow", validators=[validate_timezone], null=False
    )
    created_at = models.DateTimeField(default=now, editable=False, null=False)
    revision = models.BigIntegerField(default=0, null=False)
    # All three fields stay NULL on pre-upgrade budgets until financial activation.
    free_funds_started_at = models.DateTimeField(null=True, editable=False)
    free_funds_start_date = models.DateField(null=True, editable=False)
    free_funds_start_revision = models.PositiveBigIntegerField(null=True, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(revision__gte=0), name="budgets_nonnegative_revision"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    free_funds_started_at__isnull=True,
                    free_funds_start_date__isnull=True,
                    free_funds_start_revision__isnull=True,
                )
                | models.Q(
                    free_funds_started_at__isnull=False,
                    free_funds_start_date__isnull=False,
                    free_funds_start_revision__isnull=False,
                    free_funds_start_revision__lte=models.F("revision"),
                ),
                name="budget_free_funds_boundary",
            ),
        ]

    def __str__(self) -> str:
        return f"Budget {self.pk}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Django does not run field validators on ordinary ORM saves.
        validate_timezone(self.timezone)
        if self._state.adding:
            self.free_funds_started_at = self.created_at
            self.free_funds_start_date = self.local_date(self.created_at)
            self.free_funds_start_revision = self.revision
        super().save(*args, **kwargs)

    def local_date(self, at: datetime | None = None) -> date:
        return localdate(at, timezone=ZoneInfo(self.timezone))
