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
| Account | Budget, active name unique within budget, fixed type (debit, cash, savings or other), color, icon, optional bank and comment, display preference, dated opening balance, history and archive status. The [stage 3.3.1 constraint](../accounts/migrations/0005_archived_zero_balance.py) requires a zero current balance whenever archived_at is set. Store current_balance as an exact decimal to the kopeck, maintained by the Django service and rebuildable from movements (D255). Enforce case-insensitive uniqueness of normalized active names per budget in PostgreSQL (D243). |
| Account preferences | Default account in the MVP. Version 1.0 adds manual ordering and display preferences. Balance concealment is temporary UI state. |
| Credit card (after 1.0) | Limit, debt, own funds, available credit, minimum payment, due date and grace period end |
| Transfer | Source and destination movements linked to one transfer, date and time, optional comment, optional explicit envelope instructions, optional fee amount without a category (D311), funding source from 0.3.0 |
| Reconciliation | Account, confirmation date, recorded and observed balances, optional adjustment with comment and related allocation changes. A match has no adjustment. |
| Budget period | Planned income by source, expenses by category or subcategory, included payment occurrences, contributions by goal, autosaved draft or approved status, approval timestamp and independent review status |
| Purchase reservation | Planned purchase, funding envelope, reserved amount and actual payment reference |
| Balance history | Effective dates and movement origins for reconstructing continuous balances across month boundaries |
| Category | Enforce uniqueness of normalized active category names per budget in PostgreSQL, independent of parent (D247, D270). Name, parent-level spending type and color shared by all children (D249, D248), individually editable icon (D248), order, archive status, optional parent and optional default envelope. Share a fresh archive_batch UUIDv4 across rows archived together (D250, D269). A CHECK requires archive_batch and archived_at to be both NULL or both populated. Protect parent and financial references with Django PROTECT and PostgreSQL foreign keys (D251). Distinguish whole-parent inheritance, explicit links and exclusions. |
| Envelope | Active name unique within budget, rename and effective type history, archive date, selected icon and palette color, optional description, tags from 1.0, favorite status and assigned funds across accounts |
| Allocation | Amount assigned or moved between purposes, with a grouping reference and optional comment for a confirmed combined reallocation |
| Allocation draft (version 1.0) | Saved pending amounts by envelope, manual-entry state including explicit zero, and draft update time. Revalidate against live balances on resume and confirmation |
| Transaction changes | [Separate internal revisions](#transaction-revision-history) for creation, editing and deletion. Current financial records alone determine balances (D400). |
| Transaction | Type, amount, account impact, date and time, comment and deletion timestamp |
| Expense line | Parent expense, amount, category, optional subcategory and envelope or unallocated funds |
| Tag (version 1.0) | User-defined label reusable across envelopes, expenses and individual expense lines |
| Refund (version 1.0) | Original purchase, refund date, amount and affected funding details |
| Scheduled occurrence | One-time or recurring plan, original due date, rescheduled date, optional envelope, payment status and actual transaction date |
| Commitment | Amount, due date, recurrence and reminder schedule |
| Savings goal | Target, optional deadline, contribution history, target attainment and user-confirmed completion. Version 1.0 adds protection levels and optional comparison account links shared by multiple goals |
| Reserve envelope | Optional target and emergency fund designation. At most one active emergency fund per budget, with a fixed target in the MVP. |
| Submission | Use a separate table for posting retries in 0.2.0 (D297). Account creation keeps its existing key and digest (D268). |

## Recurring bill storage (stage 5.2)

**Accepted (D426).** Store a budget-owned bill schedule, effective-dated amount revisions and individual occurrences. Use the schedule and original due date as a unique occurrence key. Generate missing occurrences through the requested period, including missed dates since the schedule began. Keep the original day when a month is shorter. Preserve paid amounts, overdue bills and explicit overrides under D423–D424. The D425 display window never deletes a bill.

Link actual expenses separately (D421). Generating a bill never moves money. Reuse existing occurrences when a period is reopened. Allow multiple expenses per occurrence. Store an explicit close-for-less flag on the occurrence and derive paid amounts from active links (D427).

**D428.** Add a nullable foreign key from `ExpenseLine` to the occurrence in the same budget. Several lines may reference one occurrence. Block 7 groups lines under one `AccountMovement`. The line amount is the payment contribution.

**D430.** Apply [shared envelope coverage](BUSINESS_LOGIC.md#envelopes-and-commitments) on read. Store no per-bill reservations.

### Approved field layout (D431)

- `PaymentSchedule` belongs to a budget with an optional default envelope, name, frequency, start date, original monthly day and exclusive end date.
- `PaymentScheduleVersion` stores an amount from an effective date unique within the schedule.
- `PaymentOccurrence` references the schedule and amount version. Store the original due date, optional revised date, optional individual amount, cancellation marker and close-for-less flag. Enforce schedule and version consistency. Use the override if present, otherwise the referenced amount. Keep paid and earlier occurrences on their prior versions.
- Add the optional occurrence link to `ExpenseLine` and the last period type to `UserPreferences`. Keep actual cash and funding journals unchanged. Revalidate ownership and revision at confirmation and include bill links in correction snapshots.

**D429.** Persist individual cancellations so on-demand generation cannot recreate them. End a series with an exclusive cutoff starting at the selected occurrence. Apply cancellation to already generated unpaid occurrences in scope, preserve completed ones and close partial ones under D427. Retain history and linked expenses.

**D435 implementation requirement.** Preserve prior names, individual date and name overrides, and the original monthly day across shorter months. Account for effective-dated name and schedule changes alongside amount versions before generating migrations. Changing repetition must not duplicate existing bills or alter confirmed expenses.

**Block 5 implementation.** [Schedule models](../envelopes/payment_models.py) store versioned name, monthly day, frequency and amount. The composite occurrence reference prevents using another schedule's version. The `cancelled_by_frequency` marker distinguishes suppressed repeats from explicit cancellations when a monthly series restarts. [Payment services](../envelopes/payments.py) keep the original identity through date changes. [Expense lines](../transactions/models.py) reference occurrences optionally. The preference is in [access](../access/models.py). Apply access 0003, envelopes 0006–0007 and transactions 0007 using Django's dependency graph. Rollback guards protect existing schedules and expense links.

### Approved block 5 upgrade sequence

1. Rehearse on an isolated restored copy and test a fresh installation. Verify the migration baseline and run `verify_balances`. Capture existing movement and line IDs, amounts, journal entries and per-budget totals.
2. Create the empty schedule, version and occurrence tables in dependency order. Add the nullable occurrence foreign key to expense lines. Preserve the single-line constraint until block 7. Default the period type to 30 days for existing and new preferences, including users without a saved preference.
3. Do not infer bills or links from historical expenses. Compare the baseline, verify all old links are null, run migration checks and `verify_balances`. On the copy, test new bills, corrections and repeat generation without duplicate expenses.
4. After owner review and merge, pause writes, take a fresh backup and repeat the verified upgrade and comparisons before reopening writes. If validation fails, keep writes paused. Before new writes, recover the pre-upgrade data and matching application together if necessary. After writes resume, preserve new records and use a compatible fix.

## Envelopes in 0.3.0

**Stage 1.3 (D370).** The [envelope schema](ENVELOPE_DESIGN.md) separates current settings from historical names, types and goals. The [initial migration](../envelopes/migrations/0001_initial.py) creates both tables empty. Reversal requires both tables to be empty. PR #19 added the [purchase funding journal](#r4r6-transition-contract) separately.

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

- **0.4.0 to 0.6.0, planning and scheduling.** How should planned income and commitments link to actual transactions as these modules are introduced?
- **1.0, refunds.** How should partial refunds apply to individual expense lines?

## Block 3 funding journal

**Stage 3.5 implementation (D411–D412, D416).** The [four migrations](#migration-sequence) extend the cash and funding journals, add stable transaction identifiers and record a reporting boundary per budget. The [revision writer](../transactions/revisions.py) stores complete operation changes in PostgreSQL. [Purchases](../transactions/services.py) support full, partial and deferred coverage. The legacy account flag remains available for verification. Stage 3.6b uses receipt releases and refills. Stage 3.7a links optional transfer assignments to the outgoing movement and fee entries to the fee movement. Plain transfers need no envelope rows. Stage 3.7b uses one adjustment funding event linked to the signed movement for all chosen releases. A match or a fully cash-funded adjustment needs no envelope rows.

### Stage 6.2 current bill assignments (D450)

Keep the current `PaymentSchedule.envelope` and existing expense lines. Preserve occurrence identity across reassignment. Save the split, bill choices and archive in one transaction. D449 corrections reuse the existing journal. No schema change is planned for these workflows.

For history, use the envelope names at the event revision and display each participant’s signed amount once. Derive any release from the net of the entries. The archive label identifies the current archive transition by its matching local timestamp. After restoration the split remains visible as a reallocation. No permanent archive audit marker is stored.

**Deferred beyond MVP (D447–D448).** Preserve changes to the envelope assigned to a schedule independently of the actual expense lines. A partially paid occurrence keeps its identity across reassignment. D448 keeps the current link on `PaymentSchedule` and appends a `PaymentEnvelopeHistory` row atomically on creation and each change. Store `id`, `schedule_id`, nullable `envelope_id` (unlinked), `changed_at`, `reason`, `changed_by_id` and `budget_revision`. Record creation, archive, reassignment and unlinking. At upgrade seed each existing schedule with its current link or null, migration timestamp and initial-state reason. Earlier assignments and actors are unknown. Leave schedule versions and expense lines intact.

### Stage 6.2 reallocation storage (D443)

Save one `FundingEvent` of kind `reallocation` with no expense line or account movement. Write one `EnvelopeEntry` per affected envelope atomically. For example, Vacation −10,000 RUB, Groceries +5,000, Health +3,000 and Clothing +2,000 share one event. A release to free funds has no destination row. This storage decision requires no schema migration.

### Stage 3.4 table map

**Target for 0.3.0.** The 15 existing financial tables belong to five Django apps. Extend those records and add one table, `transactions_transactionrevision`. User, session and other Django infrastructure tables are outside that count.

| PostgreSQL table | Role and main relationships |
| --- | --- |
| `budgets_budget` | One personal budget per owner in `auth_user`. Holds time zone and the shared write revision. Store the start of [free-funds history](#upgrade-and-recovery). |
| `accounts_account` | A budget has many accounts. Each keeps its own current balance, verified against its movements. |
| `accounts_accountmovement` | One account per signed cash movement. Stores the financial date, time where applicable, kind and amount. A receipt can reference an income source. Add a stable UUID on each transaction root. |
| `accounts_reconciliation` | Check of one account with recorded and observed balances. A confirmed match needs no adjustment. A difference may link to one adjustment movement. |
| `categories_incomesource` | Source of receipts for one budget. Multiple receipts may use the same source. |
| `transactions_transfer` | Groups two distinct account movements and an optional third movement for a fee. The outgoing movement identifies the operation. |
| `transactions_expenseline` | Positive amount and purpose within one expense movement. For new purchases, reference an envelope and an optional child of that envelope. Reference the version at first save. |
| `envelopes_envelope` | Current purpose, type, optional target and settings for one budget. The balance comes from entries. |
| `envelopes_envelopesubcategory` | Child of one envelope for reporting. It has no separate balance. |
| `envelopes_envelopeversion` | Append-only settings snapshots for one envelope, ordered by budget revision. These record changes to the envelope itself. |
| `envelopes_fundingevent` | One reason for a change in assignments in a budget. A purchase can have separate consumption and top-up events. See [source rules](#shared-journal-source-links). |
| `envelopes_envelopeentry` | Signed effect of one event on one envelope. A single event can have entries in several envelopes. |
| `transactions_submission` | Saves a request key, digest, action and result identifier per budget for safe retries. The action identifies the result table. |
| `categories_expensecategory` | Original expense categories retained for existing purchases. |
| `categories_legacycategorymap` | Maps an old category to its envelope and optional child for search. Never creates funding. |
| `transactions_transactionrevision` **new** | Full operation snapshots grouped by budget and stable transaction UUID. Retain the chain for the life of the transaction and 30 days after deletion. |

#### Purchase relationships

This diagram focuses on live purchase and assignment records. The version link on the line is new in the target design. Each child row stores its parent ID. An optional source allows one event to exist independently of any purchase.

```mermaid
erDiagram
    Budget ||--o{ Account : owns
    Account ||--o{ AccountMovement : records
    AccountMovement ||--o{ ExpenseLine : itemizes
    Budget ||--o{ Envelope : contains
    Envelope ||--o{ EnvelopeSubcategory : groups
    Envelope ||--|{ EnvelopeVersion : versions
    Envelope |o--o{ ExpenseLine : classifies
    EnvelopeSubcategory |o--o{ ExpenseLine : details
    EnvelopeVersion |o--o{ ExpenseLine : classifiesAtEntry
    Budget ||--o{ FundingEvent : scopes
    ExpenseLine |o--o{ FundingEvent : originates
    FundingEvent ||--|{ EnvelopeEntry : produces
    Envelope ||--o{ EnvelopeEntry : receives
```

All links must stay inside the authenticated budget. A receipt, transfer or opening has no expense line. A new expense currently has one line. The one-to-many relationship also supports later split entry. Each linked top-up and consumption event belongs to the same line. Read cash, expense details and envelope totals independently. A join through two events would otherwise duplicate the expense amount.

#### Worked example from opening to deletion

The following IDs are fictional. Each step shows the affected financial rows. All amounts are RUB. Creation keys, timestamps and other mandatory fields are omitted for clarity. This example describes the intended result under D399–D411.

1. **Open two accounts.** Budget 1 owns card 11 and deposit 12. Opening movements 101 and 102 record +10,000 and +40,000. Cash is 50,000. Income is zero.
2. **Record existing savings.** The owner assigns 30,000 to Vacation 21. Event 201 (`opening_savings`) has entry 301 for +30,000. No bank movement occurs. Free funds are 20,000. Existing savings add nothing to this month's contributions.
3. **Move 5,000 to the card.** Transfer 41 links outgoing movement 103 on deposit 12 (−5,000) and incoming movement 104 on card 11 (+5,000). There is no fee or assignment instruction. The card now holds 15,000 and the deposit 35,000. Cash and free funds stay unchanged.
4. **Record groceries and defer coverage.** The owner selects Groceries 22, child Supermarket 31 and explicit deferral. Movement 105 debits card 11 by 1,500. Line 51 records the purchase amount as positive. Event 202 consumes 1,500 from Groceries. The empty envelope reaches −1,500. Cash is 48,500. With 30,000 assigned to Vacation, 18,500 remains free. The local deficit does not add to free funds or imply a budget-wide gap.
5. **Cover it separately.** The owner chooses to move 1,500 from Vacation to Groceries. Event 203 has two entries and no purchase source. Vacation holds 28,500 and Groceries zero. Cash stays 48,500. Free funds return to 20,000 because the amount still set aside has fallen by 1,500.
6. **Correct the purchase to 1,000.** Update movement 105, the card balance and line 51. Replace only the dependent consumption event. Keep event 203 and both its entries. The card holds 14,000 and Groceries holds 500 (D409). Spending is 1,000. Free funds stay at 20,000.
7. **Delete the purchase.** Remove its dependent event and entry, line 51 and movement 105. Undo the corrected 1,000 debit once. Event 203 remains. The card holds 15,000 and Groceries holds 1,500. The [revision chain](#transaction-revision-history) survives deletion for 30 days.

Rows at step 5, before the amount correction. The IDs in the last column are references to other rows. Version 71 belongs to Groceries. A plus or minus sign denotes a financial effect. The line amount describes the same purchase as movement 105.

| Record | ID | Amount | Selected fields |
| --- | ---: | ---: | --- |
| AccountMovement | 105 | −1,500 | `account_id=11`, `movement_type=expense` |
| ExpenseLine | 51 | 1,500 | `movement_id=105`, `envelope_id=22`, `subcategory_id=31`, `envelope_version_id=71` |
| FundingEvent | 202 | — | `kind=expense`, `line_id=51` |
| EnvelopeEntry | 302 | −1,500 | `event_id=202`, `envelope_id=22` |
| FundingEvent | 203 | — | `kind=reallocation`, `line_id=NULL` |
| EnvelopeEntry | 303 | −1,500 | `event_id=203`, `envelope_id=21` |
| EnvelopeEntry | 304 | +1,500 | `event_id=203`, `envelope_id=22` |

For the purchase alone, revision snapshots progress from absent to 1,500 on creation, from 1,500 to 1,000 on edit and from 1,000 to absent on deletion. Each snapshot includes its own linked effects. The independent reallocation stays outside this chain. These are three versions of one operation and never three expenses.

**Alternative at step 4.** If the owner confirms a linked top-up from free funds instead, skip step 5. Two events have `line_id=51`, one allocation of +1,500 and one expense of −1,500. On correction both amounts become 1,000 in magnitude. Groceries stays at zero and 19,000 is free. Deletion removes both events and returns free funds to 20,000. The cash movements are identical in the two paths.

### One personal budget for all accounts

Retain [Budget ownership](ARCHITECTURE.md#personal-budget-ownership) (D256), the budget lock and revision. Keep all existing financial foreign keys. A future family budget can add access through membership without moving each account or envelope to a different owner. No membership tables are needed now.

| Record | Purpose after D399 |
| --- | --- |
| `Account` | Keep the account type for grouping and `include_in_total` for the displayed total. Retire `include_in_budget` from new input and financial calculations. |
| `AccountMovement` | Store actual money. A plain transfer between any two owned accounts has equal and opposite principal movements. Only the optional fee is spending. |
| `FundingEvent` and `EnvelopeEntry` | Reuse the [journal from PR #19](#r4r6-transition-contract) for assignments. Changing an account's type or transferring money to a deposit creates no assignment. Keep explicit envelope instructions separate (D385). |
| `Envelope` and `EnvelopeVersion` | Use funded balances and the applicable type for [daily spending](BUSINESS_LOGIC.md#daily-allowance). Targets and settings never post money. |
| `ExpenseLine` | Keep the purchase and its envelope debit when the owner defers coverage (D407). Retain the old `outside_budget` snapshot for historical corrections. |

Calculate the budget total, free funds and daily allowance on read. D399 removes the need for account eligibility history and a separate ledger of savings held outside the budget. Update [totals](../accounts/selectors.py), [funding](../envelopes/funding.py), [posting](../transactions/services.py), [corrections](../transactions/corrections.py) and account previews together. Check the paying account for overdraft separately. Use the [approved interface states](UI_UX.md#stage-34-preview-review) (D415).

### Shared journal source links

Keep `AccountMovement` as the sole cash journal. Keep the [existing fields and keys](../envelopes/funding_models.py) on `FundingEvent` and `EnvelopeEntry`. Add a nullable, indexed, protected `movement` FK from the event to `AccountMovement`. Use the existing nullable `line` FK for purchases. Replace the two event checks that currently allow only purchases and allocations with an explicit kind and source check. Keep positive revisions, unique (line, kind) and unique (event, envelope). Add unique (movement, kind) for linked movements.

| Reason | Required source | Effect on assignments |
| --- | --- | --- |
| Purchase and optional linked top-up | `line` only | One expense debit. A linked allocation credits the target once and debits each contributing envelope once. Its nonnegative net is the contribution from free money. |
| Standalone allocation | No purchase or movement source | Preserve the existing positive entry. Never infer a purchase from the date or amount. |
| Independent [reallocation](BUSINESS_LOGIC.md#manual-envelope-reallocation) or later coverage | No purchase or movement source | One `reallocation` event. Record one negative source and positive destinations. For an envelope-only move entries sum to zero. A release to free funds leaves a negative net amount. |
| Assignment of existing opening savings | Owner confirms an allocation at setup or separately after upgrade | Independent positive entries for amounts the owner sets aside. Use the confirmation time. Exclude these from current contributions. |
| Release on receipt reduction | Stable receipt UUID | A separate `receipt_release` event per confirmed reduction with negative entries for the selected envelopes. |
| Restoration on receipt increase | Protected `release_event` FK | A `receipt_refill` event with positive entries for the original envelopes. Allow partial returns across edits. |
| Explicit transfer instructions | `movement` for `transfer_out` | One net signed entry per affected envelope. Resolve the incoming side through Transfer. |
| Fee paid from an envelope | `movement` for `transfer_fee` | Debit that envelope. Count spending from the cash fee once. |
| Reconciliation release | `movement` for `adjustment` | Release the explicitly selected amounts. A match has no adjustment or funding entry. |

All other source references must be NULL. Ordinary receipts, openings and cash-only changes need no assignment row. A submission result can refer to a transfer or a reconciliation. Never use it as a movement ID without checking the action. Extend the entry reader, monthly history and verifier together. The source kind distinguishes a standalone allocation from a movement, receipt release or refill. Aggregate cash and assignments independently before comparing totals.

**Stage 4.2 (D418–D419).** Preserve confirmed source order by entry ID. For new selections use priority then envelope ID. The target credit occupies the free source's position when the allocation has a positive net. On a later increase append new sources and retain each existing source's original position. Reverse contributions in descending order, skipping archived sources. Require restoration if eligible returns cannot cover the reduction. Preserve separate allocations. No schema migration is required. Earlier readers omit donor debits, so do not roll back to those readers with multi-source data.

**Standalone writes.** Retain one optional comment on the reallocation event. Extend the budget-scoped submission actions for standalone assignments, initial savings and reallocations. Store the resulting event ID and a digest covering the signed choices. Bind explicit purchase deferral to the purchase request and snapshot. An absent top-up alone cannot distinguish a fully funded purchase from a deferred one. Recheck all amounts, signs, source roles, references and budget ownership before committing. Never insert an envelope row for free funds.

**Corrections (D400).** Project the complete result before writing. Retain the [PR #19 replacement approach](#r4r6-transition-contract) for dependent events. Capture the old state before removing those events or their protected sources, including a removed fee. Write replacements at the corrected financial date and time. Preserve standalone allocations, funding on comment-only edits and the original reconciliation snapshot (D336). Record the change in the [internal history](#transaction-revision-history).

**Income corrections (D405).** Commit a selected release with the reduction and a confirmed [restoration](BUSINESS_LOGIC.md#increasing-a-corrected-receipt) with the increase. Preserve both in envelope history. Never replace previous releases when editing the same receipt. Capture the effects of the current edit in its revision. Stage 3.6b timestamps independent envelope events at confirmation in the budget time zone. The receipt retains its corrected financial date. For each envelope, the [service](../transactions/receipt_funding.py) applies confirmed refills to the oldest outstanding releases first, ordered by budget revision and event ID.

**Receipt source links.** Store the receipt UUID as a value on the release. Link each refill to one release event. Match the original entry by (release event, envelope). For multiple releases restored together, use one refill per release in the same budget revision. Enforce unique (release event, budget revision) for refills. Under the budget lock verify the budget, receipt UUID, signs, envelope eligibility and outstanding amounts across prior refills. Both kinds leave `movement` and `line` null. Neither the movement uniqueness rule nor deletion of the receipt should remove or block these independent entries. Stop offering restoration on deletion. Expiry of the revision chain deletes its snapshots and leaves the envelope journal intact.

**Opening savings storage.** Use an independent `opening_savings` event per confirmed distribution with a stable retry key. A protected link to the opening movement would prevent the [eligible deletion](../accounts/lifecycle.py) required by D406. Keep assignments independent of opening corrections as well (D410). A formerly excluded balance may include later income and transfers. Never classify that entire balance as an opening movement.

**Opening corrections and deletion (D406, D410).** Share the read-only [shortfall preview](BUSINESS_LOGIC.md#opening-balance-corrections). Recheck the budget revision, account history and projected amounts under the budget lock. For a [correction](../accounts/services.py) apply D242 and update the existing opening and balance together. For [deletion](../accounts/lifecycle.py) apply D324 and remove the erroneous account and opening together. Preserve all assignments in both paths. Derive the outstanding gap from the remaining balances. Keep it visible and block new allocations while it persists.

**Deferred purchase coverage (D407).** Keep one full purchase debit and a signed negative expense entry. Record only funding actually applied. A deferred purchase still needs its envelope entry. Bind explicit deferral to the confirmed draft. Aggregate entries per envelope before summing positive balances for the [budget calculation](BUSINESS_LOGIC.md#block-3-funding-calculation-proposal). Verify actual journals independently. A later settlement changes assignments without a new purchase or cash movement.

**Separate coverage (D409).** Preserve later coverage entries on [purchase reduction](BUSINESS_LOGIC.md#reducing-a-purchase-after-separate-coverage). Only the original purchase-specific funding belongs to the replacement set. Never infer a linked top-up from the amount, date or matching envelope.

For one settlement, write one independent `reallocation` per contributing envelope and one independent `allocation` for any free contribution. Commit them together under one budget revision. This preserves the single-source journal checks and prevents a partial write on failure.

**Backdated purchase classification (D408).** Use the [current envelope type at first save](BUSINESS_LOGIC.md#backdated-purchase-classification). The financial date and time determine when the expense and account debit apply. Preserve previously recorded types.

**Expense line version (D411).** Reference the [current version](ENVELOPE_DESIGN.md#version-history) once on `ExpenseLine.envelope_version_id` under the budget lock. Check the version belongs to the selected envelope using a composite foreign key like the child-parent check. The purchase and its linked top-up read the same type through their line. Keep the reference when replacing events for an edit that retains the envelope. A later settlement never reclassifies the purchase. Preserve the chosen version ID and type in the snapshots. A version can postdate the purchase's financial date.

Use one read-only projection and recheck the authenticated budget, every reference, revision, financial day, source roles, signs, amounts and coverage under the [budget lock](ARCHITECTURE.md#personal-budget-ownership). Bind explicit choices to the retry digest or signed confirmation. Commit cash, balances, events, entries and one revision increment together. Order financial events by local date, time, revision and ID. Apply linked changes as a unit. Today's later times count immediately (D284). Rebuild affected periods from the earliest changed date. Carry balances across months without new postings.

### Transaction revision history

**Stage 3.5 (D400).** Keep one current transaction and its current financial effects. Append a separate internal record for each committed creation, edit or deletion. Removing an operation takes it out of calculations immediately. Revisions never contribute to cash, assignments, spending, income or the daily allowance. User-visible history and recovery remain in [version 1.0](ROADMAP.md#version-10).

**Storage accepted (D401).** Store complete before and after snapshots of the operation, including its linked effects, in the existing PostgreSQL database. Commit [the financial change and revision together](ARCHITECTURE.md#accounts). New operations have no earlier state. Deleted operations have no current state.

**Schema (D411).** The [transaction models](../transactions/models.py) define `TransactionRevision`. All fields below are required except the explicitly nullable snapshots.

| Field | Meaning (D411) |
| --- | --- |
| `id`, `budget_id`, `budget_revision` | Bigint identity, protected budget FK and positive committed revision. Scope every lookup to the authenticated budget. |
| `transaction_uuid`, `operation_kind` | Stable UUID and operation type. Copy the UUID from the root account movement, using the outgoing movement for a transfer. Keep the UUID value after physical deletion. |
| `actor_id`, `recorded_at`, `action` | Authenticated user's ID at the time, server timestamp with time zone and one of `create`, `edit` or `delete`. Keep the effective date of the operation inside the snapshot. |
| `schema_version`, `before`, `after` | Positive format version and two JSONB snapshots. Creation has SQL NULL before, deletion has SQL NULL after, edits require both. |

Use a unique index on (budget_id, transaction_uuid, budget_revision). Validate the action and snapshot presence in PostgreSQL. Reuse the same root UUID on edits, including changes to transfer accounts or fees. Generate UUIDs for existing roots during migration without inventing prior versions. On the first edit or deletion of an older transaction, capture the actual previous state.

Store only the operation's effective date and time, exact amount, relevant account IDs, income source, purchase lines, envelope and category IDs, comment, fee, linked funding amounts and reconciliation effects as applicable. Preserve the legacy purchase classification and `outside_budget` flag. Serialize money as exact two-decimal strings. Keep original identifiers as values so deleting a live row cannot erase its history. Omit unrelated balances, independent allocations, raw requests, tokens and credentials. Treat snapshots as private financial data under the [same access rules](SECURITY.md#approved-mvp-requirements-q1044q1052). Keep them out of diagnostics.

**Retention accepted (D401).** Keep all revisions while the transaction exists. After deletion of the entire operation, retain its full history for 30 days from the server deletion timestamp. Then purge the entire revision chain, including prior comments, if the transaction remains deleted. A restored operation in 1.0 cancels that expiry. Keep retry protection independent of the history purge. The [backup cycle](DEPLOYMENT.md) is separate. After restoring an older backup, reapply expiry before making history available.

### Upgrade and recovery

**Accepted behavior (D399–D403, D411–D412).** Retain each account balance, each original debit and every existing assignment. Include formerly excluded cash in the budget once. Do not book a receipt, transfer, opening or goal contribution for this change. Preserve the accounting treatment of every existing purchase.

| Purchase before upgrade | How to recognize it | Treatment on correction |
| --- | --- | --- |
| Legacy expense category | `category_id` set, no envelope on the line | Preserve historical reporting and search mappings. No envelope effects. |
| Envelope used for reporting only | `envelope_id` set and `outside_budget = true` | Preserve the flag on every edit. Recompute cash and available funds only. |
| Funded purchase | `envelope_id` set and `outside_budget = false` | Keep its consumption and optional linked top-up. Recalculate dependent events under D393. A missing required event is a verification failure. |

Use the stored line state even if the account type or inclusion setting has changed. A new backdated purchase uses D407. On a historical account change, the [correction service](../transactions/corrections.py) must stop deriving `outside_budget` from the destination account. A first post-upgrade edit or deletion stores the actual prior state. Never invent earlier versions.

#### Upgrade example

Start from a budget on the PR #19 schema. A card holds 10,000 RUB, all assigned to Vacation. A previously excluded deposit opened at 41,500. A 1,500 purchase labelled Groceries already reduced it to 40,000 without using envelope money. The stored expense line has `outside_budget = true`. There are no other movements. Both accounts are visible in the headline.

| RUB | Before upgrade | On activation | After optional assignment |
| --- | ---: | ---: | ---: |
| Card | 10,000 | 10,000 | 10,000 |
| Deposit | 40,000 | 40,000 | 40,000 |
| Cash across both accounts | 50,000 | 50,000 | 50,000 |
| Cash included in the budget | 10,000 | 50,000 | 50,000 |
| Vacation | 10,000 | 10,000 | 30,000 |
| Groceries | 0 | 0 | 0 |
| Free funds | 0 | 40,000 | 20,000 |
| Recorded spending | 1,500 | 1,500 | 1,500 |
| Recorded income | 0 | 0 | 0 |

Only the middle column is the result of the upgrade. Use the old free amount only for verification at the switch. Show the resulting balances in the usual views without a first-sign-in message (D412). Earlier free-funds history stays unavailable (D403). The right column requires a separate owner action after activation. To reach 30,000 in Vacation, the owner assigns 20,000 of existing savings once. This adds an independent assignment and no monthly contribution.

If the owner then corrects Groceries to 1,200, the deposit rises to 40,300, Vacation stays at 30,000, Groceries stays at zero and free funds rise to 20,300. Spending is 1,200. The first revision for this old purchase records the actual 1,500 before and 1,200 after. The upgrade never invents earlier edits.

#### Migration sequence

Use isolated PostgreSQL for rehearsal (D394). The migration graph includes [account UUIDs](../accounts/migrations/0007_transaction_uuid.py), the [reporting boundary](../budgets/migrations/0003_free_funds_boundary.py), [journal sources](../envelopes/migrations/0005_journal_sources.py) and [line links and revisions](../transactions/migrations/0006_financial_journal.py). Check the applied graph on each database before following the [activation procedure](DEPLOYMENT.md#envelope-transition-030).

| Starting point | Path |
| --- | --- |
| Empty installation | Apply the full graph. No category mapping, synthetic balances or prior revisions. Use budget creation as the reporting start. |
| Populated 0.2.0 | Capture legacy categories and cash records before the envelope tables exist. Apply the intermediate PR #19 migrations once as part of the graph. Review the categories for each budget. |
| Post-refactor database | Verify the applied graph including [envelopes 0004](../envelopes/migrations/0004_standalone_allocation.py), transactions 0005 and accounts 0006. Apply only pending migrations. Reuse complete mappings and review any budget that still has unmapped categories. |

1. **Capture a baseline.** Record the source application revision and restore a verified backup to a disposable database. Capture the original IDs, sequences, dates, amounts, account flags, balances, purchases, transfers, submissions and reconciliations by budget. For tables already present also record versions, assignments and mappings. Stop on inconsistencies. Keep application traffic off throughout the transition.
2. **Extend the schema.** Add the stable transaction UUID to account movements. Fill missing root identifiers once, using the outgoing movement for transfers. Check uniqueness and presence before tightening constraints. Prepare a unique key on (envelope_id, id) in the version table before adding the composite line reference. Add the revision table, nullable version link, reporting boundary fields and funding extensions in dependency order. Keep old category-only lines intact. Leave an unknown original version unset when it cannot be proved. Require a matching version for new purchases. The schema migration creates no movements, expense lines, funding events or historical transaction revisions.
3. **Check legacy mappings.** Follow the [per-budget rehearsal](TESTING.md#r4r6-rehearsal) before changing the activation revision. A reviewed plan can add missing envelopes, initial settings versions, subcategories and search links. Preserve existing mappings. An empty inventory needs no action. Stop for unresolved matches, partial or cross-budget mappings, or a stale report. A nonempty applied plan advances the budget revision once. Do not replay old purchases or create envelope debits for them.
4. **Compare and activate.** Compare [signed remainders](BUSINESS_LOGIC.md#block-3-funding-calculation-proposal) for each budget with the same assignments. The difference must equal the signed balances of previously excluded accounts. Check shortfalls separately from free funds. Record the reporting boundary once under the budget lock and advance its revision once. Switch readers and writers together. Keep the old account flag for comparison until a later verified migration can remove it. Preserve creation digests and submission keys. Recover matching saved requests before rejecting stale drafts. Accept the old signed format solely for a matching saved creation request. Reject legacy submissions without a live result. Preserve retry keys after history expiry. No automatic transfer or assignment.
5. **Verify before reopening.** Compare original rows, check the permitted additions and revision increments, and run the [planned checks](TESTING.md#block-3-funding-design-checks). Original IDs and timestamps remain intact. Only sequences with new rows may advance. A repeat run must preserve mappings, UUIDs, boundary, revisions and amounts. Reject reversal that would discard history or financial meaning. Follow the [restore procedure](DEPLOYMENT.md#envelope-transition-030) on failure. A working upgrade needs a separate owner decision and a fresh backup of the then-current data.

**Reporting boundary (D403).** Apply the [start of free-funds history](BUSINESS_LOGIC.md#start-of-free-funds-history) to historical free funds only. Keep earlier cash and envelope records queryable. The one-time comparison in step 4 uses the last known account settings and does not create historical data.

**Activation (D412).** Save the switch timestamp, budget-local financial date and budget revision atomically in step 4. A rehearsal on a copy does not set the working budget's reporting boundary. Neither schema preparation nor the first later purchase determines the start. Preserve it across retries. Derive amounts from the journals on read.

## Envelopes as expense categories proposal

**Historical proposal.** D391–D397 superseded this draft. See the [implemented contract](#r4r6-transition-contract) for PR #19 and the [accepted design](#block-3-funding-journal) for stage 3.4.

| Model | Proposed change |
| --- | --- |
| Envelope | Owns the root expense classification with its existing type, appearance, archive, goal and deadline. Keep EnvelopeVersion. Preserve the five groups. |
| EnvelopeSubcategory | New protected envelope FK, name, icon, archived_at and optional archive batch. Unique normalized active name per envelope. One level, inherited type and colour, no independent balance. |
| ExpenseLine | Retain movement, amount and existing unique movement constraint until splits. Add protected envelope and optional subcategory FKs. Keep the existing protected category FK nullable for historical rows. CHECK either legacy category alone or envelope with optional subcategory. Validate owner, active status and matching parent under lock. |
| FundingEvent | For a purchase link the event to the line and distinguish inline top-up from consumption. Two events preserve both entries even when their net is zero. Match the line to the cash movement. Preserve original IDs for reversals before physical deletion. |
| ExpenseCategory | Freeze for historical reads during transition. Retire default_envelope and exclude_from_parent only after reconciling all mappings. Preserve IncomeSource and the shared catalogue components it uses. |
| Savings | One balance per envelope from entries. No separate savings balance or duplicate goal. A combined view of savings and reserves can reuse the same data. D399 removes the need to track savings outside the budget. |

### Safe transition

1. Rehearse on a copy. Inventory active and archived categories, existing envelopes and links by budget. Suggest matches using existing choices. Review name conflicts, multiple roots per envelope, overrides, exclusions and archived items explicitly. Never infer historical funding from today's default. Do not collapse distinct expense types into a savings or reserve group without review.
2. Add compatible schema first. Keep original identifiers, category labels, submissions, movement dates and totals. No historical envelope entries or bank debits. Preserve historical filters and permit corrections without forcing a new funding source. Keep a legacy read path until all history has an approved mapping. Block rollback if it would discard new data.
3. Switch entry, correction, transaction history, filters, envelope history, archive and deletion checks together. Replace link pickers and the Settings expense catalogue with child management in envelopes. Keep income sources independent. Reuse shared controls. Update verify_balances, reports and tests.
4. Save the new envelope, optional child, automatic allocation, expense line and one account debit atomically under one budget lock and retry key. Check ownership, revision, free funds, uniqueness and overdraft restrictions. Cancellation before posting leaves nothing. Proposed correction policy: reverse only the linked pair, never standalone allocations. Keep the envelope when deleting the purchase.
5. Test legacy and new paths, duplicate requests, stale previews, insufficient funds, corrections, deleted fees, archives, mixed history and monthly totals. Reconcile all original account IDs and balances before cutover. Retire obsolete writes after verification.

D391 resolved navigation. D407 extends D393 with deferred coverage. Review reporting by original expense type for savings and reserve purchases with analytics.

## R.4–R.6 transition contract

D391–D394 supersede the earlier transition proposal. ExpenseLine stores a legacy category or a protected envelope with an optional child. A composite foreign key enforces the child's parent. LegacyCategoryMap preserves the original rows for search. The outside_budget snapshot distinguishes classification-only purchases.

FundingEvent and signed EnvelopeEntry rows represent current assignments. A standalone allocation has no purchase line. A covered purchase has a consumption event and may have a linked allocation. Corrections replace only the affected purchase events inside the budget transaction. This minimal journal does not preserve immutable reversal history. See [coverage rules](BUSINESS_LOGIC.md#purchase-coverage-d393).
