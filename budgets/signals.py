from typing import Any

from django.conf import settings
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Budget


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_personal_budget(
    sender: type[User], instance: User, created: bool, raw: bool, using: str, **kwargs: Any
) -> None:
    # The caller must start the transaction before inserting the user.
    if created and not raw:
        Budget.objects.using(using).create(owner_id=instance.pk)
