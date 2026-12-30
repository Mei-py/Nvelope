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
    ), postings AS (
        SELECT id, event_id, envelope_id, amount,
               sum(amount) OVER (PARTITION BY envelope_id) AS balance
        FROM envelopes_envelopeentry
    ), invalid_allocations AS (
        -- Standalone allocations have no account to include in the mismatch count.
        SELECT e.id
        FROM envelopes_fundingevent e
        JOIN budgets_budget b ON b.id = e.budget_id
        LEFT JOIN postings p ON p.event_id = e.id
        LEFT JOIN envelopes_envelope env ON env.id = p.envelope_id
        WHERE e.line_id IS NULL
        GROUP BY e.id
        HAVING count(p.id) <> 1 OR NOT bool_and(
            e.kind = 'allocation' AND p.amount > 0 AND env.budget_id = e.budget_id
            AND e.budget_revision <= b.revision
            AND e.effective_date <= (statement_timestamp() AT TIME ZONE b.timezone)::date
        )
    ), funding AS (
        -- Keep the journal sum independent of the number of linked events and entries.
        SELECT e.line_id, count(*) FILTER (WHERE e.kind = 'expense') = 1
               AND count(*) FILTER (WHERE e.kind = 'allocation') <= 1
               AND min(e.budget_revision) = max(e.budget_revision)
               AND bool_and(
                   p.id IS NOT NULL AND p.envelope_id = el.envelope_id AND p.balance >= 0
                   AND e.budget_id = a.budget_id AND e.budget_revision <= b.revision
                   AND (e.effective_date, e.effective_time) = (m.effective_date, m.effective_time)
                   AND CASE e.kind
                       WHEN 'expense' THEN p.amount = -el.amount
                       WHEN 'allocation' THEN p.amount > 0 AND p.amount <= el.amount
                       ELSE false END
               ) AS valid
        FROM envelopes_fundingevent e
        JOIN transactions_expenseline el ON el.id = e.line_id
        JOIN accounts_accountmovement m ON m.id = el.movement_id
        JOIN accounts_account a ON a.id = m.account_id
        JOIN budgets_budget b ON b.id = a.budget_id
        LEFT JOIN postings p ON p.event_id = e.id
        GROUP BY e.line_id
    )
    SELECT count(*), count(*) FILTER (
        WHERE openings <> 1 OR earliest_date < opening_date OR has_future
           OR invalid_line OR invalid_transfer OR invalid_adjustment OR current_balance <> journal
    ), (SELECT count(*) FROM invalid_allocations)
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
                              OR coalesce(env.budget_id, cat.budget_id) IS DISTINCT FROM a.budget_id
                              OR (el.subcategory_id IS NOT NULL
                                  AND child.envelope_id IS DISTINCT FROM el.envelope_id)
                              -- Account inclusion can change after the original purchase.
                              OR CASE WHEN el.envelope_id IS NOT NULL AND NOT el.outside_budget
                                      THEN funding.valid IS NOT TRUE
                                      ELSE funding.line_id IS NOT NULL END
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
        LEFT JOIN categories_expensecategory cat ON cat.id = el.category_id
        LEFT JOIN envelopes_envelope env ON env.id = el.envelope_id
        LEFT JOIN envelopes_envelopesubcategory child ON child.id = el.subcategory_id
        LEFT JOIN funding ON funding.line_id = el.id
        LEFT JOIN links ON links.id = m.id
        LEFT JOIN accounts_reconciliation r ON r.adjustment_id = m.id
        GROUP BY a.id
    ) AS balances
"""


class Command(BaseCommand):
    help = "Check balances, opening dates, expense lines, envelope, transfer and adjustment links."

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
                checked, mismatches, invalid_allocations = cursor.fetchone()
        except DatabaseError:
            raise CommandError("Balance verification failed.") from None
        summary = f"checked={checked} mismatches={mismatches}"
        if invalid_allocations:
            summary += f" invalid_allocations={invalid_allocations}"
        if mismatches or invalid_allocations:
            raise CommandError(summary)
        return summary
