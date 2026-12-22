# Roadmap

## Interview checkpoint

**Round 15.** Q344–Q372 income allocation design approved. See the [funding suggestions](UI_UX.md#funding-suggestions).

**Round 16.** Q373–Q388 manual reallocation behavior and modal layout approved. Matching warning previews were created. The MVP includes financial movement history. A later release will add a user-facing settings history including previous names.

**Round 17.** Q389–Q402 deficit coverage behavior and previews approved.

**Round 18.** Q403–Q415 upcoming payment funding behavior and both themes approved.

**Round 19.** Q416–Q420 allowance cases agreed. Envelopes interface review complete, subject to the dedicated palette, icon, illustration and responsive reviews.

**Round 20.** Q421–Q444 Accounts overview behavior and both modes in both themes approved.

**Round 21.** Q445–Q481 account creation, editing, default account, savings comparison, ordinary and already-assigned savings transfers, direct assignment of existing savings funds, operations on excluded accounts and inclusion changes approved.

**Round 22.** Q482–Q498 transfer form behavior, outside-budget expense feedback and all six previews approved. Continue from Q499 with account reconciliation, the account archive, account details and remaining account edge cases.

Round 12 closed with Q285–Q291. See the [Envelopes layout](UI_UX.md) for spending labels, group controls and warning priority. Round 13 starts at Q292 with creating and editing envelopes. The [amber Home warning](design/home-dark-amber.png) remains under review. Verify grid alignment and text contrast during implementation. Provide design examples as images only. Update the English documents after each round.

## Dedicated interview round · Envelope palette

Compare all 40 colors on actual envelope cards in both themes. Review gradients, white pictogram contrast and how easily adjacent colors can be distinguished. The count is approved. Individual shades remain open.

## Dedicated interview round · Shared icon library

Review the icon set, grouping, search terms and selection experience for accounts, categories and envelopes. Use the [picker draft](design/picker-icons.png) as a starting point.

## Dedicated interview round · Baksik illustrations

Review the illustration, placement and purpose of Baksik in each section. Keep approved scenes as references and present the remaining proposals as images.

- [x] Home — [Baksik with the coin and envelope](design/home-five-favorites.png).
- [ ] Accounts
- [x] Envelopes — [Baksik with the calculator](design/envelopes-compact-v2.png).
- [ ] Empty envelope archive — draw Baksik with a box during this illustration round.
- [ ] Income prompt and distribution page — replace or confirm the temporary calculator illustration.
- [ ] Transactions
- [ ] Planning
- [ ] Savings
- [ ] Analytics
- [ ] Settings

## Dedicated interview round · Responsive design

Schedule this round after reviewing all page designs and completing the Baksik illustration round. Review laptop and mobile browser layouts together across the web app.

## Current phase · Product discovery

- [x] Define the audience, budgeting method and initial platform.
- [x] Agree on planning, envelope funding, savings, daily allowance and reminder principles.
- [x] Establish the English documentation set and update process.
- [x] Define account types, opening balances, reconciliation, archiving, transfers and fees.
- [x] Define transaction entry, categories, splits, refunds, scheduled confirmations, shared tags and history controls.
- [ ] Resolve account inclusion edge cases, credit card flows, partial refunds by line and closed-period corrections.
- [x] Define analytics areas, calendar, comparisons and optional savings insights.
- [x] Confirm the expense report layout, comparison defaults, split tags and analytics export formats.
- [x] Agree on MVP scope, navigation, locale, rollout and milestones.
- [ ] Resolve financial edge cases and detailed screen behavior.
- [ ] Agree on technical architecture, security, testing and deployment.

## Agreed release stages

| Stage | Goal |
| --- | --- |
| Personal MVP | Run a complete monthly budget for the owner. |
| Version 1.0 | Improve daily workflows and deepen reporting. |
| Version 2.0 | Open the free service to individual users. |
| Further development | Explore mobile access, family budgets and advanced integrations. |

## Approved personal MVP

Validate one complete personal budget period. The owner should be able to plan income and expenses, record receipts, fund envelopes, enter purchases, protect upcoming bills, see today's allowance and review actual spending and savings at month end.

The [MVP scope](PRD.md) defines included features. Start locally and move to a server after stabilization. Write tests alongside each feature. All milestones below are planned.

| Milestone | Working result to verify |
| --- | --- |
| 0.1.0 | Sign in, manage accounts and categories, and verify isolation between users. |
| 0.2.0 | Record income from multiple sources, including daily totals or irregular receipts, expenses and transfers. Check balances against history. |
| 0.3.0 | Allocate and reallocate funds, split purchases across envelopes and review movements. |
| 0.4.0 | Plan a calendar month, compare actuals and copy the plan forward. |
| 0.5.0 | Fund and withdraw from goals and check progress against the monthly plan. |
| 0.6.0 | Choose calendar or payday mode, check the allowance across month boundaries and confirm upcoming payments. |
| 0.7.0 | Use dashboard actions and compare category totals with the previous month. |
| 0.8.0 | Run the complete monthly workflow through rollover, fix defects and verify MVP readiness. |

## Version 1.0

- Add weekly, fortnightly, working-day and custom schedules and a user-selected allowance end date for irregular income.

- Show the allocation integrity check in Settings. The MVP runs the underlying check on every financial operation.

- Group accounts by bank, reorder accounts and categories, chart balances, merge categories and move transactions in bulk.
- Add savings protection levels, savings account links, tags, full and partial refunds, duplication, 30-day trash, bulk edits and history export.
- Add custom period starts, budget templates, annual planning, goal completion forecasts, expense-based emergency fund targets and deeper savings reports.
- Add adjustable warning thresholds, seven-day overspending trends, depletion forecasts, custom recurrence and reminder schedules, Telegram alerts and a notification center.
- Add annual reports, arbitrary date ranges, advanced charts, a financial calendar, tag analytics and Excel and CSV exports.

## Later releases

Use historical monthly income to suggest a planning amount for variable earnings.

Public registration, email verification and recovery, two-factor and third-party sign-in, credit cards, specialized deposit tracking, spending habits, savings insights and heatmaps follow version 1.0. Telegram entry, family budgets, native mobile access and detailed debt tracking remain future options.
