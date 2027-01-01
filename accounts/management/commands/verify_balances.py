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
        SELECT p.id, p.event_id, p.envelope_id, p.amount,
               sum(p.amount) OVER envelope AS balance,
               sum(p.amount) FILTER (WHERE l.deferred AND p.envelope_id = l.envelope_id)
                   OVER envelope AS deferred_net
        FROM envelopes_envelopeentry p
        JOIN envelopes_fundingevent e ON e.id = p.event_id
        LEFT JOIN transactions_expenseline l ON l.id = e.line_id
        WINDOW envelope AS (PARTITION BY p.envelope_id)
    ), refills AS (
        SELECT e.release_event_id, p.envelope_id, sum(p.amount) AS restored
        FROM envelopes_fundingevent e
        JOIN postings p ON p.event_id = e.id
        WHERE e.kind = 'receipt_refill'
        GROUP BY e.release_event_id, p.envelope_id
    ), invalid_allocations AS (
        -- Keep cash and assignment counts separate, including after receipt deletion.
        SELECT e.id
        FROM envelopes_fundingevent e
        JOIN budgets_budget b ON b.id = e.budget_id
        LEFT JOIN postings p ON p.event_id = e.id
        LEFT JOIN envelopes_envelope env ON env.id = p.envelope_id
        LEFT JOIN accounts_accountmovement m ON m.id = e.movement_id
        LEFT JOIN accounts_account a ON a.id = m.account_id
        LEFT JOIN accounts_accountmovement receipt ON receipt.transaction_uuid = e.receipt_uuid
        LEFT JOIN accounts_account source ON source.id = receipt.account_id
        LEFT JOIN envelopes_fundingevent original ON original.id = e.release_event_id
        LEFT JOIN postings released ON released.event_id = original.id
            AND released.envelope_id = p.envelope_id
        LEFT JOIN refills r ON r.release_event_id = original.id AND r.envelope_id = p.envelope_id
        WHERE e.line_id IS NULL
        GROUP BY e.id, m.id
        HAVING count(p.id) = 0 OR bool_and(
            env.budget_id = e.budget_id AND e.budget_revision <= b.revision
            AND p.balance >= least(0, coalesce(p.deferred_net, 0))
            AND e.effective_date <= (statement_timestamp() AT TIME ZONE b.timezone)::date
            AND (e.movement_id IS NULL OR (
                a.budget_id = e.budget_id AND
                (m.effective_date, m.effective_time) = (e.effective_date, e.effective_time)
            ))
        ) IS NOT TRUE OR CASE e.kind
            WHEN 'allocation' THEN count(*) = 1 AND min(p.amount) > 0
            WHEN 'opening_savings' THEN min(p.amount) > 0
            WHEN 'reallocation' THEN count(*) FILTER (WHERE p.amount < 0) = 1
                                     AND sum(p.amount) <= 0
            WHEN 'receipt_release' THEN max(p.amount) < 0 AND bool_and(
                receipt.id IS NULL OR
                (receipt.movement_type = 'income' AND source.budget_id = e.budget_id)
            )
            WHEN 'receipt_refill' THEN min(p.amount) > 0 AND bool_and(
                original.kind = 'receipt_release' AND original.budget_id = e.budget_id
                AND original.budget_revision < e.budget_revision AND released.id IS NOT NULL
                AND r.restored <= -released.amount
            )
            WHEN 'transfer' THEN m.movement_type = 'transfer_out'
                AND count(*) FILTER (WHERE p.amount < 0) = 1
                AND min(p.amount) >= m.amount
                AND (count(*) = 1 OR (count(*) = 2 AND sum(p.amount) = 0))
            WHEN 'transfer_fee' THEN m.movement_type = 'transfer_fee'
                AND count(*) = 1 AND min(p.amount) = m.amount
            WHEN 'adjustment' THEN m.movement_type = 'adjustment'
                AND max(p.amount) < 0 AND sum(p.amount) >= m.amount
            ELSE false END IS NOT TRUE
    ), funding AS (
        -- Keep the journal sum independent of the number of linked events and entries.
        SELECT e.line_id, count(*) FILTER (WHERE e.kind = 'expense') = 1
               AND (count(*) FILTER (WHERE e.kind = 'allocation') = 0 OR (
                   count(*) FILTER (WHERE e.kind = 'allocation' AND p.amount > 0) = 1
                   AND sum(p.amount) FILTER (WHERE e.kind = 'allocation') >= 0
               ))
               AND min(e.budget_revision) = max(e.budget_revision)
               AND bool_and(
                   p.id IS NOT NULL AND env.budget_id = a.budget_id
                   AND p.balance >= least(0, coalesce(p.deferred_net, 0))
                   AND e.budget_id = a.budget_id AND e.budget_revision <= b.revision
                   AND (e.effective_date, e.effective_time) = (m.effective_date, m.effective_time)
                   AND CASE e.kind
                       WHEN 'expense' THEN p.envelope_id = el.envelope_id AND p.amount = -el.amount
                       WHEN 'allocation' THEN (p.envelope_id = el.envelope_id
                           AND p.amount > 0 AND p.amount <= el.amount)
                           OR (p.envelope_id <> el.envelope_id AND p.amount < 0)
                       ELSE false END
               ) AS valid
        FROM envelopes_fundingevent e
        JOIN transactions_expenseline el ON el.id = e.line_id
        JOIN accounts_accountmovement m ON m.id = el.movement_id
        JOIN accounts_account a ON a.id = m.account_id
        JOIN budgets_budget b ON b.id = a.budget_id
        LEFT JOIN postings p ON p.event_id = e.id
        LEFT JOIN envelopes_envelope env ON env.id = p.envelope_id
        GROUP BY e.line_id
    )
    SELECT count(*), count(*) FILTER (
        WHERE openings <> 1 OR earliest_date < opening_date OR has_future
           OR invalid_line OR invalid_income OR invalid_transfer OR invalid_adjustment
           OR current_balance <> journal
    ), (SELECT count(*) FROM invalid_allocations)
    FROM (
        SELECT a.id, a.current_balance,
               count(m.id) FILTER (WHERE m.movement_type = %s) AS openings,
               min(m.effective_date) FILTER (WHERE m.movement_type = %s) AS opening_date,
               min(m.effective_date) AS earliest_date,
               bool_or(
                   m.effective_date > (statement_timestamp() AT TIME ZONE b.timezone)::date
               ) AS has_future,
               bool_or(m.income_source_id IS NOT NULL AND
                       inc.budget_id IS DISTINCT FROM a.budget_id) AS invalid_income,
               bool_or(CASE WHEN m.movement_type = %s
                            THEN el.amount IS DISTINCT FROM -m.amount
                              OR coalesce(env.budget_id, cat.budget_id) IS DISTINCT FROM a.budget_id
                              OR (el.subcategory_id IS NOT NULL
                                  AND child.envelope_id IS DISTINCT FROM el.envelope_id)
                              OR (el.envelope_version_id IS NOT NULL
                                  AND version.envelope_id IS DISTINCT FROM el.envelope_id)
                              -- Legacy purchases keep their original funding classification.
                              OR (el.deferred AND (el.outside_budget OR el.envelope_id IS NULL))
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
        LEFT JOIN categories_incomesource inc ON inc.id = m.income_source_id
        LEFT JOIN categories_expensecategory cat ON cat.id = el.category_id
        LEFT JOIN envelopes_envelope env ON env.id = el.envelope_id
        LEFT JOIN envelopes_envelopesubcategory child ON child.id = el.subcategory_id
        LEFT JOIN envelopes_envelopeversion version ON version.id = el.envelope_version_id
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
