from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection

from accounts.models import MovementType

# Include archived accounts. A missing opening must fail even for a zero balance.
_VERIFY = """
    WITH transfers AS (
        SELECT t.outgoing_id, t.incoming_id, t.fee_id,
               o.movement_type = %s AND i.movement_type = %s
               AND o.account_id <> i.account_id AND src.budget_id = dst.budget_id
               AND o.amount = -i.amount
               AND (o.effective_date, o.effective_time) = (i.effective_date, i.effective_time)
               AND (t.fee_id IS NULL OR (
                   f.movement_type = %s AND f.account_id = o.account_id
                   AND (f.effective_date, f.effective_time) = (o.effective_date, o.effective_time)
               )) AS valid
        FROM transactions_transfer t
        JOIN accounts_accountmovement o ON o.id = t.outgoing_id
        JOIN accounts_accountmovement i ON i.id = t.incoming_id
        JOIN accounts_account src ON src.id = o.account_id
        JOIN accounts_account dst ON dst.id = i.account_id
        LEFT JOIN accounts_accountmovement f ON f.id = t.fee_id
    ), links AS (
        -- Keep a single row per movement even if a corrupt link reuses it in another role.
        SELECT link.id, count(*) = 1 AND bool_and(t.valid) AS valid
        FROM transfers t
        CROSS JOIN LATERAL (VALUES (t.outgoing_id), (t.incoming_id), (t.fee_id)) link(id)
        WHERE link.id IS NOT NULL
        GROUP BY link.id
    )
    SELECT count(*), count(*) FILTER (
        WHERE openings <> 1 OR earliest_date < opening_date OR has_future
           OR invalid_line OR invalid_transfer OR invalid_adjustment OR current_balance <> journal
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
               bool_or(CASE WHEN m.movement_type IN (%s, %s, %s)
                            THEN links.valid IS NOT TRUE
                            ELSE links.id IS NOT NULL END) AS invalid_transfer,
               bool_or(CASE WHEN m.movement_type = %s
                            THEN r.account_id IS DISTINCT FROM m.account_id
                              OR (r.voided_at IS NULL AND
                                  r.observed_balance - r.recorded_balance IS DISTINCT FROM m.amount)
                            ELSE r.id IS NOT NULL END) AS invalid_adjustment,
               sum(m.amount) AS journal
        FROM accounts_account a
        JOIN budgets_budget b ON b.id = a.budget_id
        LEFT JOIN accounts_accountmovement m ON m.account_id = a.id
        LEFT JOIN transactions_expenseline el ON el.movement_id = m.id
        LEFT JOIN links ON links.id = m.id
        LEFT JOIN accounts_reconciliation r ON r.adjustment_id = m.id
        GROUP BY a.id
    ) AS balances
"""


class Command(BaseCommand):
    help = "Check balances, opening dates, expense lines, transfer and adjustment links."

    def handle(self, *args: Any, **options: Any) -> str:
        try:
            with connection.cursor() as cursor:
                roles = (
                    MovementType.TRANSFER_OUT,
                    MovementType.TRANSFER_IN,
                    MovementType.TRANSFER_FEE,
                )
                cursor.execute(
                    _VERIFY,
                    [
                        *roles,
                        MovementType.OPENING,
                        MovementType.OPENING,
                        MovementType.EXPENSE,
                        *roles,
                        MovementType.ADJUSTMENT,
                    ],
                )
                checked, mismatches = cursor.fetchone()
        except DatabaseError:
            raise CommandError("Balance verification failed.") from None
        summary = f"checked={checked} mismatches={mismatches}"
        if mismatches:
            raise CommandError(summary)
        return summary
