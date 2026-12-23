from typing import Any

from django.contrib.auth.models import User
from django.db import DEFAULT_DB_ALIAS, transaction


def create_user(
    username: str,
    *,
    password: str | None = None,
    email: str | None = None,
    using: str = DEFAULT_DB_ALIAS,
    **extra_fields: Any,
) -> User:
    """Create the user and personal budget in one transaction."""
    with transaction.atomic(using=using):
        return User.objects.db_manager(using).create_user(
            username=username, email=email, password=password, **extra_fields
        )
