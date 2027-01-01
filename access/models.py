from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models


class LoginAttempts(models.Model):
    fingerprint = models.CharField(max_length=64, primary_key=True)
    failures = ArrayField(models.DateTimeField(), default=list)
    expires_at = models.DateTimeField(db_index=True)

    def __str__(self) -> str:
        return f"Login attempts expiring {self.expires_at}"


class Theme(models.TextChoices):
    LIGHT = "light", "Светлая"
    DARK = "dark", "Тёмная"


class FundingPeriod(models.TextChoices):
    DAYS30 = "days30", "На ближайшие 30 дней"
    MONTH = "month", "До конца текущего месяца"
    NEXT_MONTH = "next_month", "До конца следующего месяца"
    CUSTOM = "custom", "До выбранной даты"


class UserPreferences(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preferences"
    )
    theme = models.CharField(max_length=5, choices=Theme, default=Theme.LIGHT)
    funding_period = models.CharField(
        max_length=10, choices=FundingPeriod, default=FundingPeriod.DAYS30
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(theme__in=Theme.values), name="access_valid_theme"
            ),
            models.CheckConstraint(
                condition=models.Q(funding_period__in=FundingPeriod.values),
                name="access_valid_funding_period",
            ),
        ]

    def __str__(self) -> str:
        return f"Preferences for user {self.user_id}"
