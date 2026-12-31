from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError

from transactions.revisions import purge_expired


class Command(BaseCommand):
    help = "Purge revision chains 30 days after deletion of the whole operation."

    def handle(self, *args: Any, **options: Any) -> str:
        try:
            return f"purged_revisions={purge_expired()}"
        except DatabaseError:
            raise CommandError("Transaction history cleanup failed.") from None
