from django.contrib.postgres.fields import ArrayField
from django.db import models


class LoginAttempts(models.Model):
    fingerprint = models.CharField(max_length=64, primary_key=True)
    failures = ArrayField(models.DateTimeField(), default=list)
    expires_at = models.DateTimeField(db_index=True)

    def __str__(self) -> str:
        return f"Login attempts expiring {self.expires_at}"
