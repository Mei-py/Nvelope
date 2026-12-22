# Product requirements

## Purpose and audience

Nvelope helps an individual see where money goes, find opportunities to save, estimate today's spending allowance and spot upcoming payment shortfalls. It starts as a personal web application and portfolio project. The longer-term goal is a free public service for individuals. Family budgets and a native mobile app are future options.

## Approved personal MVP

The owner can complete a month and start the next with correct balances using Nvelope alone. The interface is in Russian and uses RUB and calendar months.

| Area | Required behavior |
| --- | --- |
| Access | Django admin creates users. Support username and password sign-in, sign-out, password changes and isolated data. |
| Accounts | Create, edit and archive debit, cash, savings and custom accounts. Require a unique active name and manual icon and color selection with live preview, and validate required fields. Support current or past opening dates, bank-name suggestions and exactly one default among active accounts, automatically assigning the first account and requesting replacements when needed. Default savings accounts to outside the budget, with independent headline inclusion and optional manual budget inclusion. Offer distribution after creating an eligible funded account. Reconcile balances and transfer funds with optional fees. |
| Accounts overview | Show current headline and budget-eligible account totals, shortcuts for creation, transfers and reconciliation, and individual current balances. Default to cards and remember card or table mode. Group active accounts by type with counts and totals, omit empty groups and expand all groups on each new visit. Show the archive link and archived count. Identify default and budget-excluded accounts and support global and per-account visual concealment. Omit favorites and card digits. Keep balance history and trends in details. |
| Account transfer entry | Use a centered dialog with distinct account selectors, available balances, swap action, amount, current or past date, time and optional comment. Support optional fee with category, suggested default envelope and editable funding source, projected balances, required purpose selection when applicable, mixed-purpose transfers in one history entry, and explicit acknowledgement for actual overdrafts. |
| Categories | Support presets, custom categories, subcategories, icons, colors, edits, archiving, default envelopes and creation during expense entry. |
| Envelopes | Create and edit all five types with icons and colors. Allocate, reallocate, retain unallocated money, review movements and configure daily allowance participation. Show funding gaps against the monthly plan. Allow negative balances, warn on overspending and suggest funding required envelopes. |
| Envelope overview | Show allocated and unallocated funds, planned top-ups and a combined savings and reserve total. Show separate group balances in the sidebar. Keep group counts and balances visible when collapsed. Default to cards and remember the chosen view. Support favorites, name search, filtering and sorting in both views. Offer editing, archiving and full movement history in envelope details. |
| Envelope organization | Remember collapsed groups. Support manual ordering of groups and of envelopes within a group in edit mode. Keep zero balances visible. Prompt for a replacement when adding a seventh favorite. |
| Envelope overview | Allow bulk collapse and expansion of five fixed groups. Keep empty groups visible with zero totals and a create action. Use tags for custom grouping. Show balance and monthly spending on spending cards. Include plan and percentage only when planned. |
| Envelope creation | Require a distinct active name, type and manual icon and palette selection. Support live preview, optional categories, tags, description and favorite status. Offer zero-balance creation or a separate allocation step. |
| Envelope appearance | Use a shared searchable icon library and 40 preset colors. Permit repeated combinations. Match preview and saved card. Explain missing selections while both creation actions are disabled. |
| Envelope payment links | Support multiple existing or new scheduled payments for required, everyday and discretionary envelopes. Canceling initial funding retains the empty envelope. |
| Category inheritance | Show existing assignments, select a whole branch with individual exclusions and inherit the default for new children of a fully linked parent. |
| Scheduled payment selection | Show count and monthly total separately from one-time payments. Confirm changes of default envelope and allow splits at posting. Preserve the envelope draft during payment creation and offer to retain the payment on cancellation. |
| Envelope editing | Show the current name in transaction history. Keep balance read-only. Confirm category default replacement. Require deficit coverage and resolve incompatible payments before a prospective type change. Preserve funds and history and refresh the daily allowance. |
| Income allocation | Offer distribution at a user-set income threshold, initially 1,000 RUB. Include earlier unallocated funds. Provide a dedicated grouped table, manual inputs, editable group fills that preserve manual entries, reset controls, projected balances, a pinned summary and allowance comparison. Save and revalidate drafts, block over-allocation and show per-group totals before confirmation. |
| Manual envelope reallocation | Open a centered dialog from Envelopes or envelope details. Select one source and multiple active destinations or unallocated funds using grouped searchable selectors. Enter amounts or use the remaining balance shortcut. Validate available funds and preview balances, allowance, payment gaps and savings progress. Require explicit acknowledgement of a payment gap. Keep totals and confirmation buttons pinned when the form scrolls. Allow an optional comment and confirm all movements together. |
| Envelope lifecycle | Preview today's available amount before and after a type change. Support one confirmation for split reallocation and archiving. Hide ineligible deletion and confirm irreversible deletion otherwise. |
| Envelope archive | Keep the archive visible when empty. Use a searchable table with dates, filtered history and transaction details. Prompt for a new name only on conflict. Follow [archive rules](BUSINESS_LOGIC.md#archiving). |
| Envelope navigation | Keep the sidebar visible while scrolling. Preserve group, query, filters and sorting across view changes. Use uniform card dimensions across groups and comfortable list row spacing. |
| Envelope readability | Show names on up to two lines with access to the full name. Keep amounts unabridged. When the amount and warning cannot fit together, use a colored warning icon with an accessible explanation. |
| Envelope warnings | Rotate warnings every eight seconds in [priority order](UI_UX.md), starting with negative balances. Pause on hover and support manual navigation. Hide controls for a single warning. |
| Envelope status and tips | Flag funding gaps, overspending, deficits and reached goals. Prioritize a deficit over overspending on the card and show both in details. Show optional budget tips when no warning applies. Disabling tips keeps Baksik and important warnings visible. |
| Transactions | Enter income, expenses and transfers manually. Include quick entry, templates, split expenses, comments, backdating, editing, deletion, history and basic filters. |
| Planning | Plan current and future months, selectively copy a prior plan and compare expected and actual income by source, expenses by category and contributions by goal. Show potential savings. |
| Month transition | Start the next month automatically, retain all positive envelope balances, offer a monthly summary and keep overdue payments reserved. Support historical balances and confirmed edits to completed periods. |
| Savings | Set targets and optional deadlines, record contributions and withdrawals, review history, track progress and calculate required monthly contributions. Support a fixed emergency fund target. |
| Daily spending | Recalculate the shared allowance dynamically, deduct today's spending, exclude required commitments, savings and reserved purchases, account for uncovered spending from excluded envelopes without double deduction, show usage and warn on excess. |
| Payments | Schedule monthly commitments and one-time expenses, optionally link envelopes, require confirmation and show upcoming payments and shortfall warnings on the dashboard. Calculate funding per due occurrence in due-date order. Allow direct partial or full funding using editable source proposals, preview allowance impact, and show upcoming income estimates separately. Offer an optional envelope link for unlinked payments. |
| Analytics | Select a month, view a category breakdown and donut chart, income by source, plan versus actual, previous-month comparisons and total savings. |

Users approve a draft and have 48 hours from approval to correct input mistakes. Continue accepting one-time expenses outside the plan. Show the total spent outside the plan.

The MVP offers calendar and payday modes at onboarding. One monthly payday is sufficient. Support optional advances, multiple income sources, selectable payout dates and changes in Settings. Handle early, late, partial and excess receipts per the [financial rules](BUSINESS_LOGIC.md).

Users can skip income setup, plan from existing balances and add daily or irregular earnings manually. Each source supports an optional monthly estimate without payout dates. Daily income entry supports separate receipts or a daily total and backdating without reminders.

## Agreed capabilities across releases

See the [roadmap](ROADMAP.md) for milestone and release assignments.

| Area | User outcome |
| --- | --- |
| Dashboard | See total funds in accounts, period income and spending, available budget, today's allowance, progress on up to three user-selected goals, the five latest transactions (category and amount only) and the next five payments by due date. Open the full lists of goals, transactions and payments from Home. |
| Home customization | Choose three to six favorite envelopes and up to three savings goals. Use an empty slot to search non-favorites or create an envelope. Open favorites in a centered dialog with balance, linked history and actions for funding, redistribution and expenses. Allow reordering only in edit mode. Show only selected goals and offer “Добавить цель” below the three-goal limit. |
| Accounts | Choose a debit, cash, savings, credit card, term deposit, electronic wallet or custom account. Reconcile balances, review trends, archive and restore accounts. |
| Money management | Enter income and expenses manually, manage multiple accounts and wallets, categorize spending with subcategories, transfer funds and review history. |
| Planning | Compare expected and actual income by source and planned and actual spending by category. Find overspending, savings opportunities and potential contributions to goals. |
| Envelopes | Allocate received funds, inspect balances before purchases, handle overspending and choose how balances carry forward. |
| Savings | Set targets, optionally set deadlines, plan different contributions each month and track deposits, withdrawals and progress. |
| Analytics | Inspect spending composition, income trends, savings and habits. Compare periods and review an annual plan. |
| Alerts | Track recurring commitments, customize reminders and receive spending and shortfall warnings in the app and through Telegram. |

## Transaction management

After 30 days of financial inactivity, require reconciliation of accounts and each savings and reserve envelope. Retain confirmed savings and reserves, reset other envelopes and make the remainder available for allocation. Users can plan from today without entering missed transactions. Active users can reconcile individual accounts. See [financial rules](BUSINESS_LOGIC.md) for details.

Commit linked financial changes together, check current balances on the server and protect retries against duplicate posting. Preserve the form when connectivity fails.

Show spending top-ups based on the monthly plans and actual spending of linked categories. Keep unlinked categories in the budget. Show savings contribution gaps against the month's contribution targets. Users choose actual allocations.

Users can correct income amounts and delete erroneous receipts subject to the [income deletion checks](BUSINESS_LOGIC.md).

The MVP supports immediate, partial or deferred coverage from multiple sources through a centered dialog. Show the expense and deficit, source balances and editable contributions, an optional priority-based fill, and the remaining deficit. Group savings, reserve and required envelopes under additional sources with applicable warnings. Use separate sections for each affected envelope in a split expense. Reopen coverage directly from Baksik's warning or envelope details. Preserve expense form data when closing coverage during entry. Outstanding envelope deficits block final review of the affected month while the next month remains usable. Keep the original plan fixed for reporting. Check allocation integrity on every financial operation using the [financial rules](BUSINESS_LOGIC.md). A user-facing reconciliation summary follows in version 1.0.

Support income, expenses, transfers, allocations, reallocations, refunds, balance adjustments and opening balances. Each manually entered purchase appears once in history, with itemized funding and category details. Support reusable tags across expenses and envelopes.

Provide quick entry and templates in the first version. Support comments and defer receipt attachments. Telegram transaction entry is a future option. Scheduled events require manual confirmation on the due date. See [financial rules](BUSINESS_LOGIC.md) and [history controls](UI_UX.md).

## Reporting

- Compare plans and actuals by category. Show budget usage, remaining plan, overspending and unplanned expenses. Allow filters for required, everyday and discretionary spending and exclusions by category.
- Break down expected and actual income by source, share, variance and regularity. Show trends, monthly averages and monthly extremes.
- Show planned contributions, deposits, withdrawals, net savings growth, its share of income, total savings and progress by goal. Include withdrawal history and projected completion dates.
- Review average daily spend, average purchase size, purchase count, zero-spend days, highest-spending date and weekday on average, weekdays versus weekends, repeated purchases, daily limit breaches and their amounts, and unplanned purchases. Omit merchant tracking.
- Let users enable or disable rule-based savings insights in settings. Examples include spending increases, recurring small purchases, annual subscription costs and potential savings under an explicit reduction scenario.
- Support an annual report, a financial calendar and tag reports. See [report controls](UI_UX.md).

## Account reporting

Use total funds in selected accounts as the headline balance throughout the product. Omit net worth everywhere. Show debt and payment obligations in their own context. Users can independently choose whether an account contributes to the displayed total and whether its funds are available for allocation.

Support optional comparison links from multiple savings envelopes to the same savings account. Display the difference between the account's actual balance and the sum of linked envelope balances. The link preserves their independent balances.

Transfers of already allocated savings to budget-excluded savings accounts, and return transfers of these savings, preserve savings envelope balances and savings contributions while changing physical account balances. Offer an explicit choice between transferring existing savings and moving other funds outside the budget. Transfers of other funds outside the budget release the transferred amount from unallocated or assigned funds, with user-selected envelopes if needed. Reverse transfers of other funds increase unallocated funds and offer distribution. Offer optional assignment of opening funds in excluded savings accounts directly to savings envelopes. See [transfer rules](BUSINESS_LOGIC.md#transfers-between-owned-accounts).

Record income and category expenses on outside-budget accounts. Allow spending previously assigned savings and explicitly recording spending from unassigned outside-budget funds. Preserve existing goal assignments and release unassigned funds to ordinary allocation when enabling budget inclusion. Preview and confirm purpose changes when disabling inclusion. Preserve switches on account type edits. Treat pre-existing savings as opening balances rather than monthly contributions.

## Starting conditions

Start with a clean budget and manual entry. Later releases allow choosing one currency per user and configuring the period start day. Initial debt tracking covers the amount, due date and recurrence of payments. Detailed debt schedules are a later extension.

See [user stories](USER_STORIES.md) for acceptance examples across releases.
