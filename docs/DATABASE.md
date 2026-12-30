# Conceptual data model

The `access_userpreferences` table has a unique foreign key to `auth_user`. The first saved theme creates a row. Until then the shared shell renders light without writing on GET. PostgreSQL accepts only `light` and `dark`. Django cascades user deletion to preferences. Reversing `access.0002_userpreferences` discards saved themes and leaves users and sessions intact.

Local access uses Django's built-in user, session and admin log tables. The `access_loginattempts` table stores a keyed fingerprint of the username and client address, failure timestamps and indexed expiry. Row locks serialize checks for the same pair. A subsequent login check removes expired rows. See [Security](SECURITY.md) for limits.

Use PostgreSQL locally and in deployment. Store RUB amounts in numeric(12,2) across all financial modules (D258). Use Django DecimalField(max_digits=12, decimal_places=2). Each stored amount has an absolute limit of 9,999,999,999.99 RUB. Follow the [server calculation rules](ARCHITECTURE.md) and [financial rules](BUSINESS_LOGIC.md). The following relationships describe the domain. Decide physical tables, keys, indexes and deletion rules as each module is implemented. The model spans releases. Follow the [MVP scope](PRD.md#approved-personal-mvp).

| Concept | Information to preserve |
| --- | --- |
| User preferences | Optional display name separate from login, theme shared across devices (light by default) |
| Personal budget | Exactly one per user in the MVP (D256). Unique required owner reference with protected deletion. Financial settings include RUB, calendar months and allowance mode as features ship. |
| First use | Preserve completion state for optional setup in 0.8.0 (D275). |
| Income source | User-defined name, required icon and color IDs (D273), PostgreSQL uniqueness on normalized active names per budget (D254), optional payment frequency, optional schedule and optional estimate per budget month |
| Income schedule | Income source, recurrence, effective dates and inclusion in the allowance calculation |
| Expected payout | Original scheduled date, optional amount, revised date specific to this occurrence, linked confirmed receipts and outstanding or closed status |
| Income receipt | Transaction with a receiving account, optional source and optional matching expected payout |
| Account | Budget, active name unique within budget, fixed type (debit, cash, savings or other), color, icon, optional bank and comment, inclusion switches, dated opening balance, history and archive status. The [stage 3.3.1 constraint](../accounts/migrations/0005_archived_zero_balance.py) requires a zero current balance whenever archived_at is set. Store current_balance as an exact decimal to the kopeck, maintained by the Django service and rebuildable from movements (D255). Enforce case-insensitive uniqueness of normalized active names per budget in PostgreSQL (D243). |
| Account preferences | Default account in the MVP. Version 1.0 adds manual ordering and display preferences. Balance concealment is temporary UI state. |
| Credit card (after 1.0) | Limit, debt, own funds, available credit, minimum payment, due date and grace period end |
| Transfer | Source and destination movements linked to one transfer, date and time, optional comment, purpose treatment for budget-crossing savings transfers, optional fee amount without a category (D311), funding source from 0.3.0 |
| Reconciliation | Account, confirmation date, recorded and observed balances, optional adjustment with comment and related allocation changes. A match has no adjustment. |
| Budget period | Planned income by source, expenses by category or subcategory, included payment occurrences, contributions by goal, autosaved draft or approved status, approval timestamp and independent review status |
| Purchase reservation | Planned purchase, funding envelope, reserved amount and actual payment reference |
| Balance history | Effective dates and movement origins for reconstructing continuous balances across month boundaries |
| Category | Enforce uniqueness of normalized active category names per budget in PostgreSQL, independent of parent (D247, D270). Name, parent-level spending type and color shared by all children (D249, D248), individually editable icon (D248), order, archive status, optional parent and optional default envelope. Share a fresh archive_batch UUIDv4 across rows archived together (D250, D269). A CHECK requires archive_batch and archived_at to be both NULL or both populated. Protect parent and financial references with Django PROTECT and PostgreSQL foreign keys (D251). Distinguish whole-parent inheritance, explicit links and exclusions. |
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
| Submission | Use a separate table for posting retries in 0.2.0 (D297). Account creation keeps its existing key and digest (D268). |

## Envelopes in 0.3.0

**Stage 1.3 (D370).** The [envelope schema](ENVELOPE_DESIGN.md) separates current settings from historical names, types and goals. The [initial migration](../envelopes/migrations/0001_initial.py) creates both tables empty. Reversal requires both tables to be empty. Block 3 will introduce the allocation ledger separately. Existing accounts and cash movements keep their 0.2.0 structure.

### Stage 2.4 category defaults and archive

Approved in D380. Reuse the two-level expense category tree, envelope settings and versions. One category has at most one default, so both editors can read and write the same category row.

| ExpenseCategory field | Storage | Meaning |
| --- | --- | --- |
| default_envelope | Nullable indexed FK to Envelope, Django PROTECT | Explicit choice for this row |
| exclude_from_parent | Boolean, default false | A child explicitly opts out of inheritance |

Add a database check requiring a parent and a null default whenever exclusion is true. Resolve a direct choice first, then an exclusion, otherwise use the parent's default if present. A root without a choice has no default. Read the parent in the same query. Never copy inherited values to children. Explicit choices remain independent even if they temporarily match the parent. Selecting inheritance clears both fields. Individual child selections never imply whole-parent selection.

Changing the parent default preserves exceptions. Explicitly selecting the entire branch previews any overrides or exclusions that will be replaced and applies the confirmed set only. New children inherit unless given an explicit choice. Category deletion checks both direct and inherited links (D251).

Use one shared service for Settings, inline creation and envelope editing. Lock the owned budget, check its revision, validate same-budget active targets and recheck the preview under lock. Commit the draft and links atomically with one revision increment per change. A stale preview requires a fresh confirmation. Defaults never rewrite actual expenses.

Reuse archived_at and favorite_slot. At zero balance, clear the star and all direct references to the archived envelope, including those on archived categories. Inherited references disappear with the parent default. To avoid a silent reassignment, convert a cleared child override to an exclusion if another parent default remains. Keep unrelated choices and existing exclusions. Restore at zero after checking active name uniqueness, without recreating links or favorites. Preserve versions and append one for a required rename. Reject deletion of linked or used envelopes. Only confirmed deletion of an unused envelope removes its technical versions and current row together.

[Category migration 0002](../categories/migrations/0002_envelope_links.py) depends on both initial migrations. Existing rows start with NULL and false. Refuse reversal while choices or exclusions remain. Test migration, inheritance, explicit opt-out, stale confirmation, cross-budget rejection, archive and restore with name conflict, protected deletion and rollback. Movement history starts empty until block 3 supplies the ledger.

## Cash movements in 0.2.0

### Reconciliation storage in stage 3.2 (D321)

The [reconciliation rules](BUSINESS_LOGIC.md#voluntary-reconciliation) distinguish a confirmed check from a cash adjustment. Each row in `accounts_reconciliation` captures the balances at confirmation, after any missing transactions have been saved.

| Column | Meaning |
| --- | --- |
| `id` | Primary key of the confirmed check |
| `account_id` | Protected account reference |
| `confirmed_at` | Confirmation timestamp. The latest confirmation for the account supplies its last check date. |
| `recorded_balance` | Signed journal balance before any adjustment |
| `observed_balance` | Signed balance reported by the user |
| `adjustment_id` | Unique protected movement reference, absent for matches and removed adjustments |
| `voided_at` | Nullable timestamp. Set when a financial correction invalidates the original adjustment (D336). |

The journal stores a nonzero signed `adjustment` and its optional comment. It has no expense line or income source. For a recorded 44,700 RUB and observed 44,500 RUB, link a −200 RUB movement on the same account. If a missing purchase already explains the difference, confirm the match without another movement.

The existing submission table accepts `action = reconciliation`. Its `result_id` identifies the check even when no adjustment exists. Independent transaction submissions retain their own keys.

PostgreSQL enforces the presence and uniqueness of the link and disallows zero adjustments. Django validates the persisted movement type, account, amount and budget-local day at creation. Normal model saves cannot overwrite a confirmed check. Direct SQL, bulk updates or later changes to a movement can bypass cross-row validation. Run `verify_balances` to detect orphaned adjustments and mismatched types, accounts or amounts.

[Migration 0006](../accounts/migrations/0006_reconciliation_voided_at.py) leaves existing checks valid. A voided snapshot keeps its initial balances and a link while the adjusted movement exists. Only the original amount comparison is skipped for this link. Removal clears the link atomically. Rollback is blocked once a check has been voided to avoid losing the distinction.

The [account migration](../accounts/migrations/0004_reconciliation.py) creates no historical checks. It blocks reversal with existing checks or adjustments. The [submission migration](../transactions/migrations/0003_reconciliation.py) also protects saved reconciliation retry keys.

### Transfer storage in stage 3.1 (D316)

The [transfer rules](BUSINESS_LOGIC.md#transfers-between-owned-accounts) use one event with two or three signed entries in the existing journal.

| Column in `transactions_transfer` | References | Example movement |
| --- | --- | --- |
| `id` | Bigint primary key | Transfer 1 |
| `created_at`, `updated_at` | Automatic record timestamps | Independent of the transfer date and time |
| `outgoing_id` | Required unique movement | 101 · Main · transfer_out · −10,000 RUB |
| `incoming_id` | Required unique movement | 102 · Purchases · transfer_in · +10,000 RUB |
| `fee_id` | Nullable unique movement | 103 · Main · transfer_fee · −100 RUB |

All three references use Django PROTECT. A fee-free transfer leaves `fee_id` null and creates no fee movement. No transfer movement needs an expense line. The outgoing movement holds the optional comment. Each journal entry retains its own date and time for balance reconstruction.

PostgreSQL checks movement types, signs and distinct references within each transfer. Django validates the roles, equal and opposite principal, distinct accounts in one budget, matching date and time, and fee account. Transfer saves reject partial updates so the validated links are written together. Direct edits of individual journal entries, raw SQL and bulk updates bypass transfer validation. Run `verify_balances` to detect broken or missing links even if account totals agree.

The [transfer service](../transactions/transfers.py) uses `Submission.action = transfer` and `result_id = Transfer.id`. Resolve the result through the owning budget of both accounts. A transfer ID and a movement ID can have the same numeric value.

### Income and expense storage

**Stage 2.2 schema (D297).** The [movement migration](../accounts/migrations/0002_cash_movements.py) preserves opening rows and adds a local time, an optional protected income source and a comment of up to 1,000 characters (empty by default). PostgreSQL requires a nonnegative opening without a time, a positive income or a negative expense. Both posting types require a time. Only income accepts a source. The date remains the financial day in the budget time zone.

The [transactions migration](../transactions/migrations/0001_initial.py) adds two tables with bigint identities.

- `transactions_expenseline` holds a positive numeric(12,2) amount, protected movement and category references and audit timestamps. A unique movement reference limits each purchase to one line in 0.2.0. The [model](../transactions/models.py) checks that the amount matches the debit and the selected category or subcategory belongs to the same budget. For split purchases in 0.3.0, replace the unique constraint with an index and check the combined total under the [purchase rules](BUSINESS_LOGIC.md#expense-details-and-tags).
- `transactions_submission` stores a protected budget reference, UUID key, 64-character lowercase hexadecimal digest, action, positive bigint result ID and creation timestamp. The key is unique per budget. The result ID survives movement deletion. Resolve it within the authenticated budget on retry.

**Posting in stage 2.3.** A database uniqueness constraint allows at most one line. The [posting service](../transactions/services.py) creates exactly one for each purchase and keeps the movement, line, balance, budget revision and submission result in one atomic write. It rechecks ownership and totals under the budget lock. The read-only `verify_balances` command also flags missing, misplaced or mismatched expense lines. Its join relies on the one-line constraint and must change before split purchases. Direct SQL and bulk ORM writes bypass model validation.

**Rollback.** Pause writers and back up the database before downgrading. The transactions migration blocks reversal with saved lines or submissions. The accounts migration blocks reversal with non-opening movements or movement comments. After financial use, prefer a forward correction or restore a verified compatible backup.

## Style identifiers

D262 keeps [icons](../shared/icons.json) and [colors](../shared/palette.json) as the sole sources of artwork and theme values. Store only stable keys in financial rows. Use varchar(64) for icon_id and varchar(2) for color_id. PostgreSQL checks nonempty icon keys against lowercase ASCII letters, digits and hyphens, and color keys against exactly two ASCII digits. Preserve leading zeros. Child categories inherit color through NULL (D248).

Django must verify membership in the shared catalogues before saving. Reject arbitrary SVG, HTML and HEX values. Never derive keys from display order or reassign a key to unrelated artwork. Reordering must preserve selections. Migrate stored references before retiring a key in use. On a missing resource, render a fallback icon or color and record a diagnostic without financial data. Leave persisted keys unchanged.

Budget.revision is a required bigint with default 0 and a nonnegative check. Follow the [revision rules](BLOCK_4_DESIGN.md#budget-revision) (D267).

## Dates and times

D263 keeps USE_TZ enabled. Use Django timezone-aware datetimes and PostgreSQL timestamptz with microsecond precision for all audit fields. Store the observed opening date separately as effective_date (DATE). Use financial dates for reports. Budget.timezone is varchar(64) NOT NULL with default Europe/Moscow for new and backfilled budgets. Validate IANA identifiers on the server (D266).

| Model | Temporal fields |
| --- | --- |
| Budget | created_at |
| Account | created_at, updated_at, archived_at |
| AccountMovement | effective_date, effective_time, created_at, updated_at |
| ExpenseLine | created_at, updated_at |
| Transfer | created_at, updated_at |
| Submission | created_at |
| ExpenseCategory | created_at, updated_at, archived_at |
| IncomeSource | created_at, updated_at, archived_at |

Keep created_at immutable. Set updated_at on every actual change where the field exists, including bulk writes. Keep archived_at NULL while active. Break timestamp ties with the primary key for stable ordering.

## Fixed types

D261 uses varchar(32) and Django TextChoices with PostgreSQL CHECK constraints derived from each enumeration.

| Column | Enumeration | Allowed codes in stage 3.1 |
| --- | --- | --- |
| account_type | AccountType | debit, cash, savings, other |
| spending_type | SpendingType | required, everyday, discretionary |
| movement_type | MovementType | opening, income, expense, transfer_out, transfer_in, transfer_fee |
| action | SubmissionAction | income, expense, transfer |

Account and movement types are required. Require a non-null valid spending type on each root and SQL NULL on each child (D249). Extend the movement constraint before new posting types ship.

## Missing values

D260 applies across modules. Specify nullability for every new field. Required text must be non-null and nonblank. Optional ordinary text (including bank and account comment) uses only the empty string for absence, with NOT NULL. Use NULL for absent optional dates, foreign keys and UUIDs, and for inherited child color and spending type. Never substitute sentinel dates, zero IDs or placeholder strings. Render missing-value labels only in the interface.

Require non-null amounts for balances and movements. An unset optional plan amount is NULL. Preserve explicit zero and never default a missing amount to zero without a business rule. Ordinary switches require a non-null boolean with an explicit value.

## Block 4 ownership and migrations

D259 limits account, category, subcategory and income source names to varchar(100) and bank names to varchar(150). Store multiline account comments as text with CHECK (char_length(comment) <= 1000).

D257 fixes the primary keys of Budget, Account, AccountMovement, ExpenseCategory and IncomeSource as bigint identities. Foreign keys match their targets, including the integer owner reference to auth_user. Use UUIDs for submission keys and archive batches.

See the [approved physical schema and indexes](BLOCK_4_DESIGN.md#physical-schema) and [migration sequence](BLOCK_4_DESIGN.md#migration-and-recovery-sequence).

The [account migration](../accounts/migrations/0001_initial.py) depends on budgets.0002_backfill_budgets. It adds two empty tables. Account references Budget. AccountMovement references Account and inherits its budget through that relationship. Protected foreign keys prevent removing a budget with accounts or an account with movements. The abstract [TimestampedModel](../shared/models.py) adds audit fields to both tables without creating another table.

Within a budget, active accounts have unique normalized names and at most one active account can be the default. Archiving releases a name but retains the creation key. A partial unique index allows at most one opening per account. The [creation service](../accounts/services.py) ensures that each account has an opening and each nonempty active set has a default.

The [catalogue models](../categories/models.py) and [initial migration](../categories/migrations/0001_initial.py) add both tables after budgets.0002_backfill_budgets. Both budget references and the category parent relationship use PROTECT. Category color and spending type are required on roots and stored as NULL on children. The model exposes the inherited values. PostgreSQL enforces these row rules, no self-parenting, paired category archive markers, canonical names, style formats, the reserved income source name and partial unique active names per catalogue and budget. A category and its parent must belong to the same budget. The model checks the parent link, and the catalogue service rechecks scope and depth under the budget lock. These cross-row rules require application logic.

The [budget migrations](../budgets/migrations/) create budgets_budget after the user table, then fill missing budgets using historical models on the migration connection. The unique owner index prevents duplicates. A foreign key protects referenced users. Neither constraint can require a budget for every user. Check coverage after migrations, imports and restores before enabling writes.

```sql
SELECT count(*) AS users_without_budget
FROM auth_user AS u
LEFT JOIN budgets_budget AS b ON b.owner_id = u.id
WHERE b.id IS NULL;
```

Expect zero. Reversing the data migration preserves budgets. Reversing the initial schema migration drops the table. Reserve schema reversal for disposable databases. See [migration and recovery](BLOCK_4_DESIGN.md#migration-and-recovery-sequence).

## Open questions for future releases

These questions concern later schema work. The [block 4 design](BLOCK_4_DESIGN.md) covers dated opening movements and early corrections (D242, D255).

- **0.2.0, cash movements.** How should subsequent corrections be represented? How should historical balances be reconstructed after edits or period changes?
- **0.4.0 to 0.6.0, planning and scheduling.** How should planned income and commitments link to actual transactions as these modules are introduced?
- **1.0, refunds.** How should partial refunds apply to individual expense lines?
