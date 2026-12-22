# Roadmap

## Current status

The MVP interview is complete. Work has started on the 0.1.0 skeleton. No milestone has been verified yet. Use the [development plan](DEVELOPMENT_PLAN.md) for tasks, [requirements](PRD.md#approved-personal-mvp) for scope and [business rules](BUSINESS_LOGIC.md) for calculations.

## Interview history

See the [decision log](DECISIONS.md) for individual approvals. The following ranges identify related requirements and mockups.

| Questions | Approved scope |
| --- | --- |
| Q344–Q420 | [Funding](UI_UX.md#funding-suggestions), manual reallocation, deficit coverage, upcoming payments and allowance cases. Include financial movement history in the MVP. Defer user-facing settings history, including previous names. |
| Q421–Q530, Q687–Q702 | [Accounts](UI_UX.md#accounts-overview), transfers, reconciliation, archive and details. Defer chart tooltips and archive search beyond the MVP. |
| Q531–Q616, Q703–Q739 | [Transactions](UI_UX.md#history), direct editing, confirmed deletion, split expenses, income matching and corrections across reviewed months. |
| Q617–Q666, Q740–Q787 | [Planning](UI_UX.md#monthly-planning), [Savings](UI_UX.md#savings-overview) and [monthly analytics](UI_UX.md#monthly-analytics). |
| Q667–Q686, Q788–Q797 | [Settings](UI_UX.md#settings), access, funding limits, empty envelopes, zero allowance and archiving the last account. |
| Q798–Q997 | Shared palette, icons, character references and page artwork below. Q916 resolved the picker shortcut question (Q818). |
| Q998–Q1020 | [First use](UI_UX.md#sign-in-and-first-use), [welcome step](design/setup-welcome-v1.png), empty Home, [shared dialogs](UI_UX.md#modal-dialogs) and [dark Home warning](design/home-dark-amber.png). The abbreviated Q100 answer refers to Q1001. |
| Q1021–Q1035 | [April walkthrough through May rollover](TESTING.md#april-budget-walkthrough). Expected results agreed, execution pending. |
| Q1036–Q1062 | [Architecture](ARCHITECTURE.md), [security](SECURITY.md), [testing](TESTING.md), [deployment](DEPLOYMENT.md) and owner review after each feature block. |

## Dedicated interview round · Envelope palette

Approved through Q813. See the [shared palette and desktop previews](design/envelope-palette.md).

## Dedicated interview round · Shared icon library

Approved through Q917. See the [482 icons and desktop picker](UI_UX.md#create-and-edit-envelopes). Icon search remains deferred beyond the MVP.

## Dedicated interview round · Baksik illustrations

Use the [approved turnaround](design/baksik-turnaround-v10.png) as the master reference for proportions, colors and markings. The smaller forehead spot appears on the viewer's right in the front view. Use the [approved expressions](design/baksik-expressions-v1.png) for facial cues. Use the [four paw gestures](design/baksik-paws-v1.png) and [six tail poses](design/baksik-tail-v1.png) for body language. Keep pink paw pads and an unclothed base character with scene-specific accessories.

### MVP illustration inventory (Q972)

Keep the Q972 identifiers for the eight MVP page placements.

- 01 Sign-in — [waving Baksik](design/sign-in-baksik-v1.png), provisional
- 02 Home — [coin and envelope](design/home-baksik-v2.png), approved preview
- 03 Accounts — [bank card](design/accounts-baksik-v1.png), provisional
- 04 Envelopes — [calculator](design/envelopes-baksik-v1.png), approved concept, artwork reference only. Use the combined total and sidebar in the [layout rules](UI_UX.md#envelopes)
- 05 Income distribution — [three envelopes](design/allocation-baksik-v1.png), approved preview
- 07 Planning — [calendar and pencil](design/planning-baksik-v1.png), approved preview
- 08 Savings — [piggy bank](design/savings-baksik-v1.png), approved preview
- 09 Analytics — [paper chart](design/analytics-baksik-v1.png), approved preview

Item 12 ([empty budget](design/home-empty-v1.png)) was approved during first use. Item 28 is the [approved app icon](design/baksik-app-icon-v1.png) with a [48 px preview](design/baksik-app-icon-v1-48.png). Reuse transparent artwork across both themes.

**19–27 — one shared neutral placeholder.** Use the same [neutral Baksik](design/baksik-neutral.png) wherever an illustration accompanies income receipt, goal completion, either monthly outcome, a deficit, a payment shortfall, overspending, unallocated money or an application error. Keep contextual messages, amounts, priorities and actions. Defer dedicated reactions. Routine dialogs stay free of illustrations.

**After MVP.** Defer artwork for 06 Transactions, 10 Settings/Profile, 11 initial setup, 13–16 first actions for accounts, envelopes, income and planning, and 17–18 empty archives. Share one box scene across both archives later. These decisions affect artwork only.

## Dedicated interview round · Responsive design

Q995 moves laptop and mobile browser reviews into development. Check layouts as each page is implemented.

## Product discovery checklist

- [x] Define the audience, budgeting method and initial platform.
- [x] Agree on planning, envelope funding, savings, daily allowance and reminder principles.
- [x] Establish the English documentation set and update process.
- [x] Define account types, opening balances, reconciliation, archiving, transfers and fees.
- [x] Define transaction entry, categories, splits, refunds, scheduled confirmations, shared tags and history controls.
- [x] Define correction rules for reviewed months and archived references.
- [x] Define MVP account inclusion and ordinary overdrafts. Review partial refunds in 1.0 and credit cards later.
- [x] Define analytics areas, calendar, comparisons and optional savings insights.
- [x] Confirm the expense report layout, comparison defaults, split tags and analytics export formats.
- [x] Agree on MVP scope, navigation, locale, rollout and milestones.
- [x] Agree on the monthly walkthrough and shared screen behavior. Verify edge cases during development.
- [x] Agree on technical architecture, security, testing and deployment.

## Agreed release stages

| Stage | Goal |
| --- | --- |
| Personal MVP | Run a complete monthly budget for the owner. |
| Version 1.0 | Improve daily workflows and deepen reporting. |
| Version 2.0 | Complete [pre-launch load testing](TESTING.md#pre-launch-load-testing) before opening the free service to individual users. |
| Further development | Explore mobile access, family budgets and advanced integrations. |

## Approved personal MVP

Validate one complete personal budget period. The owner should be able to plan income and expenses, record receipts, fund envelopes, enter purchases, protect upcoming bills, see today's allowance and review actual spending and savings at month end.

The [MVP scope](PRD.md) defines included features. Start locally and move to a server after stabilization. Write tests alongside each feature. All milestones below are planned.

| Milestone | Working result to verify |
| --- | --- |
| 0.1.0 | Sign in, manage accounts and categories, and verify isolation between users. |
| 0.2.0 | Record income from multiple sources, including daily totals or irregular receipts, expenses and transfers. Check balances against history, reconcile accounts and verify the account balance chart. |
| 0.3.0 | Allocate and reallocate funds, split purchases across envelopes and review movements. |
| 0.4.0 | Plan a calendar month, compare actuals and copy the plan forward. |
| 0.5.0 | Fund and withdraw from goals and check progress against the monthly plan. |
| 0.6.0 | Choose calendar or payday mode, check the allowance across month boundaries and confirm upcoming payments. |
| 0.7.0 | Use dashboard actions and verify monthly category totals, income, savings and plan versus actual. |
| 0.8.0 | Run the complete monthly workflow through rollover, fix defects and verify MVP readiness. |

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

The account details chart remains in the MVP per Q516. The guided return in Q527 is separate from ordinary month rollover.

## Version 1.0

- Add a user-facing option to clear the budget and start over.

- Open the entire split purchase for editing from any line, highlight the selected line and allow adding a missing line.

- Support arithmetic expressions in the expense amount field.
- Add individual expense line comments and payment from multiple accounts for one purchase.

- Add a dedicated transaction details dialog and user-visible transaction change history.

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
