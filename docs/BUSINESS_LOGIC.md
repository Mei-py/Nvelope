# Financial rules

## Plans, funding and spending

The plan describes intentions. An envelope records money assigned to a purpose. Analytics compares recorded activity with the plan. An expected paycheck supports planning. Only received funds can be allocated.

| Grocery example | RUB |
| --- | ---: |
| Planned spending | 20,000 |
| Allocated from received funds | 15,000 |
| Actual purchase | 12,000 |
| Envelope balance available for purchases | 3,000 |
| Spending variance in the monthly report | 8,000 |

An envelope can fund purchases from several accounts. Moving funds between owned accounts preserves total cash. Assigning money to an envelope preserves total cash and creates no expense.

## Envelope creation and editing

Require distinct active envelope names within a user's budget. Creation starts at zero and leaves the plan and all account balances unchanged. “Создать и пополнить” opens a separate allocation with the new envelope selected. Only confirmed allocation moves available funds.

Canceling the allocation step leaves the newly created envelope at zero. Required, everyday and discretionary envelopes can each link to multiple existing or newly scheduled payments. Linking a payment does not post it or fund the envelope.

Multiple categories may suggest the same envelope. Each category has at most one default. Ask before replacing an existing default. Expense lines can override it.

Selecting a whole parent category includes its existing subcategories and makes new subcategories inherit the default. Allow individual exclusions and confirm conflicting assignments. Each scheduled payment can have one default envelope. Confirm reassignment. At posting, the user may split the actual expense across envelopes.

Show the current name throughout transaction history and retain the rename record. Editing settings cannot directly change the balance.

Explain the effects before confirming a type change. Require deficit coverage first. For incompatible scheduled payments, offer reassignment to an eligible envelope, unlinking or cancellation of the type change. Never delete payments as a side effect.

Keep the balance without recording a receipt, expense or transfer. Apply the new rules prospectively and recalculate the [daily allowance](#daily-allowance). Count existing funds toward a new savings target. When switching from savings to everyday spending, retire the goal, retain its history and explain potential allowance eligibility. Preserve historical classifications, movements and reports.

## Expense details and tags

Record one manually entered expense with one paying account and one or more lines. No bank transaction is required. Line amounts must add up to the expense total. Debit the account once for the total. Require a category for each line. For each line, record its amount under the selected category and deduct it from the selected envelope or unallocated funds, or from the paying account's unassigned outside-budget funds when that source is explicitly chosen. Count only the lines when aggregating category totals.

An expense paid directly with pre-assigned savings held in a budget-excluded account reduces the actual account balance, the selected savings envelope balance and the recorded savings portion outside the budget by the same amount. It appears in category analytics once and leaves the daily allowance unchanged when fully covered by these savings. An expense from unassigned out-of-budget funds debits that account and records the actual category expense without reducing any envelope or ordinary unallocated funds. Show category validation before saving if a required category is missing.

A category can suggest a default envelope. The user can override it per line. Use the category's spending type for reporting even when another envelope funds the purchase.

Suggest the funding envelope's tags when recording an expense. Allow removal before saving. Later changes to envelope tags leave saved expenses intact. Reallocations never count as tagged spending. Users may tag individual lines. A tag applied only to one line contributes only that line's amount to the tag report.

## Analytics

- When filtering by category, sum matching lines per expense. Display only that sum in the filtered row and include it once in the total.
- Report a positive spending variance as remaining plan during the period and savings at period end. Label spending against a zero plan as unplanned.
- Net savings growth = contributions − withdrawals. For positive income, divide net growth by income to obtain the savings rate.
- Compare month-to-date spending with the full previous month by default. Allow switching to the same elapsed dates in the previous month. Label both ranges.
- Category share equals category spending divided by total spending in the selected period. Percentage change equals the difference from the comparison amount divided by that comparison amount when positive.
- For example, 60,000 RUB spent April 1–10 equals 66.7% of 90,000 RUB spent March 1–31. The change over that baseline is −30,000 RUB (−33.3%).

## Refunds and income

Link full and partial refunds to the original purchase. Restore the refunded amount to the account and corresponding funding source. Keep both events in history. Report purchases and refunds separately in their respective periods. Net spending equals gross spending less refunds received during the selected period. A later refund leaves the original period's report intact. How to select refunded lines in a split purchase remains open.

Record monetary cashback and bank interest as actual income. Funds received in eligible accounts become available for allocation. Interest received in excluded savings accounts remains outside the ordinary budget until the user chooses to assign it to savings or change its eligibility through the applicable financial flow. Exclude loyalty points.

## Scheduling and confirmation

Support one-time plans and recurring income or expenses. Allow daily, weekly, fortnightly, monthly, quarterly, yearly and custom intervals with a start date and optional end date. A planned expense can reference an envelope. Include upcoming events in the calendar and forecast.

On the due date, notify the user and await explicit confirmation for every occurrence. Allow changes to the amount and account before confirmation. Only confirmation posts the event to actuals and balances. Repeated confirmation of the same occurrence must have a single financial effect.

## Daily and irregular income

Users may skip income setup and budget from existing funds with zero expected income. Each source can have an optional monthly estimate independent of payout dates. A monthly estimate alone creates no scheduled receipts.

Record each receipt separately or enter a daily total for a source. Aggregate actual income by source and receipt date. A day without entries contributes zero recorded income and triggers no income-entry reminder or missed-payment alert for daily or irregular earnings. Allow later entry using the actual receipt date. Only explicitly scheduled payouts use the missed-date flow below.

Later income forecasts may suggest a monthly plan based on historical receipts. Forecasts never increase available funds.

## Pay schedules and receipts

One salary date is sufficient. An advance is optional. By default, group salary and advance installments under one source. Users may separate them and choose which recurring receipts determine the next payday.

- If a monthly income or expense date is missing, use the month's last day and retain the configured day for subsequent months. Keep calendar dates on weekends and holidays in the MVP.
- Schedule changes apply today, next month or on a selected date. Update future expectations and recalculate the allowance when the change takes effect. Preserve confirmed transactions, historical dates and approved plan amounts.
- Offer to match an early receipt to its scheduled occurrence. Keep both dates, count the receipt once and advance to the next eligible payout without shifting the recurring schedule.
- For a partial receipt, record only the money received. Ask whether to expect the remainder on a specified date or close the occurrence. For an excess receipt, close the occurrence and report the full actual amount and positive variance.
- After a missed date, prompt the user to confirm, reschedule or skip the occurrence. Until resolved, use the next known eligible payout as a temporary horizon, falling back to month end if none exists. Expected funds never increase available money.

## History and corrections

Allow edits to past and current transactions. Before changing a completed period, warn about effects on reports and current balances and require confirmation. Recalculate affected balances, subsequent opening balances, daily allowances, savings and reports while preserving manual reallocations. Support account and envelope balances as of any date. Moving an expense between months preserves combined spending.

- Apply amount differences and offer coverage for new deficits. A category change updates reporting and offers the new default envelope as a separate choice.
- Switching envelopes reverses and reapplies funding while preserving category and account. Switching between eligible accounts moves only the account debit.
- Confirm expense deletion. Reverse the account debit, expense lines and coverage movements linked specifically to the purchase. Preserve independent reallocations.
- Reduce income against unallocated funds first and ask which envelopes should supply any remainder. Add increases to unallocated funds and offer to replenish required reserves.
- Allow income deletion only when both the receiving account balance and unallocated funds individually cover the full entry amount. On success, reduce both by that amount and remove the receipt from actual income. If either check fails, block deletion and keep amount correction available. Preserve existing purchases and envelope allocations.

Deleted entries leave calculations immediately. Version 1.0 adds duplication and recovery for 30 days. Deletion of purchases with linked refunds remains open.

## Month transition

Start the next month automatically. Users can enter transactions while deferring the previous month's review and confirmation of remaining allocations. Preserve any plan already prepared. Otherwise offer an empty plan or a copy of the previous or another month. Templates follow in version 1.0.

Copy selected planned income, expenses, commitments and savings contributions by default. One-time expenses are opt-in. Exclude actuals and avoid duplicating scheduled occurrences.

In the MVP, retain every positive balance in its envelope across months, including surplus after a bill is paid. Keep outstanding commitments reserved. Only a manual reallocation moves the remaining money. Month boundaries create no cash or allocation event.

## Suggested envelope funding

Combine the newly received eligible amount with previously unallocated funds. The receipt threshold controls only the prompt. Deferred allocation never reverses the receipt. Filling a group prepares an editable draft. Prioritize required payments by earliest due date when funds are limited. Keep any uncovered amount visible. Allow funding above a suggestion within available funds without changing the approved plan. Apply allocations only on confirmation.

Persist draft amounts separately from financial events. Preserve manually set amounts, including explicit zeros, during group fills unless the user explicitly chooses to overwrite them. Clearing a field makes it eligible for the next group fill. Compute draft remainder as current unallocated funds minus the sum of draft amounts. A negative draft remainder prevents review and confirmation until corrected. Recheck available funds and current envelope balances when resuming a saved draft and before confirmation. Offer to resume with refreshed projections or start over. Draft changes and resets leave actual balances intact.

For each spending envelope, sum the monthly plan for its linked categories. Count each matching expense line once by category, even if another envelope paid for it. Only the actual funding source is debited. The user chooses the amount to allocate.

Suggested spending top-up = max(0, combined plan − spending in those categories this month − current envelope balance). Subtract the balance once, including any funds carried forward.

Example: groceries, cafés and delivery have plans of 20,000, 5,000 and 3,000 RUB. A 2,000 RUB café visit paid from Travel reduces the remaining Food plan to 26,000 RUB. With 5,000 RUB in Food, suggest 21,000 RUB.

Keep unlinked categories in the monthly plan. For an envelope with no planned spending, retain its balance and allow manual funding without a suggested amount.

Suggested savings contribution = max(0, planned monthly contribution − actual contributions this month). Previous savings and withdrawals do not change the remaining contribution. Report net savings growth separately.

With a 20,000 RUB grocery plan and 5,000 RUB in the envelope, suggest 15,000 RUB at the start of May. With 3,000 RUB already spent in May and 5,000 RUB still available, suggest 12,000 RUB.

Keep overdue occurrences distinct from the next scheduled payment. Warn the user, exclude reserved money from the daily allowance and allow confirmation or rescheduling. A payment due in April and paid in May counts once in May spending. Mark the April commitment as paid late.

## Accounts and reconciliation

- Sum funds in accounts selected for the displayed total. Exclude unused credit limits and keep mortgage and loan principal out of this calculation. Track credit card debt separately. Treatment of ordinary overdrafts in this total remains open.
- Record an opening balance as a distinct event outside period income. Opening funds in eligible accounts are immediately available for allocation. Borrowed funds are ineligible.
- Require a unique name among active accounts. Record the observed opening amount at the user-selected current or past date. Reject future opening dates. For a newly created savings account, exclude its funds from the budget by default and include them in the headline total. The user may explicitly enable budget inclusion. For ordinary accounts, default both independent inclusion switches to enabled. Keep borrowed funds excluded.
- Require exactly one default account whenever active accounts exist. Automatically designate the first account. Selecting a different default replaces the previous selection. When the current default is deselected or archived, require selection of another active account if one exists. With no active accounts, leave the default unset until the next account is created. After creation with a positive eligible opening balance, offer allocation; deferral leaves the opening balance recorded.
- If an ordinary account would go negative, offer to change the account, record a missing transfer or income, reconcile the balance or explicitly confirm the overdraft. Envelope coverage cannot correct a cash account balance.
- Verify after every financial operation that total funds in allocation-eligible accounts plus the recorded portion of savings already allocated to savings envelopes and held in budget-excluded accounts equals the sum of all signed envelope balances plus unallocated funds. The recorded outside-budget portion represents actual money already assigned to savings, never additional cash or ordinary unallocated funds. Include temporary deficits exactly once. Use allocation eligibility independently of dashboard visibility. For each excluded account, the recorded portion must be supported by its actual funds. A user explicitly chooses the purpose of a transfer that changes this portion.
- During reconciliation, show the recorded balance, observed balance and difference. Let the user find a missing transaction or record the difference as a separate adjustment visible in history and reported separately in analytics.
- Correcting an opening balance recalculates subsequent history and allocatable funds for eligible accounts. A current adjustment takes effect today and preserves earlier balances. Explain both choices before confirmation.
- Several savings envelopes may optionally reference the same savings account for comparison. Calculate the difference as the actual account balance minus the sum of the linked envelope balances. Display a discrepancy for review. Linking itself does not post movements or automatically set either balance, and envelope funds are not counted as additional cash. Q467.1 confirms this comparison-only relationship. Account inclusion in the budget remains independently configurable. A transfer of already assigned savings into a budget-excluded account preserves savings envelope balances (Q470).

### Changing account inclusion and type

When enabling budget inclusion for an existing excluded account, preserve assigned savings envelope balances and remove the corresponding portion from savings held outside the budget. The remaining, unassigned actual funds become ordinary unallocated funds. When disabling budget inclusion, preview the effects, and let the user identify already assigned savings to retain outside the budget and other funds to release from the budget. Apply the same purpose and coverage validation as a transfer across the budget boundary. Inclusion changes do not move actual money between accounts or create income or spending. On type change, preserve the user's chosen inclusion switches. Apply type-based defaults only during account creation.

## Returning after inactivity

After 30 days without financial activity, show the duration and require account reconciliation. Recording or confirming a transaction, allocating funds or reconciling balances restarts the timer. Opening the app alone leaves it unchanged.

Confirm each current account balance. Use the existing Balance adjustment entry for differences, with no special return label. Exclude adjustments from income and spending. Preserve opening balances and prior history.

Show the previous balance of every active savings and reserve envelope, including the emergency fund. Require the user to confirm or correct each amount, including zero. Keep confirmed balances. Reset required, everyday and discretionary envelopes to zero. Preserve envelope definitions, goals and earlier movements.

Unallocated funds = reconciled allocation-eligible account total + confirmed portion of previously allocated savings held outside the budget − sum of confirmed savings and reserve envelope balances. Compare the confirmed savings and reserve balances with the actual funds represented in this calculation. If their combined balance exceeds those funds, show the discrepancy and require correction before committing. Apply the reconciliation together and exclude the reset from income and spending.

Ordinary month transitions and voluntary single-account checks do not trigger this reset. Active users can reconcile an individual account at any time. The MVP has no separate voluntary full reset.

Allow bulk marking of missed occurrences as skipped during reconciliation, with no balance effect. Keep actual unpaid commitments outstanding and future recurrence intact.

Mark missing periods as No data and exclude them from averages, forecasts and habit analysis. Label partial periods as Incomplete data. Resume from today without requiring missing entries. Calculate the allowance from current funds and remaining days. Offer a plan for the rest of the month, including an editable copy of a previous plan if the current plan is still unapproved.

## Archiving

Allow the user to distribute a positive envelope balance across multiple active envelopes or move it to unallocated funds. Require the destinations to account for the full remaining balance before confirming reallocation and archiving together. Canceling leaves all balances and links unchanged. Reallocation is neither income nor spending.

Archiving an envelope clears favorites and category defaults and excludes it from new transactions. Preserve the name, style, tags, movements and previous analytics. Restore at zero with the saved appearance and tags. Require a new name if the original is in use. Leave favorites, category defaults and payment links unset.

Delete only unused accounts, envelopes and categories. Archive items with history or approved plan references. Resolve active scheduled references by changing or canceling them first. Accounts and envelopes must have zero balance before archiving. Transfer remaining account funds, reallocate positive envelope balances to another envelope or unallocated funds, and cover deficits first. Allow cancellation and later restoration of archived items.

Exclude archived categories from new entry and by default from copied plans. Preserve historical reports and all approved plans, including the current one.

## Manual envelope reallocation

Allow a positive-balance active envelope to fund one or more distinct active destination envelopes or return money to unallocated funds. The user chooses each positive amount, and the sum may equal or be less than the source balance. Reject any total exceeding the current source balance. Preview source balance minus the total and each destination balance plus its assigned amount. Revalidate at confirmation and apply all movements together. Allow an optional comment for the combined movement.

Reallocation preserves actual account balances, income, expenses and approved plans. Recalculate funding gaps, goal progress and the [daily allowance](#daily-allowance) from the projected balances before confirmation, and actual balances afterward. Where required payments become underfunded, show their missing amounts and due dates and require explicit confirmation. When withdrawing from a savings goal, show its projected progress. Apply the existing protection and deficit-coverage rules.

## Transfers between owned accounts

Treat the principal as a single transfer with two linked movements. Debit the source and credit the destination by the same amount. Exclude both movements from income and expenses. A transfer between two budget-eligible accounts leaves envelope balances unchanged. The source and destination must be distinct active accounts and the recorded date must be today or earlier. Store the actual time and optional comment. If the confirmed transfer would overdraw an ordinary account, warn the user and require explicit confirmation that it already occurred, following the account balance rules.

For a transfer from an eligible account into a budget-excluded savings account, offer the choice to move already allocated savings or to withdraw other funds from the budget. Availability of the savings option is independent of comparison links. For a transfer of previously allocated savings, preserve the savings envelope balances and record that the transferred amount is held outside the budget. Limit this option to savings already allocated and still held within the budget. The transfer changes the account balances and budget-eligible account total without changing the saved amount or reporting an additional savings contribution. Example: the 100,000 RUB in one eligible account includes 20,000 RUB in Vacation and 10,000 RUB in Laptop. Transfer these 30,000 RUB to a savings account excluded from the budget. The headline total stays 100,000 RUB, eligible account funds become 70,000 RUB and the two savings envelope balances stay 20,000 RUB and 10,000 RUB. The amount held outside the budget continues to represent the already allocated savings.

A return transfer of previously allocated savings to an eligible account preserves the savings envelope balances and reduces the recorded portion held outside the budget by the returned amount. Such funds remain allocated to savings until the user reallocates them or records an expense. It does not create unallocated funds or an additional contribution.

For a transfer from an eligible account to an excluded savings account without existing savings attribution, reduce unallocated funds by the principal up to the amount available. If this is insufficient, require the user to select the envelopes from which to release the remaining funds. A reverse transfer of other excluded savings into an eligible account increases unallocated funds by the principal and offers distribution. Apply the account and purpose movements together after confirmation.

Require an explicit purpose choice for transfers where savings and other funds receive different treatment. A mixed transfer can contain amounts for both purposes, which must sum to the principal. Validate each portion against the applicable savings or budget rules and commit the linked account and budget movements together in one transfer event.

On creating a budget-excluded savings account with an actual positive opening balance, offer optional allocation of its existing money directly to savings envelopes. The user chooses each savings envelope and amount within the account's unassigned actual funds. Confirmed assignment increases the savings envelope balances and recorded savings held outside the budget by the same amount, with no change to physical account balances, period income or ordinary unallocated funds. Treat previously accumulated money that predates budget tracking as an opening savings balance, outside current-month contribution actuals. Money not assigned remains outside the budget.

For transfers between two excluded savings accounts, keep savings envelope balances and ordinary unallocated funds unchanged. Move the relevant recorded savings portion between the actual accounts if the transfer includes previously allocated savings. Any unassigned portion remains outside the budget.

If a fee applies, record it as an expense with the selected category and applicable funding source. Suggest the category's default envelope if configured and allow an override. Debit the fee from the source account in addition to the principal. Count only the fee as spending. Preview both account balances including the fee, and save, edit or reverse the linked movements and fee together. A transfer across accounts with different headline-inclusion settings can change the displayed total.

## Planning and savings

Plans start as editable drafts. The user explicitly approves a plan, including after the month starts. Warn before approval. Corrections are allowed until 48 hours after original approval. Editing never extends that deadline.

Users can still schedule or record unexpected one-time expenses, such as a doctor visit. Track them outside the approved plan. Show confirmed amounts in the appropriate category and in the unplanned total, counting each expense once. A scheduled visit affects actuals only after confirmation. Reallocation, deficit coverage and corrections to actual transactions preserve planned amounts. Planning 20,000 RUB and spending 25,000 RUB produces a −5,000 RUB variance even after full funding.

- Income variance = received income − expected income.
- Spending variance = planned expenses − actual expenses.
- Planned savings capacity = expected income − all planned expenses.
- Savings capacity based on receipts = received income − all planned expenses.

Include required, everyday and discretionary expenses in the expense plan. Track intended savings contributions separately to avoid deducting them twice. For example, 143,000 RUB received against 85,000 RUB of planned expenses gives 58,000 RUB of capacity before contributions and overruns. The amount still available to allocate also depends on existing allocations, contributions and overspending. Its exact calculation is open.

Each savings goal requires a target amount. A deadline is optional. The user chooses each month's intended contribution and manually selects the destination and amount for actual contributions. Show opening balance, planned and actual contributions, withdrawals, closing balance, progress, required monthly contribution and estimated completion when sufficient data exists.

The emergency fund target may be a fixed sum or a number of months of total expenses. The reference period for computing those expenses remains open. A purchase can draw directly from savings or follow a reallocation to a spending envelope. Count the purchase once. Offer to reassign any remainder.

## Savings goal lifecycle

At or above the target, mark the goal as reached and leave its funds available. Show progress above 100% and the surplus. Let the user continue saving, change the target or use the money. When funds leave a reached goal, ask whether the purpose was fulfilled or saving should continue. On completion, offer to reassign the remainder and archive the empty goal.

If the deadline arrives with a shortfall, notify the user. Offer to extend or remove the deadline, change the target, continue overdue or finish with the amount saved. Allow changes to name, description, amount, deadline, color and icon. Recalculate progress and any required monthly contribution while preserving the approved monthly contribution plan.

## Envelopes and commitments

- Support required, everyday, discretionary, savings and reserve envelopes. Support subcategories and optional subcategory limits.
- Upon receipt, suggest funding required envelopes only. The user confirms amounts and distributes the rest manually. Funds may remain unallocated.
- Prompt for coverage when saving a purchase that exceeds its envelope. Allow the user to split coverage across sources. Commit confirmed funding movements and the purchase atomically. Only the purchase debits the paying account and counts as spending.
- Allow partial coverage on confirmation. The remaining deficit equals the original uncovered amount minus the confirmed coverage. A coverage action may reduce the deficit to zero, and further discretionary funding uses the ordinary allocation or reallocation flow. A user-triggered proposal follows the established source priority, is editable and creates no movements until confirmation. For an expense affecting several negative envelopes, calculate coverage for each separately. Validate aggregate usage of every source across all blocks and save all selected coverage movements and the expense together.
- Allow deferral and record the actual purchase immediately. Keep the signed deficit visible until covered. Require coverage before finalizing the affected month's review. The next month starts automatically and accepts transactions while review is pending.
- Suggest sources in this order: unallocated funds, discretionary, everyday, savings, reserve and required envelopes. Reveal reserves and required envelopes under additional options with warnings. Respect savings protection settings when available.
- Before drawing on a required envelope, show the resulting shortfall and due date and require explicit confirmation. Maintain the warning until coverage is restored. On each income receipt, propose replenishing underfunded commitments in earliest-due order before other allocations. The user can defer.
- For a payment shortfall, show the amount and due date. Offer a user-confirmed reallocation from eligible savings. If total funds are insufficient, show the remaining shortfall.
- Ordinary savings can be suggested for deficits. Protected savings can be suggested only for required payments. Exclude locked savings from suggestions. The owner can still move funds manually.

### Funding upcoming payments

For several unpaid occurrences linked to the same envelope, attribute its positive balance to their outstanding amounts in ascending due-date order, including overdue occurrences first. Each occurrence receives at most its outstanding amount or the positive balance still unassigned to earlier occurrences, whichever is smaller. Its funding shortfall is the outstanding amount minus the attributed funds. This attribution is a calculation of coverage and does not create financial events or duplicate reservations. An unlinked occurrence has no linked envelope reservation. Show the amount to reserve and offer an optional link to an existing envelope.

Allow the user to prepare and confirm funding from multiple sources with the same priority, protection and validation rules as deficit coverage. Allow partial contributions and retain the warning for the remaining shortfall. Funding a commitment moves assigned purposes or unallocated funds and does not record payment or income. It updates the shortfall and allowance immediately after confirmation. A transfer from the eligible allowance pool to cover an already deducted commitment reduces the eligible pool and the unfunded commitment amount equally, so it leaves the allowance unchanged.

Show all dated expected income occurrences before the payment date as optional context, in ascending expected-date order. Calculate current funding shortfalls and the daily allowance from actual funds, independent of income estimates.

## Daily allowance

Use one allowance across everyday, discretionary and unallocated funds by default. Keep required payments, savings and reserves outside the default pool. A user can spend reserved money with a warning.

Choose the calculation horizon at first use and allow changes to the mode and payment dates at any time. Calendar mode counts today through the last day of the month, including leap days. Payday mode counts today through the next selected payout date inclusive, even across months. Recalculate on confirmation using the next eligible date. On a scheduled payout date that has not been confirmed, calculate the allowance through the end of that day using actual funds. From the following day use the next known eligible payout, or month end if none is known, until the missed occurrence is resolved. Both modes use only received funds. Monthly reporting follows the calendar in either mode.

Exclude entire envelopes or specific amounts reserved for planned purchases. Deduct the unfunded portion of each required payment due through the selected horizon, including next month's bills when applicable. Moving money into a required envelope reduces that shortfall by the same amount. Avoid deducting an existing reservation twice. Spending a fully reserved amount consumes its reservation and leaves the daily allowance intact.

Savings already moved outside the budget still count toward their savings envelopes. Their physical transfer does not reduce the daily allowance again. When deriving eligible spending funds from budget-eligible accounts, subtract only the saved amounts that remain within those accounts.

1. Start with eligible funds at the beginning of the day. Adjust immediately for net funding changes during the day, including changes to excluded amounts. Transfers within the eligible pool have zero net effect.
2. Divide this adjusted opening amount by the remaining day count, including today. Ordinary daily spending leaves this base allowance unchanged.
3. Subtract today's eligible spending once. Show any excess separately when available funds reach zero. Each new day spreads the actual remaining pool across the remaining days.

An unreserved purchase from an allowance-excluded envelope can consume more funds than that envelope holds. Provisionally treat the uncovered portion as eligible spending on its actual purchase date. For example, spending 3,000 RUB from a savings envelope holding 1,000 RUB uses 2,000 RUB of available spending funds and leaves an excess of 500 RUB against a daily allowance of 1,500 RUB. This attribution does not transfer money between envelopes. Deduct any outstanding excluded-envelope deficit from the eligible pool when calculating the next day's opening allowance. Coverage from eligible funds reduces the source balance and the deficit equally, avoiding a second deduction. Coverage from another excluded envelope releases the corresponding provisional charge. Recalculate the allowance when coverage changes.

For a required payment already deducted as an unfunded commitment in the allowance calculation, replace the covered-in-advance reservation for its unpaid gap with the resulting excluded-envelope deficit when the payment is confirmed. Count that gap once, without an additional daily-spending charge. If the confirmed purchase exceeds previously reserved or deducted funds, treat the uncovered excess using the unreserved purchase rule. A later coverage movement continues to use the same one-deduction principle.

With 60,000 RUB at opening, 20 days left, 1,000 RUB spent and 40,000 RUB of new eligible funding, the revised daily allowance is 5,000 RUB and 4,000 RUB remains today.

Example with 20 days left and 30,000 RUB eligible funds. The allowance is 1,500 RUB. Spending 2,000 RUB leaves −500 RUB today and 28,000 RUB over 19 days tomorrow, approximately 1,473.68 RUB per day.

Keep kopeck precision in calculations and details. Round positive available amounts down to whole rubles on Home. Recalculate from actual balances to retain residual kopecks. For an exhausted budget, show zero available and offer reallocation. On the last calendar day in calendar mode, show remaining eligible funds and offer carryover, savings or leaving funds unallocated.

Recommend calendar mode for daily or irregular earners and people without a regular income. Recommend payday mode for predictable monthly, twice-monthly, weekly or fortnightly pay. Users with mixed sources choose their preferred mode.

## Forecasts and notifications

Use the mean everyday and discretionary spending over up to seven completed calendar days, including fully recorded zero-spend days and excluding missing or incomplete days. Begin forecasting when at least three completed, fully recorded days are available. With fewer, show Insufficient data. Use a rolling seven-day window once seven calendar days are available. Today's actual spending reduces the current eligible balance, while today's incomplete day is omitted from the average. Compare projected spending through period end with eligible funds.

| Default trigger | Response |
| --- | --- |
| 80% spent | Yellow indicator |
| 100% spent | Allowance exhausted |
| Above 100% | Red indicator and excess amount |
| Over allowance on three days in seven | Trend warning |
| Projected shortfall | Critical warning with expected gap |

Allow threshold customization. Each commitment has its own reminder schedule, defaulting to seven, three and one day before payment, the due date and overdue status. Deliver notifications in the app and via Telegram.
