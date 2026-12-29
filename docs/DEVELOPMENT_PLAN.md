# Nvelope development plan

Version 0.1.0 is complete. Blocks 1–4 merged in PRs #1–#5. See the [verification results](TESTING.md#version-010-verification). Version 0.2.0 is complete. The next milestone is 0.3.0, covering envelopes and funding. See [verification](TESTING.md#version-020-local-verification). The optional first-use walkthrough moves to 0.8.0 ([D275](DECISIONS.md)). An approved mockup describes a design. Verify working behavior separately.

## How to deliver a block

Work through each numbered block in dependency order. A block ends with working behavior, tests, updated English documentation and a demonstration to the owner. Report the checks performed, failures and remaining gaps. Wait for the owner's review before starting the next block (Q1061). Check laptop and mobile layouts as each page is built. Keep the [release boundaries](ROADMAP.md#personal-mvp-scope-review) visible during review.

Use [engineering rules](ENGINEERING.md) throughout. The [verification scenarios](TESTING.md) cover multiple releases. Select cases by release and add a regression test when a defect is fixed.

## 0.1.0 · Foundation, accounts and catalogues

1. **Project skeleton.** Create the Django project, local PostgreSQL service, Docker Compose configuration, environment example without credentials, migration path and health check. Set up pytest and Playwright smoke tests and GitHub Actions on push. Verify startup from a fresh checkout, database persistence across restarts and the test workflow. Record the commands actually run.
2. **Access.** Implement [sign-in](UI_UX.md#sign-in-and-first-use), sign-out, password changes, admin-managed users and reset, session choices and temporary throttling. Test two users, protected URLs, form submissions and fragments. Verify no finance models appear in admin. Block 3 replaced the temporary protected page (D230) with the shared interface.
3. **Shared interface.** Build the page shell, navigation, two themes, reusable fields, dialogs, feedback, shared palette and icon picker. Review actual-size typography and accessibility with the owner. Verify user preferences persist and financial data starts empty.
   - **Stage 3.9 (D239).** The [icon catalogue](../shared/icons.json) now stores 482 icons in 15 ordered groups. The [loader](../shared/icons.py) reads these groups directly. IDs, names, SVG paths and display order match the previous CSV catalogue.
   - **Stage 3.10 (D240).** The [palette](../shared/palette.json) stores all 80 colors in display order with nested light and dark shades. Keep IDs as two-digit strings so saved selections retain leading zeros.
4. **Accounts and categories.** Follow the [stage plan](#block-4-stages) for personal budgets, accounts, dated opening movements, expense categories, income sources and both catalogues.

**Home delivery.** The first Home screen follows income and expense entry in 0.2.0 (D276). The full dashboard and reports follow in 0.7.0.

### Block 4 stages

Stage 4.1 [technical design](BLOCK_4_DESIGN.md) is complete and approved (D257-D271). Stage 4.2 has separate owner reviews for budgets (4.2.1) and account storage (4.2.2). Use one branch from main and one PR. Start each stage only on the owner's instruction. Report changed files, checks, gaps, a short lesson and manual verification steps in Russian. Wait for review before continuing. Obtain explicit approval for commits, push and PR creation. Review Actions together. The owner merges.

Django modules: `budgets` (Budget), `accounts` (Account, AccountMovement) and `categories` (ExpenseCategory, IncomeSource). Keep access and shared controls in their existing modules. Follow [ownership](ARCHITECTURE.md#personal-budget-ownership), [financial rules](BUSINESS_LOGIC.md), [schema](DATABASE.md) and [verification scenarios](TESTING.md). Build tests and update English documentation at each stage.

| Stage | Work and review criteria |
| --- | --- |
| 4.1 | **Accepted.** Approved the five-table schema, provisioning policy, financial calendar, revision and retry controls, archiving, name normalization and budget-first locking. |
| 4.2.1 | **Accepted.** Personal Budget, protected ownership, backfill, financial calendar and initial revision. See [checks](TESTING.md#personal-budgets-d256). |
| 4.2.2 | **Accepted.** Account and AccountMovement storage, exact amounts, dated openings, budget-scoped indexes and constraints. See [migration and concurrency checks](TESTING.md#account-storage-422). |
| 4.3 | **Accepted.** Atomic account creation with dated opening, type defaults, default selection, revision checks and safe retries. See [service tests](TESTING.md#account-creation-service-43). |
| 4.4 | **Accepted.** Account summaries, private bank suggestions, edits, default replacement, signed inclusion previews, opening corrections and read-only diagnosis. See [checks](TESTING.md#account-edits-and-reporting-44). |
| 4.5 | **4.5.1 through 4.5.7 accepted.** See [desktop previews](UI_UX.md#accounts-overview), [account dialogs](UI_UX.md#account-creation) and [mobile previews](UI_UX.md#mobile-account-previews). |
| 4.6 | **Accepted.** Account overview. Keep future controls visible and disabled without tooltips (D246). |
| 4.6.1 | **Accepted.** The authenticated account view supplies the owner's overview. |
| 4.6.2 | **Accepted.** Render the desktop summary, groups, counts, totals, cards, archive count and empty state. |
| 4.6.3 | **Accepted.** Collapse groups and conceal all or individual amounts for the current overview visit. |
| 4.6.4 | **Accepted.** Responsive account overview in both themes, including long names and large balances. |
| 4.6.5 | **Accepted.** Checked independent totals, owner isolation, desktop and mobile navigation, and empty and populated layouts in both themes. |
| 4.7 | **Accepted.** Account creation and editing. Follow the [approved dialogs](UI_UX.md#account-creation). |
| 4.7.1 | **Accepted.** Creation fields, switches and draft validation. |
| 4.7.2 | **Accepted.** Manual icon and color selection, private bank suggestions and live card preview. |
| 4.7.3 | **Accepted.** Save accounts, confirm explicit default replacement during creation, refresh the overview and prevent duplicates on retry. |
| 4.7.4 | **Accepted.** Edit account details, confirm default replacement and preview changes to both inclusion settings. The current balance is read-only. |
| 4.7.5 | **Accepted.** Correct the initial amount and date with a signed preview of both totals. Preserve the existing opening movement. |
| 4.7.6 | **Accepted.** Preserve drafts, warn before refreshing and safely retry after failed validation or an unknown save result. Verify concurrent edits across two tabs. |
| 4.7.7 | **Accepted.** Adapt account dialogs and confirm keyboard interaction in both themes at phone and tablet widths. |
| 4.7.8 | **Accepted.** Full local regression suite, direct submissions, owner isolation, financial consistency, confirmations and visual checks. Manual account creation requires explicit type selection (D261). |
| 4.8 | **Accepted.** Budget-scoped expense and income catalogues (D247-D251, D254). |
| 4.8.1 | **Accepted.** Expense category and subcategory definitions, inherited style and type, and parent validation. |
| 4.8.2 | **Accepted.** Income source definition, name and shared style validation. |
| 4.8.3 | **Accepted.** Registered the catalogue app and applied the initial PostgreSQL migration with row constraints and partial unique indexes. |
| 4.8.4 | **Accepted.** Model validation, direct database checks, concurrent name inserts, migration upgrade and reversal. |
| 4.9 | **Accepted.** Expense and income catalogue services. Add checks for future dependencies when their modules ship. |
| 4.9.0.1 | **Accepted.** Create and edit expense categories and subcategories under the budget lock. |
| 4.9.0.2 | **Accepted.** Confirm category archives and restore only the original batch, resolving name conflicts atomically. |
| 4.9.0.3 | **Accepted.** Confirm single-category deletion and block active or archived child references. |
| 4.9.0.4 | **Accepted.** Create, edit, archive and restore income sources with normalized names, saved style, and signed archive and restoration previews. |
| 4.9.0.5 | **Accepted.** Catalogue transactions, conflicts, ownership and integrity, including concurrent account and catalogue writes. |
| 4.9.1 | **Deferred beyond the personal MVP (D272).** Users create expense categories from an empty list. No expense preset catalogue. |
| 4.9.2 | **Deferred beyond the personal MVP (D273).** Create sources with a manually selected name, icon and color. The existing source service already supports this. |
| 4.10 | **4.10.1 through 4.10.5 accepted.** Settings mockups cover both catalogues, empty states, forms, archive, restoration, conflicts and deletion in both themes and on mobile. |
| 4.10.1 | **Accepted.** Filled and empty desktop Settings mockups in both themes with the existing neutral Baksik in Profile (D274). |
| 4.10.2 | **Accepted.** Desktop category and subcategory creation and editing mockups in both themes. |
| 4.10.3 | **Accepted.** Desktop income source creation and editing mockups in both themes. |
| 4.10.4 | **Accepted.** Filled and empty inline archives, confirmations, restoration conflicts, field validation and recovery mockups in both themes. |
| 4.10.5 | **Accepted.** Mobile Settings overview, catalogue forms, archives, confirmations and errors in both themes. |
| 4.11 | **Accepted.** Integrated the two catalogues into Settings with hierarchy, styling, archive counts, confirmations, disabled future controls, responsive layouts and existing profile actions. |
| 4.11.1 | **Accepted.** Read-only filled and empty Settings overview with owner-scoped lists, branch expansion, archive counts and profile actions. |
| 4.11.2 | **Accepted.** Category and subcategory creation and editing forms in both themes. |
| 4.11.3 | **Accepted.** Income source creation and editing forms in both themes. |
| 4.11.4 | **Accepted.** Archive, restoration, eligible category deletion, signed confirmations, restoration conflict handling and error recovery. |
| 4.11.5 | **Accepted.** Final mobile integration and interaction checks in both themes. |
| 4.12 | **Accepted.** Local quality, regression, migration, persistence, balance and independent review checks completed. See [final verification](TESTING.md#block-4-final-verification). CI passed and the owner merged PR #5. |

**Release boundaries.** Users can create categories and income sources in Settings. Expense presets remain outside the personal MVP (D272). Version 0.2.0 adds actual receipts, expenses, transfers, reconciliation, account archive and movement history. Envelope links and allocation follow in 0.3.0. Account tables and manual ordering remain in 1.0.

**Open details.** D247 defines the scope of category uniqueness. Chart drill-down and historical reporting after spending type changes remain deferred.

## 0.2.0 · Cash movements

**Stage 2.1.** The owner selected [option B](DATABASE.md#cash-movements-in-020) for expense lines and submission tracking (D297).

**Stage 2.2.** Models and migrations are implemented and [locally verified](TESTING.md#cash-movement-storage-22).

**Stage 2.3.** Atomic posting, balance checks and updates, overdraft confirmation and retry handling are [locally verified](TESTING.md#cash-posting-23).

**Stage 3.** Expense entry is available under Operations. It includes a balance preview, repeated entry, first-account and category creation, explicit overdraft confirmation and a separate missing-income save. See [verification](TESTING.md#expense-entry-3) and [screenshots](UI_UX.md#quick-expense-entry). The owner verified expense entry locally.

**Stage 4.** Standalone income and missing income now share the [income dialog](UI_UX.md#income-entry). The owner can record income without a source, create an account or source inline and preview the resulting balance. [Local verification](TESTING.md#income-entry-4) is complete. Income and expenses merged in PR #7.

**Initial Home.** The owner accepted the [locally verified screen](TESTING.md#initial-home-in-020) with the larger mascot and unchanged banner height. The [review update](UI_UX.md#initial-home-in-020) adds a fourth empty section for warnings and a disabled allocation button (D342). Operations receives the selected month. Step 4 adds full history and corrections.

**Stage 3.1 · Transfer storage.** The owner approved the [transfer dialogs](UI_UX.md#transfer-entry-q483q491) and [schema](DATABASE.md#transfer-storage-in-stage-31-d316). Models and migrations are [verified locally](TESTING.md#transfer-storage-31).

**Stage 3.1 · Transfer posting.** The [service](../transactions/transfers.py) previews and posts transfers with optional fees, confirms overdrafts, updates both balances and handles retries under the budget lock. [Local posting checks](TESTING.md#transfer-posting-31) passed. The shared form opens from Home, Accounts and Operations. Home shows transfers and includes fees in monthly spending. [Transfer entry checks](TESTING.md#transfer-entry-31) passed locally. Merged in PR #9.

**Stage 3.2 · Reconciliation.** The owner approved the [dialog designs](UI_UX.md#account-reconciliation-archive-and-details) and [storage model](DATABASE.md#reconciliation-storage-in-stage-32-d321). Models and migrations passed [local storage checks](TESTING.md#reconciliation-storage-32). The [confirmation service](../transactions/reconciliation.py) passed [local posting checks](TESTING.md#reconciliation-service-322). The dialog and HTTP endpoints passed [local checks](TESTING.md#reconciliation-dialog-323). The owner verified the working dialog.

**Stage 3.3 · Account archive.** The owner verified [archiving, deletion and restoration](UI_UX.md#account-archive). PostgreSQL enforces a zero balance for archived accounts. The [services](ARCHITECTURE.md#accounts) require signed confirmation and preserve transaction history. See 4.1.4 for opening filtered history from an archive row.

**Stage 4.1.1 · History service.** The [read service](../transactions/history.py) groups entries by day and calculates daily and period totals by account and operation type. It shares fee handling with Home (D329). [Service tests](../tests/test_transaction_history.py) passed locally.

**Stage 4.1.2 · Search and pagination.** [Search, combined filters](../transactions/history_filters.py) and batches of 50 passed local service tests. See 4.1.4 for navigation links.

**Stage 4.1.3 · Transactions page.** The [history screen](UI_UX.md#history) supports month navigation, a custom date range, search, filters, daily groups and loading more rows. [Page checks](TESTING.md#transactions-list) cover both themes at desktop and phone widths. See 4.2 for editing and deletion.

**Stage 4.1.4 · History navigation.** Home keeps the selected month. Account cards open the current month, with separate edit and visibility controls. Archive links use the last visible month and the selected account appears in a removable chip (D333–D335).

**Stage 4.1.5 · History checks.** Local service and browser checks cover both themes, desktop and phone layouts, date ranges, combined filters, account navigation, paged totals and recovery after a failed refresh.

**Stage 4.2 · Corrections.** [Corrections](TESTING.md#transaction-corrections-in-020) cover income, ordinary expenses, transfers with fees and balance adjustments (D336–D339). The original reconciliation snapshot survives adjustment changes. The owner accepted the working block. PR #12 merged into main and passed GitHub Actions.

1. **Income and expenses.** Build atomic writes, ownership checks, duplicate submission protection and balance reconstruction. Record income and single-line expenses. Test missing income entry from an expense draft and explicit overdraft confirmation (D277), retries and concurrent edits. Resume income or expense entry after first-account creation (D218, D292). Preserve the expense draft and select the new account.
2. **Initial Home (D276, D298, D299, D300, D303).** Offer first-account creation, today’s account total, a monthly summary with income, spending and their difference, the five latest transactions in the selected month and quick income and expense entry. Open a read-only dialog from each recent transaction. Refresh the affected amounts and list after saving.
3. **Account operations.** Add transfers, fees, reconciliation, adjustments, account archiving and restoration. Verify the [archive and deletion rules](BUSINESS_LOGIC.md#archiving), including replacement of the default account. Test a transfer with a fee and a reconciliation difference. Verify that only the fee affects spending.
4. **History.** In 4.1 add date navigation, search, filters and daily totals. Open Transactions filtered to the selected account from its card (D322). In 4.2 add supported edits and deletions. Add “Редактировать” and “Удалить” to the Home transaction dialog in this block (D304). Preserve the selected month and year when opening history from “Все операции” on Home (D305). Verify totals over all matching rows and reversal of linked changes. Extend history with split lines in 0.3.0.

## 0.3.0 · Envelopes and funding

1. **Organization.** Implement the five groups, cards, favorites, category links, details, movement history and archive. Preserve historical purposes after renames or changes.
2. **Distribution.** Implement receipt prompts, allocation suggestions, required-payment fill, manual reallocation and deficit coverage. Recheck balances on confirmation. Verify cancel, insufficient funds and simultaneous edits.
3. **Purchases.** Support split lines, mixed funding, line corrections and deletion scope. Check that the account is debited once, reports count each line once and the [grocery example](BUSINESS_LOGIC.md#plans-funding-and-spending) balances.

## 0.4.0 · Planning

1. Build calendar-month drafts for income, expenses, scheduled payments and savings. Preserve explicit zeros, copy into blanks and avoid duplicate occurrences.
2. Implement approval, the 48-hour correction window, plan versus actual and month transitions. Verify that approval moves no money and reallocation leaves the approved plan unchanged.

## 0.5.0 · Savings and reserves

1. Build goals, the emergency fund, deposits, releases and internal movements. Check progress with and without a monthly plan.
2. Connect budget-excluded savings accounts, transfers and reconciliation. Verify that moving assigned savings between accounts preserves the goal and a purchase counts once.

## 0.6.0 · Allowance and scheduled activity

1. Implement calendar and payday horizons, eligibility, reservations, shortfalls and same-day recalculation. Verify rounding, leap days and overlapping months against the [financial rules](BUSINESS_LOGIC.md#daily-allowance).
2. Add recurring occurrences, reminders, confirmation and rescheduling. Run due work with scheduled Django commands. Test duplicate runs, missed payments and partial receipts.

## 0.7.0 · Home and reports

1. Connect the full dashboard, quick actions, favorites, recent transactions, upcoming bills and prioritized warnings. Verify each shortcut, incomplete budgets and manual warning navigation.
2. Add the account balance chart (D322), monthly analytics and navigation back to filtered transactions or envelope history. Reconcile category totals, savings, plan variances and earlier corrections across views. Verify the approved light and dark layouts.

## 0.8.0 · Personal MVP verification and private release

1. Connect the [optional four-step walkthrough](UI_UX.md#sign-in-and-first-use) before the monthly verification. Reuse account, category and income source forms. Verify back navigation, skipping, early completion, both allowance modes and the transition from empty Home to the regular banner.
2. Run the [April walkthrough](TESTING.md#april-budget-walkthrough) through May with Playwright and verify accounting results in pytest. Include a second user, a stale submission, an edited prior transaction and an unresolved deficit. Check both themes and representative desktop, laptop and phone widths.
3. Fix failures and rerun affected checks. Record known limitations. Review the working monthly workflow with the owner before private deployment.
4. Prepare the [private deployment](DEPLOYMENT.md), verify HTTPS, scheduled jobs and encrypted off-server backups, rehearse restoration and rollback, then verify the deployed application from a phone and computer.

## Later releases

- **1.0.** Use the [deferred work list](ROADMAP.md#version-10). Plan workflow improvements, templates, refunds, history recovery and deeper reporting separately.
- **2.0 preparation.** Run a dedicated [load testing stage](TESTING.md#pre-launch-load-testing) after the personal MVP and before public access (D236). Review results, address bottlenecks and repeat affected scenarios.
- **2.0 launch.** Review capacity, registration, recovery and operational safeguards before opening the service to individual public users.
- **Further releases.** Scope native mobile, family budgets and advanced integrations separately. See [later releases](ROADMAP.md#later-releases).

## Decisions left to implementation

- During each block, design the tables, indexes, migrations and module boundaries for its use cases. Keep [future schema questions](DATABASE.md#open-questions-for-future-releases) separate from current needs.
- Review the provisional choice of Manrope on working screens (D231). Fredoka 700 is agreed for the wordmark. Treat Sign-in artwork as provisional. Prepare usable assets from the approved previews.
- Before server deployment, choose the VPS provider, domain, scheduling mechanism and backup destination. Document secrets handling, restoration and rollback without publishing credentials.
