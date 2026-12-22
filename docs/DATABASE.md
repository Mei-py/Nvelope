# Conceptual data model

The following relationships describe the domain. Physical tables, keys, indexes and deletion rules are pending design.

| Concept | Information to preserve |
| --- | --- |
| User preferences | Currency, budget period start day and allowance mode |
| Income source | User-defined name, payment frequency, optional schedule and optional estimate per budget month |
| Income schedule | Income source, recurrence, effective dates and inclusion in the allowance calculation |
| Expected payout | Scheduled date, optional amount, revised date, linked confirmed receipts and outstanding or closed status |
| Account | Owner, active name unique within budget, type, color, icon, optional bank and comment, inclusion switches, dated opening balance, history and archive status |
| Account preferences | Display order within account types, card or table mode, global and per-account visual balance visibility, and default account |
| Credit card | Limit, debt, own funds, available credit, minimum payment, due date and grace period end |
| Transfer | Source and destination movements linked to one transfer, date and time, optional comment, purpose treatment for budget-crossing savings transfers, optional fee category and funding source |
| Reconciliation | Recorded balance, observed balance and resulting adjustment |
| Budget period | Planned income by source, expenses by category, contributions by goal, draft or approved status, approval timestamp and independent review status |
| Purchase reservation | Planned purchase, funding envelope, reserved amount and actual payment reference |
| Balance history | Effective dates and movement origins for reconstructing continuous balances across month boundaries |
| Category | Name, spending type, color, icon, order, archive status, optional parent and optional default envelope. Distinguish whole-parent inheritance, explicit links and exclusions. |
| Envelope | Active name unique within budget, rename and effective type history, archive date, selected icon and palette color, optional description, tags, favorite status and assigned funds across accounts |
| Allocation | Amount assigned or moved between purposes, with a grouping reference and optional comment for a confirmed combined reallocation |
| Allocation draft | Saved pending amounts by envelope, manual-entry state including explicit zero, and draft update time. Revalidate against live balances on resume and confirmation |
| Transaction changes | Internal revision timestamps, changed values and links between expenses and related deficit coverage movements |
| Transaction | Type, amount, account impact, date and time, comment and deletion timestamp |
| Expense line | Parent expense, amount, category, optional subcategory and envelope or unallocated funds |
| Tag | User-defined label reusable across envelopes, expenses and individual expense lines |
| Refund | Original purchase, refund date, amount and affected funding details |
| Scheduled occurrence | One-time or recurring plan, original due date, rescheduled date, optional envelope, payment status and actual transaction date |
| Commitment | Amount, due date, recurrence and reminder schedule |
| Savings goal | Target, optional deadline, protection level, contribution history, optional comparison account link shared by multiple goals, target attainment and user-confirmed completion |
| Submission | Unique submission identity and posting outcome for retry protection |

## Questions before schema design

- How should partial refunds apply to individual expense lines?
- How are opening balances, transfers, refunds and corrections represented?
- How are historical balances reconstructed after edits and period changes?
- How are planned income and commitments matched to actual transactions?
