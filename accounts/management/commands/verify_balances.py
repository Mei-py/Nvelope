from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection

from accounts.models import MovementType

# Include archived accounts. A missing opening must fail even for a zero balance.
# In 0.1.0 the opening is the only permitted movement.
_VERIFY = """
    SELECT count(*), count(*) FILTER (
        WHERE openings <> 1 OR effective_movements <> 1 OR current_balance <> journal
    )
    FROM (
        SELECT a.id, a.current_balance,
               count(m.id) FILTER (WHERE m.movement_type = %s) AS openings,
               count(m.id) FILTER (
                   WHERE m.effective_date <= (statement_timestamp() AT TIME ZONE b.timezone)::date
               ) AS effective_movements,
               sum(m.amount) AS journal
        FROM accounts_account a
        JOIN budgets_budget b ON b.id = a.budget_id
        LEFT JOIN accounts_accountmovement m ON m.account_id = a.id
        GROUP BY a.id
    ) AS balances
"""


class Command(BaseCommand):
    help = "Check account balances against dated opening movements without changing data."

    def handle(self, *args: Any, **options: Any) -> str:
        try:
            with connection.cursor() as cursor:
                cursor.execute(_VERIFY, [MovementType.OPENING])
                checked, mismatches = cursor.fetchone()
        except DatabaseError:
            raise CommandError("Balance verification failed.") from None
        summary = f"checked={checked} mismatches={mismatches}"
        if mismatches:
            raise CommandError(summary)
        return summary
