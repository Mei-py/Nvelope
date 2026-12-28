# Block 4 technical design

Stage 4.1 design approved (D257-D271). Block 4 is implemented, locally verified and accepted by the owner. [D241-D256](DECISIONS.md) govern behavior. See the [stage plan](DEVELOPMENT_PLAN.md#block-4-stages), [financial rules](BUSINESS_LOGIC.md#accounts-and-reconciliation) and [ownership rules](SECURITY.md).

## Boundaries

Keep the built-in Django user and existing theme preferences. Use budgets for provisioning and authenticated budget lookup, accounts for money and categories for both catalogues. Both domain apps depend on budgets. Neither needs the other in this block. Only the account movement service changes monetary state. No balance triggers, model signals for money, or financial admin registrations.

Keep existing route names and shell navigation. Replace the accounts placeholder when its dedicated view ships. Compose Settings with the existing profile and budget-scoped catalogue queries. Forms validate input and shared icon/palette IDs, views handle authentication, CSRF, POST and HTML responses, selectors read data and services transact. Reuse shared controls. Review updated images before UI work at 4.5 and 4.10.

## Physical schema

**Approved (D257).** Use Django BigAutoField (PostgreSQL bigint identity) for the five new primary keys. Use UUIDs for submission keys and archive batches. Foreign keys match target key types. The built-in auth_user.id is integer.

**Approved (D258).** Use numeric(12,2) for stored RUB amounts and Python Decimal for calculations. Apply the [money rules](BUSINESS_LOGIC.md#monetary-amounts).

**Approved (D259).** Use bounded names and a PostgreSQL CHECK on char_length(comment) <= 1000. Apply [text validation](UI_UX.md#block-4-text-fields).

**Approved (D260).** Apply [missing-value rules](DATABASE.md#missing-values). Optional bank names and comments are NOT NULL with an empty string for absence. Other optional columns in the schema below accept NULL.

**Approved (D261).** Use the [fixed type codes](DATABASE.md#fixed-types) with enumeration-derived checks. Manual account and root category creation requires explicit type selection. Children inherit the root type. Expense presets are deferred under D272.

**Approved (D262).** Follow the [style identifier rules](DATABASE.md#style-identifiers) for shared resources, validation, migration and fallback rendering.

**Approved (D263).** Follow the [temporal field matrix](DATABASE.md#dates-and-times). D266 adds a required budget zone to the D264 schema. Keep TIME_ZONE = "UTC" and USE_TZ = True. Validate IANA names on the server and provide zone data on Windows and in Docker. Apply the [calendar rules](BUSINESS_LOGIC.md#budget-calendar).

**Approved (D264).** The five tables and column types below are approved with all previously provisional fields confirmed by D267-D269. Use one abstract TimestampedModel in shared/models.py for created_at and updated_at on Account, AccountMovement, ExpenseCategory and IncomeSource. It creates no table. Budget declares only created_at for audit purposes. Keep all other fields local.

Use protected Django relationships and PostgreSQL foreign keys. Fields are required unless marked optional.

| Table | Columns beyond id |
| --- | --- |
| budgets_budget | owner_id integer unique FK to auth_user, timezone varchar(64) default Europe/Moscow, created_at, revision bigint initially 0 |
| accounts_account | budget_id FK, name varchar(100), account_type varchar(32), optional bank_name varchar(150) and comment text, icon_id varchar(64), color_id varchar(2), include_in_total, include_in_budget and is_default booleans, current_balance numeric(12,2), creation_key uuid, creation_digest varchar(64), optional archived_at, created_at, updated_at |
| accounts_accountmovement | account_id FK, movement_type varchar(32), amount numeric(12,2), effective_date date, created_at, updated_at |
| categories_expensecategory | budget_id FK, optional parent_id self FK, name varchar(100), icon_id varchar(64), optional color_id varchar(2) and spending_type varchar(32), optional archived_at and archive_batch uuid, created_at, updated_at |
| categories_incomesource | budget_id FK, name varchar(100), icon_id varchar(64), color_id varchar(2), optional archived_at, created_at, updated_at |

### Account creation retries

**Approved (D268, block 4).** Issue a fresh server-generated UUIDv4 for each independent account form. Disable submission while pending. Preserve input and the original key on network failure or retry. A new form after success gets a new key. Check ownership before lookup. Under the budget lock, check for a committed key before testing revision or duplicate names. Enforce uniqueness on (budget_id, creation_key) in PostgreSQL.

Store a 64-character hexadecimal SHA-256 digest of normalized creation inputs, including the opening date and amount, style, switches and explicit default choice. Exclude automatic default assignment, CSRF, revision and request timestamps. Compare with the original digest even after edits. Return the original account identity for a match without changing balances or revision. Reject conflicting reuse. Persist key, digest, account and opening in one transaction. Rollback permits retry. Distinct keys represent independent intent subject to ordinary business rules. Keep financial payloads out of logs.

### Budget revision

**Approved (D267).** Budget.revision is a nonnegative bigint starting at zero. Increment once per committed logical budget change, even across multiple tables. Reads, previews, personal UI preferences, cancellations, rollbacks and retries of a committed action leave it unchanged.

Never hold locks while the user edits. In the atomic write, lock the budget, identify completed retries first and verify the submitted revision against the server state. Protect financial confirmation parameters against tampering. Even on a version match, recheck permissions, balances and the current budget day. Reject stale changes without overwriting anything. Follow the [conflict flow](UI_UX.md#stale-forms). Changed financial figures require a fresh preview and explicit reconfirmation.

Revisit the approach for shared budgets or frequent false conflicts. A single counter can invalidate an unrelated form. It avoids per-row revision bookkeeping for default replacements and multi-row archive previews. Review contention before frequent posting in 0.2.0. No user-supplied owner or budget identifiers. Reserve future settings and transaction links for their feature migrations.

### Constraints and indexes

| Scope | PostgreSQL enforcement | Service responsibilities |
| --- | --- | --- |
| Budget | Unique non-null owner, revision >= 0. Protect referenced owners. | Ensure existence during provisioning and migration. Reject access if missing. |
| Account | Check debit, cash, savings or other. Archived implies non-default. Partial unique budget_id for active defaults. Unique (budget_id, creation_key) including archived rows. | Guarantee exactly one default in a nonempty active set. Apply switch defaults on creation only. Validate style IDs against shared catalogues, retaining leading zeros. |
| Movement | In 0.1.0 accept only opening with nonnegative amount. Unique account_id where movement_type is opening. | Create exactly one opening even for zero. Reject future dates. Update the same row for D242. Extend the type and sign checks before posting other movements in 0.2.0. |
| Category | Reject self-parenting. Roots require color and a type from required, everyday or discretionary. Children store neither. Require archive_batch and archived_at to be both present or both absent. | Lock the budget before checking that the parent is an active root in this budget. Prevent third levels and cycles. Resolve color and type from the parent. Each row owns an icon. |
| Source | Reject the normalized reserved label “Без источника”. Both style IDs required. | Require explicit style selection and preserve saved styles on rename (D273). Keep the absent source distinct from a saved row. |

Index foreign keys without duplicating existing unique indexes. Add a partial unique index on (budget_id, normalized name) for each active catalogue, including accounts. Exclude archived rows. Account type and category parent never partition these indexes. Use one normalization expression for lookups and indexes. For D243, D254 and D270 store trimmed single-spaced display text, reject empty results and compare with PostgreSQL lower under a tested Cyrillic-aware collation. Verify case pairs and distinct Е/Ё on local and CI databases. Validate exact two-digit palette keys and known icon IDs on writes. Measure query plans before adding ordering or date indexes.

## Provisioning decision for 4.2

**Approved (D265).** Use a synchronous Django post_save receiver for newly created users. Provision the empty budget on the same connection. The transaction must start before saving the user and propagate provisioning failures. Do not defer to on_commit. Keep reads and theme writes free of provisioning side effects.

**Integration verified locally in 4.2.1.** The [provisioning tests](../tests/test_budgets.py) cover admin POST, the transactional createsuperuser command and the application helper. A bare stock manager call under autocommit cannot guarantee rollback. Direct SQL, bulk_create and raw fixture loads bypass provisioning. Check [coverage](DATABASE.md#block-4-ownership-and-migrations) after imports and restores.

## Write protocols

**Approved (D271).** Serialize financial writes within each budget using transaction.atomic() and select_for_update(). Keep ordinary reads and previews outside write locks. Revisit this trade-off before shared budgets.

1. Authenticate and resolve the personal budget from the session. Scope all lookups, including related objects, suggestions and HTMX fragments. Return 404 for foreign object IDs. Never expose a foreign record through validation or retries.
2. Provide a server-issued form key for account creation. Bind edit confirmations to the authenticated user, target, action, original budget revision and validated proposal. Use Django signing for previews without embedding confidential data. Recreate previews after changed input. A signature never replaces authorization.
3. In a short atomic transaction, lock the owned budget row first, then affected records in ascending primary-key order within each table. For accounts lock accounts before their movements. For category branch actions lock the affected category rows in order. All block 4 writers follow this budget-first protocol. Independent budgets can progress concurrently. Hold no locks while awaiting user input.
4. For account creation check the key before duplicate-name or stale-preview rejection. Persist a digest of canonical user intent, excluding derived defaults and volatile form tokens. An identical committed retry returns the existing account without writing or reapplying defaults. Reject reuse with different input. A rollback leaves no key. A fresh form gets a fresh key. For other writes reject a stale revision and show fresh data before retrying. No general submission ledger is introduced here.
5. Recheck permissions, current data and affected references under lock. For two distinct first-account forms, determine the default from the locked state. An implicit first default must not replace a concurrent winner. Reconfirm stale explicit replacements. For a switch, clear the former flag before setting the new one within the transaction. Check the final invariant before commit.
6. Apply all linked changes and advance the revision once. Roll back on failure. Map known uniqueness errors to the field after leaving the failed atomic block. Keep unexpected errors visible to diagnostics without exposing financial values. Return success only after commit.

### Money

Create the account with zero stored balance, post its dated opening and synchronize the stored amount in the same transaction. An opening correction locks the account, rechecks that no other movement exists regardless of date, validates the confirmed amount and date, and replaces the opening in place. Apply only the difference to the stored balance. Refuse correction if the prior balance disagrees with its sole opening. No direct balance edit. Inclusion changes preview both totals and recheck them at confirmation. Use [D241–D245 rules](BUSINESS_LOGIC.md#accounts-and-reconciliation).

Read all active cards for the budget in one query and compute both totals and group sums from that same result. Within each group sort default first, then created_at descending, then id descending. Visibility has no financial effect. Keep bank suggestions budget-scoped. Stage 4.5.1 fixes the order as debit, savings, cash and other. See D340 for empty desktop headings.

Stage 4.4 adds [verify_balances](../accounts/management/commands/verify_balances.py) (D255). One grouped PostgreSQL statement checks all accounts, including archived ones. A left join detects missing openings even at zero. Check the opening count, the date in the budget zone and the journal sum against the stored balance. Report counts only and exit with an error on discrepancies or query failure. Never repair records. Extend the effective movement rules before adding movement types in 0.2.0.

### Catalogues

**Approved (D269).** Generate a fresh UUIDv4 for archive_batch on each category archive action. Set archived_at and archive_batch together on every affected row. Clear both on restoration. Each operation is atomic. Stamp only the root and currently active children on a branch archive. Restore the root and children bearing that same batch. Previously archived children retain their separate batches. Recheck the previewed set and all replacement names together before clearing archive markers. Require an active parent for individual restoration. Enforce [D250–D251](BUSINESS_LOGIC.md#archiving), including confirmed single-row deletion and checks for archived children. Add dependency checks as each future module ships.

Expense presets and automatic income source styling are deferred beyond the personal MVP (D272, D273). Optional setup in 0.8.0 reuses the manual category and source forms from Settings (D275).

## Migration and recovery sequence

1. Stage 4.2: depend on the swappable user migration. Create Budget and its constraints. Install the approved provisioning path and backfill missing owners with historical models on the migration connection. Run the backfill atomically without relying on runtime signals. Exclude concurrent user creation during rollout. Verify complete one-to-one coverage before reopening user creation.
2. Add account and movement tables after provisioning. Stage 4.8 adds the two catalogue tables after budgets. No finance table depends on an optional preferences row. Test an empty installation and a populated upgrade with preserved users, sessions, themes and passwords.
3. Back up before deployment and rehearse restore on a separate database. A failed atomic migration rolls back its own work only. Before accepting data, test reversal in a disposable database, removing dependent objects before base tables. Never delete existing budgets to reverse the backfill.
4. After real entries exist, preserve tables and provisioning during a compatible code rollback. Pause writes if versions disagree, check coverage and balances, and prefer a forward repair. Never drop financial tables as a routine rollback.

## Review gates

- Stage 4.2.1 verified transaction coverage for D265 and Europe/Moscow availability on Windows and in Docker (D266).
- Stages 4.3 and 4.7 verified D268 retries and D267 stale creation requests at the service and browser boundaries.
- [Verification scenarios](TESTING.md) cover ownership, concurrent connections, rollback, migration and catalogue behavior. Add regression cases for same key with changed input, a stale default replacement, a stale branch preview and a missing zero opening. See the [final block 4 verification](TESTING.md#block-4-final-verification).
