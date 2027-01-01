# Roadmap

See the [development plan](DEVELOPMENT_PLAN.md) for current progress and tasks, [requirements](PRD.md#approved-personal-mvp) for scope and [business rules](BUSINESS_LOGIC.md) for calculations.

## Interview history

The [decision log](DECISIONS.md) records approvals through Q1062. Screen references live in [interface requirements](UI_UX.md), including the [palette](design/envelope-palette.md) and [icon picker](UI_UX.md#icon-picker). Q100 in the first-use round refers to Q1001. The [April walkthrough](TESTING.md#april-budget-walkthrough) defines expected results through May rollover.

The MVP includes financial movement history. Settings history, previous names, account chart tooltips, archive search and icon search follow later. Check laptop and mobile layouts during implementation (Q995).

## Baksik illustrations

Follow the [character references](UI_UX.md#visual-direction). The smaller forehead spot appears on the viewer's right in the front view.

### MVP illustration inventory (Q972)

Keep the Q972 identifiers for the nine MVP page placements.

- 01 Sign-in — [waving Baksik](design/sign-in-baksik-v1.png), provisional
- 02 Home — [Baks with a piggy bank](../static/transactions/18-savings.png), approved for [initial Home](UI_UX.md#initial-home-in-020)
- 03 Accounts — [Baksik with a wallet](../static/accounts/11-wallet.png), replacing the [original bank card scene](design/accounts-baksik-v1.png)
- 04 Envelopes — [Baksik with a calculator and two envelopes](../static/envelopes/baksik-calculator.png). Use the combined total and sidebar in the [layout rules](UI_UX.md#envelopes)
- 05 Income distribution — [three envelopes](design/allocation-baksik-v1.png), approved preview
- 06 Transactions — [Baksik with a receipt](../static/transactions/21-receipt.png), approved for the [history summary](UI_UX.md#history) in 0.2.0 (D330)
- 07 Planning — [calendar and pencil](design/planning-baksik-v1.png), approved preview
- 08 Savings — [piggy bank](design/savings-baksik-v1.png), approved preview
- 09 Analytics — [paper chart](design/analytics-baksik-v1.png), approved preview

Item 12 ([empty budget](design/home-empty-v1.png)) was approved during first use. Item 28 is the [approved app icon](design/baksik-app-icon-v1.png) with a [48 px preview](design/baksik-app-icon-v1-48.png). Reuse transparent artwork across both themes.

**19–27 — one shared neutral placeholder.** Use the same [neutral Baksik](design/baksik-neutral.png) wherever an illustration accompanies income receipt, goal completion, either monthly outcome, a deficit, a payment shortfall, overspending, unallocated money or an application error. Keep contextual messages, amounts, priorities and actions. Defer dedicated reactions. Routine dialogs stay free of illustrations.

**10 Settings/Profile.** Reuse the [neutral Baksik](design/baksik-neutral.png) as a Profile placeholder in both themes during the MVP (D274).

**After MVP.** Defer dedicated artwork for 10 Settings/Profile, 11 initial setup, 13–16 first actions for accounts, envelopes, income and planning, and 17–18 empty archives. Share one box scene across both archives later. These decisions affect artwork only.

## Agreed release stages

| Stage | Goal |
| --- | --- |
| Personal MVP | Run a complete monthly budget for the owner. |
| Version 1.0 | Improve daily workflows and deepen reporting. |
| Version 2.0 | Complete [pre-launch load testing](TESTING.md#pre-launch-load-testing) before opening the free service to individual users. |
| Further development | Explore mobile access, family budgets and advanced integrations. |

## Approved personal MVP

Validate one complete personal budget period. The owner should be able to plan income and expenses, record receipts, fund envelopes, enter purchases, protect upcoming bills, see today's allowance and review actual spending and savings at month end.

The [MVP scope](PRD.md) defines included features. Start locally and move to a server after stabilization. Write tests alongside each feature. All milestones below are planned. Expense category presets and automatic income source styling are deferred beyond the personal MVP, with future scope to be reviewed (D272, D273).

| Milestone | Working result to verify |
| --- | --- |
| 0.1.0 | **Complete.** Sign in, manage accounts, expense categories and income sources, and verify isolation between users. |
| 0.2.0 | **Complete.** Record income and expenses, then use the initial Home screen to create the first account, see today’s account total, inspect recent transactions in a dialog and add transactions. Verify transfers, reconciliation, account archiving, filtered transaction history and corrections to income, expenses, transfers and balance adjustments. |
| 0.3.0 | Support one-time and monthly required payments (D423), allocate and reallocate funds, display favorite envelopes on Home (D439), split purchases across envelopes and review movements. |
| 0.4.0 | Plan a calendar month, compare actuals and copy the plan forward. |
| 0.5.0 | Fund and withdraw from goals and check progress against the monthly plan. |
| 0.6.0 | Choose calendar or payday mode, check the allowance across month boundaries and confirm upcoming payments. |
| 0.7.0 | Use dashboard actions and verify monthly category totals, income, savings and plan versus actual. |
| 0.8.0 | Connect optional first-use guidance, run the complete monthly workflow through rollover, fix defects and verify MVP readiness. |

## Personal MVP scope review

The following release assignments supersede earlier schedules for these features.

| Question | Personal MVP | Version 1.0 | Trade-off |
| --- | --- | --- | --- |
| Q520 | Individual reconciliation, missing entries, adjustments and last check dates | Optional multi-account review and combined save | More repeated checks, simpler confirmation and recovery |
| Q521 | Manual settlement and individual reassignment before archiving | Embedded transfer and bulk replacement | More steps when retiring an account |
| Q522 | Account and envelope cards, search and essential filters | Alternate table and list layouts with remembered view | Less density for large budgets |
| Q523 | Fixed group order and favorite selection | Manual ordering and saved collapsed groups | Less personalization |
| Q524 | Categories, subcategories, comments and five envelope groups | Shared tags, grouping and tag filters | Cross-category searches become less precise |
| Q525 | Quick entry, split purchases and scheduled payments | Reusable transaction templates | Repeated unscheduled purchases take more input |
| Q526 | Fixed 1,000 RUB prompt, manual allocation, suggestions, required payment fill, validation and review | Saved allocation drafts, other group fills and configurable prompt threshold | Users re-enter interrupted drafts. |
| Q527 | Balances, single-account checks and manual redistribution after a break | Guided 30-day return, bulk skipping and selective reset | Returning users resolve missed entries manually |
| Q528 | Actual savings assignments, transfers and reconciliation | Optional comparison links and discrepancy display | Users compare linked totals manually |
| Q529 | Monthly category totals, income, plan versus actual and savings | Donut chart and previous-month comparison | Users switch months to compare |
| Q530 | Baksik and prioritized actionable warnings with access to all issues | Optional tips, their setting and timed rotation | Users open additional warnings manually |

D322 supersedes Q516. Account cards open filtered Transactions in the MVP. The balance chart belongs in Analytics. The guided return in Q527 is separate from ordinary month rollover.

## Version 1.0

- Add a user-facing option to clear the budget and start over.

- Open the entire split purchase for editing from any line, highlight the selected line and allow adding a missing line.

- Support arithmetic expressions in the expense amount field.
- Add individual expense line comments and payment from multiple accounts for one purchase.

- Add a dedicated transaction details dialog in Operations and user-visible transaction change history.

- Add weekly, fortnightly, working-day and custom schedules and a user-selected allowance end date for irregular income.

- Show the allocation integrity check in Settings. The MVP runs the underlying check on every financial operation.

- Group accounts by bank, reorder accounts and categories, merge categories and move transactions in bulk.
- Add savings protection levels, savings account links, tags, full and partial refunds, duplication, 30-day trash, bulk edits and history export.
- Add custom period starts, budget templates, annual planning, goal completion forecasts, expense-based emergency fund targets and deeper savings reports.
- Add adjustable warning thresholds, seven-day overspending trends, depletion forecasts, custom recurrence and reminder schedules, Telegram alerts and a notification center.
- Add annual reports, arbitrary reporting date ranges, advanced charts, a financial calendar, tag analytics and Excel and CSV exports. The Transactions list supports custom dates in the MVP.

## Later releases

Use historical monthly income to suggest a planning amount for variable earnings.

Public registration, email verification and recovery, two-factor and third-party sign-in, credit cards, specialized deposit tracking, spending habits, savings insights and heatmaps follow version 1.0. Telegram entry, family budgets, native mobile access and detailed debt tracking remain future options.
