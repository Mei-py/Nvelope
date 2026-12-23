from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import models
from django.utils.timezone import localdate

from .validators import validate_timezone


class Budget(models.Model):
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="budget", null=False
    )
    timezone = models.CharField(
        max_length=64, default="Europe/Moscow", validators=[validate_timezone], null=False
    )
    created_at = models.DateTimeField(auto_now_add=True, null=False)
    revision = models.BigIntegerField(default=0, null=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(revision__gte=0), name="budgets_nonnegative_revision"
            )
        ]

    def __str__(self) -> str:
        return f"Budget {self.pk}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Django does not run field validators on ordinary ORM saves.
        validate_timezone(self.timezone)
        super().save(*args, **kwargs)

    def local_date(self, at: datetime | None = None) -> date:
        return localdate(at, timezone=ZoneInfo(self.timezone))
