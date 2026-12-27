from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection

from accounts.models import MovementType

# Include archived accounts. A missing opening must fail even for a zero balance.
_VERIFY = """
    SELECT count(*), count(*) FILTER (
        WHERE openings <> 1 OR earliest_date < opening_date OR has_future
           OR invalid_line OR current_balance <> journal
    )
    FROM (
        SELECT a.id, a.current_balance,
               count(m.id) FILTER (WHERE m.movement_type = %s) AS openings,
               min(m.effective_date) FILTER (WHERE m.movement_type = %s) AS opening_date,
               min(m.effective_date) AS earliest_date,
               bool_or(
                   m.effective_date > (statement_timestamp() AT TIME ZONE b.timezone)::date
               ) AS has_future,
               bool_or(CASE WHEN m.movement_type = %s
                            THEN el.amount IS DISTINCT FROM -m.amount
                            ELSE el.id IS NOT NULL END) AS invalid_line,
               sum(m.amount) AS journal
        FROM accounts_account a
        JOIN budgets_budget b ON b.id = a.budget_id
        LEFT JOIN accounts_accountmovement m ON m.account_id = a.id
        LEFT JOIN transactions_expenseline el ON el.movement_id = m.id
        GROUP BY a.id
    ) AS balances
"""


class Command(BaseCommand):
    help = "Check opening dates, expense lines and balances against all signed movements without changing data."

    def handle(self, *args: Any, **options: Any) -> str:
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    _VERIFY, [MovementType.OPENING, MovementType.OPENING, MovementType.EXPENSE]
                )
                checked, mismatches = cursor.fetchone()
        except DatabaseError:
            raise CommandError("Balance verification failed.") from None
        summary = f"checked={checked} mismatches={mismatches}"
        if mismatches:
            raise CommandError(summary)
        return summary
