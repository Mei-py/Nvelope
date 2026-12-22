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


class UserPreferences(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preferences"
    )
    theme = models.CharField(max_length=5, choices=Theme, default=Theme.LIGHT)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(theme__in=Theme.values), name="access_valid_theme"
            )
        ]

    def __str__(self) -> str:
        return f"Preferences for user {self.user_id}"
