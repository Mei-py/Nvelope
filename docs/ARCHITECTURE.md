# Architecture

## Implemented architecture

[Local Compose](../compose.yaml) runs Django and PostgreSQL 17. See the [Python dependencies](../requirements.txt) for pinned versions. The application provides database readiness checks, authentication, protected navigation and per-user themes. Home, Accounts, Transactions and Settings have dedicated pages. Home reads monthly totals and recent activity from the account journal. The three financial pages share transaction dialogs.

## API scope

The MVP uses Django views that return pages and HTML fragments for the web client. Defer a separate REST API until a mobile client or external integration needs it (Q1041).

The password dialog submits the same CSRF-protected form to `/password/change/` as the standalone page. With `X-Requested-With: XMLHttpRequest`, the view returns JSON with a success message (200) or Django field errors (422). This header selects the response format only. Both flows require an authenticated user and the current password. Ordinary form submissions still render HTML or redirect.

Before publishing a future API contract, decide how clients authenticate, how ownership is enforced, how money and dates are serialized, and how repeated submissions are handled.

The first contract review should trace [US-03](USER_STORIES.md#us-03--record-a-purchase) from purchase submission through the updated account, envelope and spending report. Record validation errors and retry behavior alongside the successful response.

## Planned architecture (Q1036-Q1043)

Run scheduled work through Django management commands invoked by a scheduler. The [private deployment plan](DEPLOYMENT.md) uses Docker Compose, Gunicorn and Caddy on a Linux VPS.

Keep Django's built-in `User` model for the MVP (D228).

Build one Python and Django application with modules for accounts, transactions, envelopes, planning, savings and reporting.

Render pages and HTML fragments with Django templates. Use HTMX and JavaScript for interactions and shared components styled with custom CSS based on the approved mockups.

Calculate all financial results on the server using exact decimal arithmetic. Store monetary amounts to the kopeck without floating-point values. Follow the [financial rules](BUSINESS_LOGIC.md) for calculation and display precision. For live previews, request a recalculation from Django and update the affected fragment. Recheck the underlying data when saving.

## Personal budget ownership

**D256.** Each MVP user owns exactly one personal budget. Create an empty budget via synchronous Django post_save inside the user creation transaction (D265). Backfill existing users with a data migration. Provision no accounts, categories, sources, envelopes or movements. Protect the budget from cascading user deletion. Shared budgets, memberships, roles and budget selection remain outside the MVP.

Use [access.services.create_user](../access/services.py) for application code. The built-in admin wraps user creation in a transaction. The [project command](../budgets/management/commands/createsuperuser.py) wraps Django's createsuperuser handler on the selected database, including interactive prompts. Keep budgets before django.contrib.auth in INSTALLED_APPS for command discovery and access after it for admin registration. The [receiver](../budgets/signals.py) writes on the same connection. A bare manager call under autocommit cannot guarantee rollback.

Use [Budget.local_date()](../budgets/models.py) for the [financial calendar](BUSINESS_LOGIC.md#budget-calendar). Pass an aware instant when several calculations must use the same moment.

Keep interface preferences in UserPreferences. Financial settings belong to Budget as their features ship. Resolve the budget on the server from the authenticated user. Scope every financial query and write to that budget, directly or through its related records. Enforce financial name uniqueness within each budget and each respective catalogue. See [access checks](SECURITY.md) and [relationships](DATABASE.md).

For every MVP financial write, use a short transaction.atomic() block and select_for_update() on the authenticated budget first (D271). Then lock affected rows as needed in ascending ID order within each table, accounts before movements. Roll back all linked writes on failure. Keep reads, previews and user input outside the write lock. Independent budgets can progress concurrently. Revisit the strategy for shared budgets.

## Responsibilities to preserve

These responsibilities span releases. Follow the [MVP scope](PRD.md#approved-personal-mvp) when choosing what to build.

**Expense entry in 0.2.0.** The [Operations page](../transactions/page.py) hosts a native dialog. Its [HTTP handlers](../transactions/views.py) require authentication and disable caching. GET `/transactions/expense/` returns the local date and time, active choices, revision and separate UUIDs for the expense and missing income. POST to `/transactions/expense/preview/` for a read-only projection, including before category selection. POST to `/transactions/expense/` with a category to save. A 409 response carries refreshed choices for a stale revision or a confirmation for a negative projection. A 201 response includes fresh draft keys. Retry an uncertain save with its original payload.

The [inline editors](../static/transactions/inline.js) reuse account and catalogue creation. A successful creation refreshes choices without reloading the page. POST `/transactions/expense/income/` commits income independently, with the expense account and date preselected and a manually entered time. The user must still submit the purchase.

**Income entry in 0.2.0.** GET `/transactions/income/` returns the draft and active sources ranked over 90 local days. POST to `/transactions/income/preview/` to project the balance without writing. POST to `/transactions/income/` to save. The [shared form controller](../static/transactions/expense.js) preserves the submission key and payload across uncertain responses. The [income dialog](../templates/transactions/income.html) uses the current local time for standalone entry and requests a manual time for missing income. Both flows accept an omitted source.

**Cash posting in 0.2.0.** The [posting service](../transactions/services.py) accepts a UUIDv4 per draft. Under the owner’s budget lock, it checks the key and normalized operation digest before checking the revision. An exact retry returns the saved movement even after later writes. A changed operation or missing result fails without posting again. New writes lock the active account and compare the signed journal with its stored balance. An inconsistent balance or invalid date range blocks posting.

`preview_expense` returns the current and projected balances. A negative projection requires a signed confirmation bound to the draft, budget, revision, local day and both balances. Posting recomputes the projection under lock. A separately saved income advances the revision and survives cancellation of the expense. Refresh the expense draft revision and preview after saving income.

All linked financial changes must commit in a single database transaction. Recheck current balances on the server as part of the write. When concurrent activity creates a shortfall, return the updated balance and offer coverage before proceeding. Identify each submission independently of its values. A retry must recover the previous result or execute once if the original failed. Two intentional submissions with identical values remain distinct.

### Accounts

**Target for 0.3.0 (D399).** Keep the budget as the ownership and concurrency boundary. Include all own balances when deriving funding. Leave `include_in_total` as a display preference. The two-switch behavior below describes the current implementation before the [transition approved in D412](DATABASE.md#upgrade-and-recovery). Use the same assignment rules for every paying and receiving account.

**Account lifecycle (3.3.2).** The [lifecycle services](../accounts/lifecycle.py) preview archive, permanent deletion and restoration without writing. Each signature binds the action, owner, budget revision, account, local day, proposed changes and totals. On confirmation, lock the budget first, recheck ownership, state and [archive rules](BUSINESS_LOGIC.md#archiving), then rebuild and verify the preview. Account changes and postings share the [journal check](../accounts/services.py). Commit the change, any replacement default and one revision increment together. Reject stale or repeated confirmations without writing.

**Archive interface (3.3.3).** The [archive and action views](../accounts/lifecycle_views.py) serve the owner’s archive at `/accounts/archive/` and action state at `/accounts/<id>/lifecycle/`. Both require login and disable caching. The [dialog](../static/accounts/lifecycle.js) checks the page revision and expected action before showing the account. A confirmation triggers two CSRF-protected POSTs with identical form data. The first returns the preview signature. The second includes that signature and commits the change. Reject stale actions and never retry an uncertain write automatically.

**Reconciliation in 0.2.0.** The [reconciliation service](../transactions/reconciliation.py) uses the [confirmed check](DATABASE.md#reconciliation-storage-in-stage-32-d321) as the submission result. `preview_reconciliation` checks the current journal and revision without writing. `post_reconciliation` distinguishes a match from explicit consent to adjust. A mismatch between the requested action and the [current difference](BUSINESS_LOGIC.md#voluntary-reconciliation) prevents the write.

Under the budget lock, resolve an identical retry before checking the revision. For new requests, lock the active account and recompute the difference. Commit the check, any signed adjustment and balance change, one revision increment and the submission together. A stale draft must be refreshed and confirmed again. Preserve the observed balance when refreshing after a separately saved transaction.

**Reconciliation dialog (D317–D320).** Accounts opens the [dialog](../templates/transactions/reconciliation.html) from the page header or a saved account in the editor. An authenticated, uncached GET to `/transactions/reconciliation/` returns the active accounts, latest local check dates, revision and submission key. POST the observed balance, account and revision to `/transactions/reconciliation/preview/` for the signed difference. POST to the original URL with the key and an explicit `adjust` value of `0` or `1` to confirm. A successful response returns the check ID (201). A stale revision returns fresh choices (409) and requires another confirmation. Validation errors return 422.

The [dialog controller](../static/transactions/reconciliation.js) keeps the observed amount in memory while the existing transaction forms open above it. Preselect the reviewed account as the transfer sender and allow swapping. Reload the draft after nested entry, including cancellation, because an independent transaction may already have committed. Refresh Accounts on exit if data changed.

**Transfer posting in 0.2.0.** The [transfer service](../transactions/transfers.py) exposes a read-only `preview_transfer` and an atomic `post_transfer`. Both accept the owner, source and destination account IDs, amount, budget-local date and time, revision, submission key, optional fee and comment. Omit the fee or pass `None` for a transfer without a fee. The preview shows both current and projected balances and the total debit. The preview rechecks the budget revision after reading both journals to detect concurrent changes. If the debit would leave the sender below zero, the preview supplies a confirmation bound to that draft.

Under the budget lock, resolve retries before checking the revision. For new submissions, lock both active accounts in primary key order and recheck the [financial rules](BUSINESS_LOGIC.md#transfers-between-owned-accounts) against both journals. Commit the linked movements, transfer, account balances, one revision increment and one submission result together. Home, Accounts and Operations share one [transfer dialog](../templates/transactions/transfer.html). An uncached GET to `/transactions/transfer/` loads the owner's active accounts and a fresh draft. POST to `/transactions/transfer/preview/` checks both projected balances without writing. POST to `/transactions/transfer/` saves the transfer. Preserve the submission key and payload when retrying after an uncertain response.

The [history service](../transactions/history.py) reads the owner's journal for an inclusive date range. Home and history share the event query and [accounting rules](BUSINESS_LOGIC.md#history-and-corrections). One outgoing movement identifies a transfer even when filtering by its recipient. History groups events by effective date, newest first, breaking time ties by descending movement ID. A changed budget revision triggers a fresh read under the budget lock. No history table or migration is required (D329).

[History filters](../transactions/history_filters.py) run before grouping and paging. The database aggregates all matching days and fetches at most 51 detailed events to return 50 and detect more. A signed cursor identifies the last returned date, time and movement ID. It is valid only for the same budget, revision and selection. Restart from the first page on an invalid cursor. When `continues_day` is true, append to the existing day and reuse its full totals.

GET `/transactions/` renders the history page for the selected month and optional account. POST `/transactions/history/` returns a read-only HTML fragment for filters and pagination. Both require login and disable caching. Send search text and amount bounds in the CSRF-protected request body. The browser cancels superseded requests, keeps the filter controls in place and updates totals and rows together.

**Transaction corrections in 0.2.0.** The [detail endpoint](../transactions/correction_views.py) serves a prefilled form at `/transactions/<movement_id>/`. The ID refers to a visible owner-scoped journal event, including the outgoing movement for either side of a transfer. The [correction service](../transactions/corrections.py) previews edits and deletions without writing. Confirmation repeats validation under the budget lock and locks the affected accounts in primary key order. One database transaction updates the journal, expense or transfer links, any affected reconciliation snapshot status, account balances and budget revision. See the [correction rules](BUSINESS_LOGIC.md#history-and-corrections) and [reconciliation storage](DATABASE.md#reconciliation-storage-in-stage-32-d321).

The [editor](../static/transactions/detail.js) submits the confirmation only after preview. Home reloads its selected month. History rebuilds previously loaded pages with fresh cursors, restoring filters and scroll position. Failed refreshes hide obsolete amounts and rows until a successful retry.

**Stage 3.5 (D400–D401).** The Transactions list reads the current journal. The [revision writer](../transactions/revisions.py) records [internal revisions](DATABASE.md#transaction-revision-history) inside the same PostgreSQL transaction under the budget lock. It captures the old state before replacing or deleting linked rows, then records the final state before commit. A failed insert rolls back the financial change. Previews, failed requests, unchanged saves and successful retries add no revisions.

**Scheduled cleanup.** The [Django command](DEPLOYMENT.md#transaction-revision-expiry) derives the deadline from the deletion timestamp. Under the budget lock it checks that deletion is still the latest action and the UUID has no live movement. The host scheduler invokes the command. No additional broker or cache is required.

Home aggregates expenses and transfer fees across the entire selected month. The recent list uses the outgoing movement to show each transfer once, with its linked fee below the amount.

**Transfer storage (D316).** The transactions app owns [Transfer](DATABASE.md#transfer-storage-in-stage-31-d316). Its protected references point to movements in accounts. The schema adds no reverse migration dependency from accounts to transactions. The balance check joins the linked movements in one statement. It counts each journal entry once and reports discrepancies without exposing account details.

**Account storage (D255).** [Account and AccountMovement](../accounts/models.py) store current balances and dated journal entries. The [database constraints](DATABASE.md#block-4-ownership-and-migrations) enforce uniqueness under concurrent inserts. They do not synchronize balances. Keep these models out of Django admin. Do not populate them through standalone saves in application code.

**Account creation.** The [service](../accounts/services.py) locks the authenticated user's budget before looking up the creation key. A matching retry returns the saved account even if its name or the budget revision has changed. A conflicting retry or stale new request fails without writing. See the [retry contract](BLOCK_4_DESIGN.md#account-creation-retries).

A new account starts at zero inside the transaction. The service records one dated opening, synchronizes the balance and advances the budget revision once. The first active account becomes the default. An explicit replacement clears the old flag in the same transaction. Apply [account rules](BUSINESS_LOGIC.md#accounts-and-reconciliation) for initial switch values and date limits.

**Account overview.** The [overview](../accounts/selectors.py) resolves ownership first and reads all active cards in one query. Each headline amount uses its own switch. Group totals include every active account of that type. Bank suggestions reuse distinct nonempty names from the owner's accounts, including archived ones.

The [view](../accounts/views.py) serves authenticated GET and HEAD requests at `/accounts/`. It passes `request.user` to the selector and exposes the result as `overview` in the template context. Query parameters cannot select a budget. Keep the response out of caches. The view orders account types and supplies empty desktop headings when accounts exist (D340) for the [template](../templates/accounts/overview.html). The selector counts archived accounts separately for the signed-in owner. Archived balances never enter active totals. [Display filters](../accounts/templatetags/account_display.py) format rubles and resolve stored icon and color IDs against the shared catalogues.

**Creation form.** Both overview actions open the same [form](../accounts/forms.py). The authenticated, CSRF-protected POST to `/accounts/create/validate/` checks a draft against the signed-in user's budget and local date. It returns field errors without creating an account, reserving a name or changing the budget revision. A successful check is advisory.

POST `/accounts/create/` validates the signed draft token and fields. The service checks the submission key under the budget lock before testing the revision or active name. Opening and account creation commit together. The browser reloads the overview on success. If the response is lost, the original token and any default replacement confirmation remain available for retry. Discarding the draft requests a new key from `/accounts/create/token/`.

**Account editing.** The [edit views](../accounts/edit_views.py) load the active account from the signed-in budget. GET `/accounts/<id>/edit/` supplies editable values, a formatted read-only balance and a token tied to the account, owner and budget revision. POST to the same URL saves the draft. The `validate/` subpath only checks fields. Both forms share [account fields](../accounts/forms.py) and the existing dialog. Editing preserves the inclusion settings when the type changes.

An inclusion or default change returns a [signed preview](../accounts/confirmations.py) before writing. The dialog shows the old and new totals and any default replacement. The service verifies the confirmed proposal again under lock. Cancelling leaves the draft open. Neither edit endpoint accepts a balance or opening date.

**Opening correction.** The [opening view](../accounts/opening_views.py) loads the sole opening movement through the owned active account. Its GET endpoint supplies the current amount, date and revision-bound edit token. A POST without confirmation returns the recalculated amounts and signature. A confirmed POST calls the correction service. Finish or discard other account edits before opening the correction dialog so a successful correction cannot silently discard unrelated changes.

The account service handles edits and opening corrections under the budget lock. See the [write protocol](BLOCK_4_DESIGN.md#write-protocols) and [balance diagnostic](BLOCK_4_DESIGN.md#money).

### Expense categories and income sources

**Catalogue model definitions.** [ExpenseCategory and IncomeSource](../categories/models.py) share TimestampedModel, name normalization and [style validation](../shared/validators.py). A parent category owns the branch color and spending type. Each row owns an icon. The account validator wrappers preserve the callable paths used by existing migrations. See [catalogue migrations and constraints](DATABASE.md#block-4-ownership-and-migrations). Multi-row invariants and ownership checks belong to the catalogue services.

**Category services.** [Create and edit](../categories/services.py) validate owned active parents, category names and branch attributes. The parent is selected on creation. Child changes are limited to name and icon. A no-op edit keeps the budget revision. [Catalogue transactions](../categories/transactions.py) lock the budget first, and writers lock the affected category rows in primary key order.

[Archive and restore](../categories/archiving.py) provide read-only previews with a signature bound to the owner, budget, revision, action, target, affected rows, archived markers and proposed names. The confirmed operation recalculates the preview under lock. A branch archive writes one timestamp and UUIDv4 to the root and its active children. Restoration clears both markers only for rows included in the original batch. Resolve normalized active-name conflicts and conflicts between proposed names before saving. Later modules will add dependency checks for their references.

**Category deletion.** [Deletion](../categories/deletion.py) uses the same [signed preview](../categories/confirmations.py) with the distinct deletion action. It accepts a single active or archived category from the owned budget. Block deletion if any children or protected references exist. Verify the preview again under the budget lock and roll back if more than one object would be removed. Increment the revision once after a successful deletion. Future financial, planning and envelope modules must add their dependency checks when introduced.

**Income sources.** The [source services](../categories/sources.py) create and edit records with validated normalized names and style IDs. Source creation requires explicit name, icon and color selection (D273). Renaming and restoring a source preserve its saved style. Archive and restore use owner-scoped signed previews and recalculate validation under the same budget lock as account and category changes. A restoration may propose a replacement name when the former name is active. Future receipt and scheduling modules must check their references before archive.

**Settings overview.** The [categories view](../categories/views.py) renders authenticated GET and HEAD requests at `/settings/` with the shared shell and existing profile actions. The [selector](../categories/selectors.py) resolves the personal budget and reads each catalogue once. It groups active children under active roots loaded from the same budget, orders records by creation time and primary key, and counts all archived rows in the corresponding list. The [template](../templates/categories/settings.html) renders the parent's color and the child's own icon using shared style filters. Reading the overview leaves the budget revision and records untouched.

**Category forms.** GET `/settings/categories/create/` or `/settings/categories/<id>/edit/` returns an owned draft, active top-level parent choices and the budget revision as a decimal string. POST to the same URL with the revision and the applicable fields. The [form](../categories/forms.py) normalizes names, validates the level and shared style IDs, and checks active name uniqueness. It rejects parent changes or inherited attribute submissions during child editing. The [view](../categories/views.py) delegates writes to the existing category services, which check the revision again under the budget lock. Field validation returns 422, stale revisions return 409, and successful writes return 201 for creation or 200 for editing. A single shared modal uses the returned draft revision and reloads the overview after success. No fresh revision is fetched automatically after a failed or uncertain save.

**Income source forms.** GET `/settings/sources/create/` or `/settings/sources/<id>/edit/` returns the draft revision and saved source data when editing. The [form](../categories/forms.py) shares the catalogue name and style fields and validates normalized names against the reserved label and active source names using the source service's helpers. POST submits only the revision, name, icon and color. The [view](../categories/views.py) resolves active owned sources and calls the existing source services. It follows the category form response and retry contract. Saved style remains intact on rename. Source creation produces a catalogue record without a payout schedule or receipt.

**Catalogue archive actions.** The [action views](../categories/action_views.py) accept CSRF-protected POST requests for category archive, restoration and deletion or source archive and restoration. A request without a confirmation signature returns a read-only proposal with the affected names, retained archived children and budget revision. A restoration conflict returns an unsigned proposal and field errors for conflicting names. After corrections, request a new signed proposal and confirm it separately. The confirmed POST delegates to the existing service and rechecks the proposal under the budget lock. A stale revision or mismatched confirmation returns 409. The selector groups archived children under owned roots and independently archived children under active parents, deriving counts from the materialized rows.

### Envelopes in 0.3.0

**After PR #19 (D391–D398).** The [funding journal](../envelopes/funding_models.py) records standalone allocations and purchase funding. The [posting service](../transactions/services.py) creates the purchase line, any inline envelope and category, its funding and one cash debit under the same budget lock. The [correction service](../transactions/corrections.py) replaces dependent purchase events when needed. The [funding reader](../envelopes/funding.py) supplies balances and monthly history for active and archived envelopes. Historical category mappings support search without creating assignments. The earlier catalogue and empty-history descriptions below describe stages before the refactor.

**Stage 3.5 (D411).** Account movements live in `accounts`, operations, submissions and transaction revisions in `transactions`, and the [funding journal](DATABASE.md#block-3-funding-journal) in `envelopes`. The [shared calculation](../envelopes/funding.py) reads cash and assignments separately. Each posting service owns its outer transaction and advances the budget revision once. [Standalone assignments](../envelopes/allocations.py) use the same lock and submission keys. A pending upgrade blocks ordinary access until [activation](../budgets/management/commands/activate_funding.py).

**Stage 3.6a (D399, D406, D410).** The [account projection](../accounts/confirmations.py) uses the current cash and positive assignments from the funding journal calculation. It applies the opening delta to cash and preserves the assignment and overdraft state. A revision check after the journal reads rejects mixed previews. Opening corrections and lifecycle confirmations sign the projected figures and recompute them under the budget lock. The [browser](../static/accounts/funding.js) displays server-formatted amounts. It never submits calculated balances as financial inputs.

**Stage 3.6b (D405).** New income uses the shared cash projection. The [receipt projection](../transactions/receipt_funding.py) computes available choices from current balances and the original receipt UUID. The [correction service](../transactions/corrections.py) signs the proposed amounts, account changes and funding plan. It repeats validation under the budget lock and commits envelope entries, the corrected cash movement, the account balances and one revision atomically. An unfinished release can be previewed but cannot be posted. See the [limits on restoration](BUSINESS_LOGIC.md#increasing-a-corrected-receipt).

**Stage 3.7a (D385, D399).** Creation and correction share the [transfer projection](../transactions/transfer_funding.py). A correction reverses the original effects in memory before projecting the replacement. Confirmation saves the cash pair, optional fee, affected funding events and revision atomically. The current forms reject explicit allocation instructions. These remain service-only pending the Block 4 dialog review.

**Stage 3.7b (D319, D336, D400, D404).** [Reconciliation](../transactions/reconciliation.py) and [corrections](../transactions/corrections.py) share a [funding projection](../transactions/reconciliation_funding.py). On confirmation, recompute under the budget lock. Commit the check, any cash adjustment, dependent releases, cached balance and revision together. A financial correction reverses only the original dependent entries in memory, then replaces them atomically after review. A comment change keeps the original check and releases.

**Stage 2.7.** The [archive](../templates/envelopes/archive.html) uses the account archive layout and the envelope details and history components. Active and archived reads use separate URLs. The [lifecycle service](../envelopes/lifecycle.py) prepares and rechecks signed actions under the budget write protocol. Archive clears favorites and direct defaults on both active and archived categories. An override losing its envelope opts out if it would otherwise fall back to another parent default. Restoration does not recreate links. A required rename appends one version. Only confirmed deletion of an unused envelope removes its technical versions.

An envelope target is independent of its balance. Check funding dependencies before deletion and add plan dependencies when planning ships.

**Stage 2.6.** The existing details dialog requests [monthly history](../envelopes/history.py) separately from the settings draft. The read-only endpoint checks the active envelope and category against the owner's budget. A parent filter includes its active children. Filtering changes only the list. The monthly spending figure comes from the full month. The [dialog controller](../static/envelopes/history.js) cancels obsolete requests and keeps period changes local to the dialog.

Never infer past funding from today's category defaults. The archive uses the same history reader.

**Stage 2.5 (D380).** [Category links](../categories/envelope_links.py) resolve a draft against the active catalogue. Settings and inline creation submit one choice. The envelope editor submits the selected IDs and separately identifies whole branches. Omitting the selection preserves existing links. An empty selection detaches the envelope. The saving service rechecks the signed reassignment preview inside the budget transaction. Changing only links advances the budget revision without adding an envelope version or changing cash history.

**Stage 1.3 (D370).** The [envelopes app](ENVELOPE_DESIGN.md) owns current settings and version history. Its [services](../envelopes/services.py) accept a complete draft for creation or editing and a separate desired state for star changes. The server chooses a slot. The [budget write protocol](../budgets/transactions.py) serializes envelope and catalogue writes using the same revision. Targets use the [shared money parser](../shared/money.py). Block 2 adds category defaults and archive actions. Block 3 introduces funding records.

**Stage 1.4.** The [overview](../envelopes/views.py) shares the [budget month picker](../shared/months.py) with Home. The [selector](../envelopes/selectors.py) reads active envelopes in creation order, counts archived rows separately and checks for active accounts. It builds five groups even when the budget is empty. The [browser](../static/envelopes/overview.js) filters the rendered cards and sorts within each group using Russian collation or signed kopecks. Filtering leaves the summary and group balances unchanged.

**Stage 1.5.** The [HTTP handlers](../envelopes/views.py) validate [form data](../envelopes/forms.py) and pass a complete draft or an explicit favorite state to the storage services. Opening a card fetches its active settings and revision. Details, the editor preview and the overview use the same [card data](../envelopes/selectors.py) and [folded icon](../templates/envelopes/icon.html). The [editor](../static/envelopes/editor.js) requests a signed comparison when the type changes. Successful saves reload the selected month. Star changes update the current card, open details and active filters in place.

### Future modules

- Planning stores expectations and supports future periods, templates and annual comparisons.
- Accounts track real balances and movements. Envelopes assign money across accounts.
- Reporting derives actuals from transactions and compares them with plans.
- Savings tracks goals and contributions. Forecasts use eligible funds and spending history.
- Notifications use commitment schedules and spending thresholds for in-app warnings. Telegram alerts follow in version 1.0.

These responsibilities describe behavior. See the [block 4 plan](DEVELOPMENT_PLAN.md#block-4-stages) for module boundaries. Follow the [approved stage 4.1 design](BLOCK_4_DESIGN.md). A purchase affects several views, so the implementation must keep them consistent if a write fails or is retried.

See the [data model](DATABASE.md), [API scope](#api-scope) and [security requirements](SECURITY.md).
