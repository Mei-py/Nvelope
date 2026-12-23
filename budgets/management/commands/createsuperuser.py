from typing import Any

from django.contrib.auth.management.commands.createsuperuser import Command as DjangoCommand
from django.db import transaction


class Command(DjangoCommand):
    def handle(self, *args: Any, **options: Any) -> None:
        with transaction.atomic(using=options["database"]):
            super().handle(*args, **options)
