from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied

from .models import Budget


def get_budget(user: User | AnonymousUser) -> Budget:
    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied
    try:
        return Budget.objects.get(
            owner_id=user.pk, owner__is_active=True, free_funds_started_at__isnull=False
        )
    except Budget.DoesNotExist:
        raise PermissionDenied from None
