from collections.abc import Callable
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.crypto import salted_hmac
from django.utils.timezone import now

from .models import LoginAttempts

WINDOW = timedelta(minutes=15)
LIMIT = 5


def check_login(username: str, address: str, validate: Callable[[], dict]) -> dict:

    fingerprint = salted_hmac(
        "access.login", f"{address}:{username}", algorithm="sha256"
    ).hexdigest()
    LoginAttempts.objects.filter(expires_at__lte=now()).delete()

    with transaction.atomic():
        # Serialize simultaneous checks for this login across both sign-in forms.
        attempts, _ = LoginAttempts.objects.select_for_update().get_or_create(
            fingerprint=fingerprint, defaults={"expires_at": now() + WINDOW}
        )
        current = now()

        if len(attempts.failures) >= LIMIT and attempts.expires_at > current:
            raise ValidationError(
                "Слишком много попыток входа. Попробуйте позже.", code="throttled"
            )

        try:
            result = validate()

        except ValidationError as error:
            failure = error
            timestamp = now()
            attempts.failures = [t for t in attempts.failures if t > timestamp - WINDOW]
            attempts.failures.append(timestamp)
            attempts.expires_at = timestamp + WINDOW
            attempts.save()
        else:
            # Keep the row available to concurrent get_or_create retries until cleanup.
            attempts.failures = []
            attempts.expires_at = now() + WINDOW
            attempts.save()
            return result
    # Raising inside the transaction would roll back the recorded failure.

    raise failure
