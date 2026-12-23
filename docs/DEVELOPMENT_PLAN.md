# Nvelope development plan

The MVP interview closed at Q1062. Blocks 1-3 of 0.1.0 were merged in PRs #1-#3. The block 4 interview closed with [D241-D256](DECISIONS.md). Stage 4.1 is approved (D257-D271). Block 4 implementation has not started. An approved mockup describes a design. Verify working behavior separately. See the [agreed milestones](ROADMAP.md#approved-personal-mvp).

## How to deliver a block

Work through each numbered block in dependency order. A block ends with working behavior, tests, updated English documentation and a demonstration to the owner. Report the checks performed, failures and remaining gaps. Wait for the owner's review before starting the next block (Q1061). Check laptop and mobile layouts as each page is built. Keep the [release boundaries](ROADMAP.md#personal-mvp-scope-review) visible during review.

Use [engineering rules](ENGINEERING.md) throughout. The [verification scenarios](TESTING.md) cover multiple releases. Select cases by release and add a regression test when a defect is fixed.

## 0.1.0 · Foundation and first use

1. **Project skeleton.** Create the Django project, local PostgreSQL service, Docker Compose configuration, environment example without credentials, migration path and health check. Set up pytest and Playwright smoke tests and GitHub Actions on push. Verify startup from a fresh checkout, database persistence across restarts and the test workflow. Record the commands actually run.
2. **Access.** Implement [sign-in](UI_UX.md#sign-in-and-first-use), sign-out, password changes, admin-managed users and reset, session choices and temporary throttling. Test two users, protected URLs, form submissions and fragments. Verify no finance models appear in admin. Block 3 replaced the temporary protected page (D230) with the shared interface.
3. **Shared interface.** Build the page shell, navigation, two themes, reusable fields, dialogs, feedback, shared palette and icon picker. Review actual-size typography and accessibility with the owner. Verify user preferences persist and financial data starts empty.
   - **Stage 3.9 (D239).** The [icon catalogue](../shared/icons.json) now stores 482 icons in 15 ordered groups. The [loader](../shared/icons.py) reads these groups directly. IDs, names, SVG paths and display order match the previous CSV catalogue.
   - **Stage 3.10 (D240).** The [palette](../shared/palette.json) stores all 80 colors in display order with nested light and dark shades. Keep IDs as two-digit strings so saved selections retain leading zeros.
4. **Accounts and categories.** Follow the [14 planned stages](#block-4-stages) for personal budgets, accounts, dated opening movements, expense categories, income sources and both catalogues.
5. **First use.** Connect the optional four steps, saved progress when moving back, partial completion and [empty Home](UI_UX.md#sign-in-and-first-use). Verify skipping, first-account creation and the transition to the regular banner. Complete cross-page actions as their destinations ship.

### Block 4 stages

Stage 4.1 [technical design](BLOCK_4_DESIGN.md) is complete and approved (D257-D271). Stages 4.2 onward are planned. Use one branch from main and one PR. Start each stage only on the owner's instruction. Report changed files, checks, gaps, a short lesson and manual verification steps in Russian. Wait for review before continuing. Obtain explicit approval for commits, push and PR creation. Review Actions together. The owner merges.

Proposed Django modules: `budgets` (Budget), `accounts` (Account, AccountMovement) and `categories` (ExpenseCategory, IncomeSource). Keep access and shared controls in their existing modules. Follow [ownership](ARCHITECTURE.md#personal-budget-ownership), [financial rules](BUSINESS_LOGIC.md), [schema](DATABASE.md) and [verification scenarios](TESTING.md). Build tests and update English documentation at each stage.

| Stage | Work and review criteria |
| --- | --- |
| 4.1 | **Design complete.** Approved the five-table schema, provisioning policy, financial calendar, revision and retry controls, archiving, name normalization and budget-first locking. Implementation starts separately at 4.2. |
| 4.2 | Create Budget first, protect its owner link and backfill existing users. Apply the Europe/Moscow default and verify IANA data on Windows and in Docker (D266). Verify synchronous Django signal provisioning and outer transaction coverage for new users (D265). Then add Account and AccountMovement, dated openings, exact current balances, budget-scoped indexes and default constraints. Test clean and upgrade migrations (D255-D256). |
| 4.3 | Create accounts and a single opening movement, including zero, atomically. Apply type defaults, name checks and first-account selection. Race independent PostgreSQL requests and test rollback and retries (D241, D243-D244). |
| 4.4 | Implement both totals, group totals, default changes, newest-first ordering after the default, edits, inclusion previews and opening corrections before further movements. Maintain current balances through one Django service. Test stale submissions and read-only `verify_balances` (D242, D245, D255). |
| 4.5 | Show updated account images for owner approval before UI work. Include empty, populated, mobile, create, edit, correction, confirmation and error states. Use the updated Baksik artwork, palette and components from block 3 in both themes. Treat the bank-card scene as provisional pending review.
| 4.6 | Build the account overview, group counts, totals, session-only collapse and temporary balance concealment. Keep future controls visible and disabled without tooltips across the product (D246). Check navigation and both themes. |
| 4.7 | Connect creation and editing forms, manual icons and colors, live preview, private bank suggestions, default selection, opening correction and confirmed inclusion changes. Test keyboard use, direct submissions and two-user isolation. |
| 4.8 | Add budget-scoped category and source models and migrations. Enforce two category levels, one active name space across both levels, shared branch color and spending type, individual icons, source name constraints and protected references (D247-D251, D254). |
| 4.9 | Implement catalogue management. Test branch archive and selective restoration, confirmed deletion of unused entries, conflicts, source archive and restoration, reserved names and cross-budget denial. Add checks for future dependencies when their modules ship. |
| 4.9.1 | Review category and subcategory names, types, icons and colors with the owner. Prepare and validate the full expense preset catalogue. Keep budgets empty (D252). |
| 4.9.2 | Approve known income source names, styles and a fallback. Prepare and validate the catalogue. Connect name-based suggestions, manual overrides and rename preservation without creating user data (D253). |
| 4.10 | Show Settings images for approval before implementation. Cover both catalogues, empty states, forms, archive, restoration, conflicts and deletion in both themes and on mobile. |
| 4.11 | Integrate the two catalogues into Settings. Verify hierarchy, styling, archive counts, confirmations, disabled future controls, responsive layouts and existing profile actions. |
| 4.12 | Run local quality checks, full pytest and Playwright suites, migration, persistence, balance and concurrency checks. Complete independent finance, security, design and final code reviews without duplicate work. Update documentation and changelog, demonstrate the block and report gaps. |

**Dependencies.** Budget ownership precedes both model groups. The account service precedes account screens. Category and source validation precedes their preset catalogues. Both image reviews precede the corresponding interface work. Follow the table in order even when tasks are technically independent.

**Release boundaries.** Block 5 connects optional setup and preset selection. Version 0.2.0 adds actual receipts, expenses, transfers, reconciliation, account archive and movement history. Envelope links and allocation follow in 0.3.0. Account tables and manual ordering remain in 1.0.

**Open details.** Confirm the order of account type groups. D245 governs cards within groups. D247 defines the scope of category uniqueness. Chart drill-down and historical reporting after spending type changes remain deferred.

## 0.2.0 · Cash movements

1. **Posting.** Reassess a separate Submission table for retry protection (D268). Build atomic writes, ownership checks, duplicate submission protection and balance reconstruction. Record income and single-line expenses from available funds. Exercise retries and concurrent edits. Return to income entry after creating a missing account.
2. **Account operations.** Add transfers, fees, reconciliation, adjustments, balance history, chart and account archive. Test a transfer with a fee and a reconciliation difference. Verify that only the fee affects spending.
3. **History.** Implement date navigation, search, filters, daily totals and supported edits and deletions. Verify totals over all matching rows and reversal of linked changes. Extend history with split lines in 0.3.0.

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
2. Add monthly analytics and navigation back to filtered transactions or envelope history. Reconcile category totals, savings, plan variances and earlier corrections across views. Verify the approved light and dark layouts.

## 0.8.0 · Personal MVP verification and private release

1. Run the [April walkthrough](TESTING.md#april-budget-walkthrough) through May with Playwright and verify accounting results in pytest. Include a second user, a stale submission, an edited prior transaction and an unresolved deficit. Check both themes and representative desktop, laptop and phone widths.
2. Fix failures and rerun affected checks. Record known limitations. Review the working monthly workflow with the owner before private deployment.
3. Prepare the [private deployment](DEPLOYMENT.md), verify HTTPS, scheduled jobs and encrypted off-server backups, rehearse restoration and rollback, then verify the deployed application from a phone and computer.

## Later releases

- **1.0.** Use the [deferred work list](ROADMAP.md#version-10). Plan workflow improvements, templates, refunds, history recovery and deeper reporting separately.
- **2.0 preparation.** Run a dedicated [load testing stage](TESTING.md#pre-launch-load-testing) after the personal MVP and before public access (D236). Review results, address bottlenecks and repeat affected scenarios.
- **2.0 launch.** Review capacity, registration, recovery and operational safeguards before opening the service to individual public users.
- **Further releases.** Scope native mobile, family budgets and advanced integrations separately. See [later releases](ROADMAP.md#later-releases).

## Decisions left to implementation

- During each block, design the tables, indexes, migrations and module boundaries for its use cases. Keep [future schema questions](DATABASE.md#open-questions-for-future-releases) separate from current needs.
- Review the provisional choice of Manrope on working screens (D231). Fredoka 700 is agreed for the wordmark. Treat Sign-in and Accounts artwork as provisional. Prepare usable assets from the approved previews.
- Before server deployment, choose the VPS provider, domain, scheduling mechanism and backup destination. Document secrets handling, restoration and rollback without publishing credentials.
