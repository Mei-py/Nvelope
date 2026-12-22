# Nvelope development plan

The MVP interview closed at Q1062. This is a proposed task breakdown for the [agreed milestones](ROADMAP.md#approved-personal-mvp). Block 0.1.0.1 was merged in PR #1. Block 0.1.0.2 is pending owner review. Later blocks are planned. An approved mockup describes a design and does not establish that a screen works.

## How to deliver a block

Work through each numbered block in dependency order. A block ends with working behavior, tests, updated English documentation and a demonstration to the owner. Report the checks performed, failures and remaining gaps. Wait for the owner's review before starting the next block (Q1061). Check laptop and mobile layouts as each page is built. Keep the [release boundaries](ROADMAP.md#personal-mvp-scope-review) visible during review.

Use [engineering rules](ENGINEERING.md) throughout. The [verification scenarios](TESTING.md) cover multiple releases. Select cases by release and add a regression test when a defect is fixed.

## 0.1.0 · Foundation and first use

1. **Project skeleton.** Create the Django project, local PostgreSQL service, Docker Compose configuration, environment example without credentials, migration path and health check. Set up pytest and Playwright smoke tests and GitHub Actions on push. Verify startup from a fresh checkout, database persistence across restarts and the test workflow. Record the commands actually run.
2. **Access.** Implement [sign-in](UI_UX.md#sign-in-and-first-use), sign-out, password changes, admin-managed users and reset, session choices and temporary throttling. Test two users, protected URLs, form submissions and fragments. Verify no finance models appear in admin. After sign-in, show a temporary protected page with password change and sign-out until the main interface is ready (D230).
3. **Shared interface.** Build the page shell, navigation, two themes, reusable fields, dialogs, feedback, shared palette and icon picker. Review actual-size typography and accessibility with the owner. Verify user preferences persist and financial data starts empty.
   - **Stage 3.9 (D239).** The [icon catalogue](../shared/icons.json) now stores 482 icons in 15 ordered groups. The [loader](../shared/icons.py) reads these groups directly. IDs, names, SVG paths and display order match the previous CSV catalogue.
   - **Stage 3.10 (D240).** The [palette](../shared/palette.json) stores all 80 colors in display order with nested light and dark shades. Keep IDs as two-digit strings so saved selections retain leading zeros.
4. **Accounts and categories.** Build account cards, creation, default selection, opening balances, independent inclusion switches, categories and income sources. Store opening balances as dated movements. Check totals, duplicate names, permissions and first-account defaults.
5. **First use.** Connect the optional four steps, saved progress when moving back, partial completion and [empty Home](UI_UX.md#sign-in-and-first-use). Verify skipping, first-account creation and the transition to the regular banner. Complete cross-page actions as their destinations ship.

## 0.2.0 · Cash movements

1. **Posting.** Build atomic writes, ownership checks, duplicate submission protection and balance reconstruction. Record income and single-line expenses from available funds. Exercise retries and concurrent edits. Return to income entry after creating a missing account.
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

- Before the first block, verify the local Docker environment and select compatible runtime and test dependency versions. The local quality checks target Python 3.13. Extend the existing Ruff workflow with pytest and Playwright.
- During each block, design the tables, indexes, migrations and module boundaries for its use cases. Keep [future schema questions](DATABASE.md#questions-before-schema-design) separate from current needs.
- Review the provisional choice of Manrope on working screens (D231). Fredoka 700 is agreed for the wordmark. Treat Sign-in and Accounts artwork as provisional. Prepare usable assets from the approved previews.
- Before server deployment, choose the VPS provider, domain, scheduling mechanism and backup destination. Document secrets handling, restoration and rollback without publishing credentials.
