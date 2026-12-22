# Conceptual data model

The `access_userpreferences` table has a unique foreign key to `auth_user`. The first saved theme creates a row. Until then the shared shell renders light without writing on GET. PostgreSQL accepts only `light` and `dark`. Django cascades user deletion to preferences. Reversing `access.0002_userpreferences` discards saved themes and leaves users and sessions intact.

Local access uses Django's built-in user, session and admin log tables. The `access_loginattempts` table stores a keyed fingerprint of the username and client address, failure timestamps and indexed expiry. Row locks serialize checks for the same pair. A subsequent login check removes expired rows. See [Security](SECURITY.md) for limits.

Use PostgreSQL locally and in deployment. Store monetary amounts in exact numeric columns with two decimal places. Follow the [server calculation rules](ARCHITECTURE.md) and [financial rules](BUSINESS_LOGIC.md). The following relationships describe the domain. Decide physical tables, keys, indexes and deletion rules as each module is implemented. The model spans releases. Follow the [MVP scope](PRD.md#approved-personal-mvp).

| Concept | Information to preserve |
| --- | --- |
| User preferences | Optional display name separate from login, theme shared across devices (light by default), RUB and calendar months in the MVP, allowance mode and first-use completion state |
| Income source | User-defined name, optional payment frequency, optional schedule and optional estimate per budget month |
| Income schedule | Income source, recurrence, effective dates and inclusion in the allowance calculation |
| Expected payout | Original scheduled date, optional amount, revised date specific to this occurrence, linked confirmed receipts and outstanding or closed status |
| Income receipt | Transaction with a receiving account, optional source and optional matching expected payout |
| Account | Owner, active name unique within budget, type, color, icon, optional bank and comment, inclusion switches, dated opening balance, history and archive status |
| Account preferences | Default account in the MVP. Version 1.0 adds manual ordering and display preferences. Balance concealment is temporary UI state. |
| Credit card (after 1.0) | Limit, debt, own funds, available credit, minimum payment, due date and grace period end |
| Transfer | Source and destination movements linked to one transfer, date and time, optional comment, purpose treatment for budget-crossing savings transfers, optional fee category and funding source |
| Reconciliation | Account, confirmation date, recorded and observed balances, optional adjustment with comment and related allocation changes. A match has no adjustment. |
| Budget period | Planned income by source, expenses by category or subcategory, included payment occurrences, contributions by goal, autosaved draft or approved status, approval timestamp and independent review status |
| Purchase reservation | Planned purchase, funding envelope, reserved amount and actual payment reference |
| Balance history | Effective dates and movement origins for reconstructing continuous balances across month boundaries |
| Category | Name, spending type, color, icon, order, archive status, optional parent and optional default envelope. Distinguish whole-parent inheritance, explicit links and exclusions. |
| Envelope | Active name unique within budget, rename and effective type history, archive date, selected icon and palette color, optional description, tags from 1.0, favorite status and assigned funds across accounts |
| Allocation | Amount assigned or moved between purposes, with a grouping reference and optional comment for a confirmed combined reallocation |
| Allocation draft (version 1.0) | Saved pending amounts by envelope, manual-entry state including explicit zero, and draft update time. Revalidate against live balances on resume and confirmation |
| Transaction changes | Internal revision timestamps, changed values and links between expenses and related deficit coverage movements |
| Transaction | Type, amount, account impact, date and time, comment and deletion timestamp |
| Expense line | Parent expense, amount, category, optional subcategory and envelope or unallocated funds |
| Tag (version 1.0) | User-defined label reusable across envelopes, expenses and individual expense lines |
| Refund (version 1.0) | Original purchase, refund date, amount and affected funding details |
| Scheduled occurrence | One-time or recurring plan, original due date, rescheduled date, optional envelope, payment status and actual transaction date |
| Commitment | Amount, due date, recurrence and reminder schedule |
| Savings goal | Target, optional deadline, contribution history, target attainment and user-confirmed completion. Version 1.0 adds protection levels and optional comparison account links shared by multiple goals |
| Reserve envelope | Optional target and emergency fund designation. At most one active emergency fund per budget, with a fixed target in the MVP. |
| Submission | Unique submission identity and posting outcome for retry protection |

## Questions before schema design

- Version 1.0 only — how should partial refunds apply to individual expense lines?
- How are opening balances, transfers and corrections represented?
- How are historical balances reconstructed after edits and period changes?
- How are planned income and commitments matched to actual transactions?
