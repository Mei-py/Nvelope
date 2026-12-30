# Financial rules

## Budget calendar

D266 applies to all financial modules and scheduled jobs. Resolve the financial date centrally on the server in the budget time zone. Each day starts at local midnight and each month starts at local midnight on the first. Preserve existing financial dates when the zone changes. Device time zones can inform an initial suggestion only. Travel never changes the budget zone automatically.

## Monetary amounts

D258 applies to all current and future financial modules. Store amounts in rubles to the kopeck. Use Decimal throughout, never float. Keep extra precision for intermediate calculations and round only as specified by the applicable financial rules.

Accept a comma or a period as the decimal separator and spaces between groups of thousands. Reject more than two fractional digits, exponential notation, NaN and infinity before conversion or storage. Apply field-specific sign and zero rules. Check each resulting balance against the [storage range](DATABASE.md) before saving. Reject the entire operation on overflow.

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

Before the first envelope exists, default ordinary eligible expenses to unallocated funds and require a category. If a purchase exceeds available unallocated funds, require explicit envelope funding for the excess before saving. Keep unallocated funds nonnegative and debit the account once. An expense charged to an empty envelope instead follows normal deficit coverage. Suggest unallocated funds first and require confirmation before moving them.

Record one manually entered expense with one paying account and one or more lines. No bank transaction is required. For a split purchase, calculate the total as the sum of line amounts in kopecks. Recompute it on every line change and verify it again before posting. The same category may occur on lines funded by different envelopes. Aggregate those lines by category in analytics. Record payments from different accounts as separate MVP expenses. Reject future dates for actual expenses. Debit the account once for the total. Require a category for each line. For each line, record its amount under the selected category and deduct it from the selected envelope or unallocated funds, or from the paying account's unassigned outside-budget funds when that source is explicitly chosen. Count only the lines when aggregating category totals.

An expense paid directly with pre-assigned savings held in a budget-excluded account reduces the actual account balance, the selected savings envelope balance and the recorded savings portion outside the budget by the same amount. It appears in category analytics once and leaves the daily allowance unchanged when fully covered by these savings. An expense from unassigned out-of-budget funds debits that account and records the actual category expense without reducing any envelope or ordinary unallocated funds. Show category validation before saving if a required category is missing.

A category can suggest a default envelope. The user can override it per line. Use the category's spending type for reporting even when another envelope funds the purchase. Each top-level expense category defines one spending type (required, everyday or discretionary) for itself and all its subcategories. Subcategories cannot override it (D249).

Suggest the funding envelope's tags when recording an expense. Allow removal before saving. Later changes to envelope tags leave saved expenses intact. Reallocations never count as tagged spending. Users may tag individual lines. A tag applied only to one line contributes only that line's amount to the tag report.

## Analytics

- Monthly income less spending = actual income − actual spending. Report [net savings growth](#savings-and-reserves) separately.
- Income source share = actual receipts for that source ÷ total actual income for the month when positive. Use [plan variances](#planning-and-savings) for income and expenses.
- Include a category if it has a planned amount or actual activity in the selected month. An actual expense in an unplanned category contributes to all applicable totals and shares. A category with a plan and no spending contributes its planned amount. A month without a plan still reports actuals.

- In Transactions, show each expense line on its own row, including repeated categories with different funding sources. Apply filters to matching lines and include each matching amount once. Exclude the parent total from the row sum.
- Report a positive spending variance as remaining plan during the period and savings at period end. Label spending against a zero plan as unplanned.
- Net savings growth = contributions − withdrawals. For positive income, divide net growth by income to obtain the savings rate. Use this net growth to evaluate the monthly savings plan under the [savings rules](#savings-and-reserves).
- From version 1.0, compare month-to-date spending with the full previous month by default. Allow switching to the same elapsed dates in the previous month. Label both ranges.
- Category share equals category spending divided by total spending in the selected period. Percentage change equals the difference from the comparison amount divided by that comparison amount when positive.
- For example, 60,000 RUB spent April 1–10 equals 66.7% of 90,000 RUB spent March 1–31. The change over that baseline is −30,000 RUB (−33.3%).

## Refunds and income

From version 1.0, link full and partial refunds to the original purchase. Restore the refunded amount to the account and corresponding funding source. Keep both events in history. Report purchases and refunds separately in their respective periods. Net spending equals gross spending less refunds received during the selected period. A later refund leaves the original period's report intact. How to select refunded lines in a split purchase remains open.

Record monetary cashback and bank interest as actual income. Funds received in eligible accounts become available for allocation. Interest received in excluded savings accounts remains outside the ordinary budget until the user chooses to assign it to savings or change its eligibility through the applicable financial flow. Exclude loyalty points.

## Scheduling and confirmation

Support one-time plans and recurring income or expenses. Allow daily, weekly, fortnightly, monthly, quarterly, yearly and custom intervals with a start date and optional end date. A planned expense can reference an envelope. Include upcoming events in the calendar and forecast.

On the due date, notify the user and await explicit confirmation for every occurrence. Allow changes to the amount and account before confirmation. Only confirmation posts the event to actuals and balances. Repeated confirmation of the same occurrence must have a single financial effect.

## Daily and irregular income

Users may skip income setup and budget from existing funds with zero expected income. Each source can have an optional monthly estimate independent of payout dates. A monthly estimate alone creates no scheduled receipts.

Record each receipt separately or enter a daily total for a source. Aggregate actual income by source and receipt date. A day without entries contributes zero recorded income and triggers no income-entry reminder or missed-payment alert for daily or irregular earnings. Allow later entry using the actual receipt date. Only explicitly scheduled payouts use the missed-date flow below.

Later income forecasts may suggest a monthly plan based on historical receipts. Forecasts never increase available funds.

## Pay schedules and receipts

Post actual income on the current or a past date. A future date can create an expected payout in the plan with no cash or allocation effect. A receipt may omit its income source. Include it once in actual income under “Без источника”. Creating a source with a name, icon and color creates no schedule or estimate.

On source creation, rename and restoration, trim and collapse spaces, reject blank names, preserve display case and compare without regard to case while keeping Е and Ё distinct (D243, D254). Reserve “Без источника” under the same comparison. Only active sources in the same budget compete for names. Category names are independent. Archived names may be reused. Require a replacement name on restoration conflicts.

Offer only the nearest open payout for the selected source. Use the occurrence's revised date when present. Preselect a match when the receipt date and amount both match, and allow the user to decline. A matched receipt credits the receiving account once and counts toward the selected payout. An independent receipt leaves the expected payout open. Include additional income in actuals and the ordinary plan variance without a separate classification. Income in a budget-excluded account counts in income reports and increases that account's balance without increasing ordinary unallocated funds or triggering the [allocation prompt](#suggested-envelope-funding).

Rescheduling a single payout preserves its original date and stores the revised date on that occurrence alone. Keep the recurring schedule and subsequent payouts intact.

Allow linking or unlinking an existing receipt during editing. After an amount or link change, reassess each affected occurrence using all its linked receipts. Apply the partial or excess rules below. After successful deletion reopen the affected expectation for the outstanding amount, accounting for any other linked receipts. Commit the receipt change, payout status, balance changes and allowance recalculation together. A link change alone does not move cash.

One salary date is sufficient. An advance is optional. By default, group salary and advance installments under one source. Users may separate them and choose which recurring receipts determine the next payday.

- If a monthly income or expense date is missing, use the month's last day and retain the configured day for subsequent months. Keep calendar dates on weekends and holidays in the MVP.
- Schedule changes apply today, next month or on a selected date. Update future expectations and recalculate the allowance when the change takes effect. Preserve confirmed transactions, historical dates and approved plan amounts.
- Offer to match an early receipt to its scheduled occurrence. Keep both dates, count the receipt once and advance to the next eligible payout without shifting the recurring schedule.
- For a partial receipt, record only the money received. Ask whether to expect the remainder on a specified date or close the occurrence. For an excess receipt, close the occurrence and report the full actual amount and positive variance.
- After a missed date, prompt the user to confirm, reschedule or skip the occurrence. Until resolved, use the next known eligible payout as a temporary horizon, falling back to month end if none exists. Expected funds never increase available money.

## History and corrections

Amount filters use the absolute transaction amount with inclusive lower and upper bounds. Match transfers on principal alone. A matching transfer keeps its fee under the spending rules below.

Keep the opening movement in the account journal for balance calculations. Exclude it from transaction history before filtering, calculating daily and period totals or paginating (D325).

For each day in Transactions, show one net amount over all matching entries, including rows on later pages (D331). In general history, daily net = matching income − matching spending. Use the same exclusions and fee rules as the period summary.

For a selected account, daily net = matching credits − matching debits. Include signed transfers and balance adjustments, and debit any fee only on the paying side. Count each account movement once, including a single debit for a split purchase. Budget income and spending continue to exclude transfer principal.

The paying account, date, time and comment belong to the purchase. A change to any of these fields applies to all its lines. Apply the existing account and completed-period checks to the entire affected purchase. Move the full revised debit when changing accounts.

Editing or removing a line recalculates the purchase total and updates the single account debit and affected funding movements together. Preserve sibling amounts, categories and funding choices. Preview the resulting balances before saving. Require confirmation for the selected deletion scope. Removing one line reverses its effects. Deleting the entire purchase reverses all its lines. Treat one surviving line as an ordinary expense, retaining its data and the shared purchase fields.

For the Transactions summary and the selected calendar month on Home, period difference = matching income − matching spending. Calculate daily income and spending and the period summary over all matching records regardless of how many rows are loaded. Exclude transfer principal, opening balances and balance adjustments from income and spending. Count a transfer fee once as spending when its transfer matches, and only on the paying side in single-account history. The expense type filter excludes the transfer and its fee together (D329). Keep allocation and reallocation entries in envelope histories. Purchases funded by an envelope remain searchable by that envelope.

In 0.2.0 keep transaction types fixed (D339). Correct an incorrect type by deleting the saved transaction and recording its replacement separately. Reverse the saved amounts even if a draft contains different values. For transfers, reverse both sides and any fee together before applying the replacement.

Before envelope funding ships, allow a correction that creates or increases a cash overdraft only after showing each affected balance and obtaining explicit confirmation (D338). This includes reducing or moving income and reversing a transfer. Receipt deletion still requires full coverage under the rules below. Without assignments, the available budget amount is the sum of eligible account balances.

Allow a signed nonzero adjustment amount and comment to be corrected, or remove the adjustment (D336). Keep its account and time fixed. Preserve the recorded and observed balances as originally confirmed. Void the linked confirmation on a financial change and exclude it from the latest valid check. Warn before a financial change affecting an already reconciled period and offer a new reconciliation afterward (D337). Never automatically change a subsequent adjustment to absorb the difference.

Require restoration of any archived account involved in a transaction before editing or deleting it. Keep its history readable.

Restore an archived envelope before changing the amount of an expense funded by it or deleting that expense. Comment-only edits require no envelope restoration. An existing expense can retain its archived category. Offer only active categories as replacements.

Allow edits to past and current transactions. Before a financial correction to a completed month, warn about effects on reports and current balances and require confirmation. Moving an expense between months requires a warning naming both months. Recalculate both months, subsequent opening balances, current balances, daily allowances, savings and reports. Preserve combined spending when only the date changes. Support account and envelope balances as of any date.

On save, clear review confirmation for each confirmed month whose financial results changed. Preserve approved plans, their original correction deadlines and manual reallocations. Invite the user to review the revised results. A comment-only edit preserves review status and requires no financial confirmation.

Allow corrections that create an envelope deficit. Offer the existing immediate, partial or deferred coverage flow. Block reconfirmation of the affected month until the deficit is covered. Keep the current month usable.

- Apply amount differences and offer coverage for new deficits. A category change updates reporting and offers the new default envelope as a separate choice.
- Switching envelopes reverses and reapplies funding while preserving category and account. Switching between eligible accounts moves only the account debit.
- Confirm expense deletion. Reverse the account debit, expense lines and coverage movements linked specifically to the purchase. Preserve independent reallocations.
- For a budget-eligible receipt, reduce unallocated funds first and ask which envelopes should supply any remainder. Add increases to unallocated funds and offer to replenish required reserves.
- Delete a budget-eligible receipt only when both the receiving account balance and unallocated funds individually cover the full amount. Reduce both by that amount.
- Delete a receipt on a budget-excluded account only when its unassigned funds cover the full amount. Deduct it from that account without changing ordinary unallocated funds or assigned savings. For a reduction, use free funds on that account first, then ask which savings assignments to reduce under the [reconciliation rules](#voluntary-reconciliation). Record the corrected income once. Increases remain outside the budget.
- On successful deletion remove the receipt from actual income. If a funding check fails, block deletion and keep amount correction available. Preserve existing purchases and independent allocations.
- Correct the receiving account by reversing the original credit and applying the corrected credit together. Apply the [budget-boundary rules](#transfers-between-owned-accounts) when eligibility changes. Count one income event and recalculate affected balances and allocations.

Deleted entries leave calculations immediately. Version 1.0 adds duplication and recovery for 30 days. Decide how to delete purchases with linked refunds during the version 1.0 review.

## Month transition

Start the next month automatically. Users can enter transactions while deferring the previous month's review and confirmation of remaining allocations. Preserve any plan already prepared. Otherwise offer an empty plan or a copy of the previous or another month. Templates follow in version 1.0.

Copy selected planned income, expenses, commitments and savings contributions by default. One-time expenses are opt-in. Exclude actuals and avoid duplicating scheduled occurrences. When copying into an existing draft, fill only blank fields. Preserve manual entries, including explicit zeros.

In the MVP, retain every positive balance in its envelope across months, including surplus after a bill is paid. Keep outstanding commitments reserved. Only a manual reallocation moves the remaining money. Month boundaries create no cash or allocation event.

## Suggested envelope funding

Combine the newly received eligible amount with previously unallocated funds. Prompt for each eligible receipt of at least 1,000 RUB. Smaller receipts remain available for manual allocation. The MVP supports autofill for required payments. Version 1.0 adds a configurable threshold and autofill for other groups. Deferred allocation never reverses the receipt. Filling a group prepares an editable draft. Prioritize required payments by earliest due date when funds are limited. Keep any uncovered amount visible. Allow funding above a suggestion within available funds without changing the approved plan. Apply allocations only on confirmation.

Keep draft amounts on the allocation page until confirmation or departure. Preserve manually set amounts, including explicit zeros, during group fills unless the user explicitly chooses to overwrite them. Clearing a field makes it eligible for the next group fill. Compute draft remainder as current unallocated funds minus the sum of draft amounts. A negative draft remainder prevents review and confirmation until corrected. Recheck available funds and current envelope balances before confirmation. Version 1.0 saves draft amounts separately from financial events and rechecks balances on return. Offer to resume with refreshed projections or start over in that version. Draft changes and resets leave actual balances intact.

For each spending envelope, sum the monthly plan for its linked categories. Count each matching expense line once by category, even if another envelope paid for it. Only the actual funding source is debited. The user chooses the amount to allocate.

Suggested spending top-up = max(0, combined plan − spending in those categories this month − current envelope balance). Subtract the balance once, including any funds carried forward.

Example: groceries, cafés and delivery have plans of 20,000, 5,000 and 3,000 RUB. A 2,000 RUB café visit paid from Travel reduces the remaining Food plan to 26,000 RUB. With 5,000 RUB in Food, suggest 21,000 RUB.

Keep unlinked categories in the monthly plan. For an envelope with no planned spending, retain its balance and allow manual funding without a suggested amount.

For each goal with a monthly plan, suggested top-up = max(0, planned monthly contribution − [net monthly growth for that goal](#savings-and-reserves)). Recalculate at the next allocation even if the goal previously met its monthly plan. Keep suggestions optional. A surplus on one goal does not offset another goal's suggested top-up.

With a 20,000 RUB grocery plan and 5,000 RUB in the envelope, suggest 15,000 RUB at the start of May. With 3,000 RUB already spent in May and 5,000 RUB still available, suggest 12,000 RUB.

Keep overdue occurrences distinct from the next scheduled payment. Warn the user, exclude reserved money from the daily allowance and allow confirmation or rescheduling. A payment due in April and paid in May counts once in May spending. Mark the April commitment as paid late.

## Accounts and reconciliation

The account balance as of a date is the sum of effective signed movements through that date, including the opening movement once. The stored current balance must match this sum through today. See [MVP architecture](ARCHITECTURE.md) for synchronization and verification (D255).

For actual income, expenses and transfers (D314), compare the selected date with today in the budget time zone. Accept any time on today’s date, even if the selected time is later than the current time (D283). Apply the signed movement to the current account balance exactly once when saving, even for a later time today. Keep the entered time in history. Reaching that time has no further balance effect (D284).

With no active accounts, keep planning and history accessible. Require an active account before posting actual transactions. Offer account creation or restoration.

- Sum signed balances of accounts selected for the displayed total, including confirmed ordinary overdrafts. Exclude unused credit limits and keep mortgage and loan principal out of this calculation. Track credit card debt separately.
- Reject transactions dated before the account's opening balance. Offer to correct the opening date with a warning about recalculating history.
- Record an opening balance as a distinct event outside period income. Opening funds in eligible accounts are immediately available for allocation. Borrowed funds are ineligible.
- Require a unique name among active accounts. Reject negative opening balances for every account type at creation (D241). Record the observed opening amount at the user-selected current or past date. Reject future opening dates. For a newly created savings account, exclude its funds from the budget by default and include them in the headline total. The user may explicitly enable budget inclusion. For ordinary accounts, default both independent inclusion switches to enabled. Keep borrowed funds excluded.
- On creation, rename and restoration, trim account names, collapse consecutive spaces to one and reject empty results. Preserve display case. Compare active names per budget without regard to case or account type. Keep Е and Ё distinct (D243).
- In 0.1.0, allow correction of the opening amount and date only while the opening movement is the sole movement on the account (D242). Require a nonnegative amount and a date no later than today. Recheck eligibility at confirmation and update the original movement and affected totals atomically. Record no income, expense or adjustment.
- Require exactly one default account whenever active accounts exist. Automatically designate the first account. Selecting a different default replaces the previous selection. When the current default is deselected or archived, require selection of another active account if one exists. With no active accounts, leave the default unset until the next account is created. After creation with a positive eligible opening balance, offer allocation; deferral leaves the opening balance recorded.
- For a backdated entry, recalculate balances from its effective date through today. Use today’s balance for the preview and overdraft check. Show historical balances only in analytics or when the user requests a balance for a specific date (D279).
- If an ordinary account would go negative today, offer to change the account, record a missing transfer or income, reconcile the balance or explicitly confirm the overdraft. Envelope coverage cannot correct a cash account balance. For an expense, refresh the projected balance after saving missing income. If it is still negative, require explicit confirmation before posting the expense (D277). Commit the income independently. Canceling the expense discards only its draft and preserves the posted income and its balance effect (D278).
- Verify after every financial operation that total funds in allocation-eligible accounts plus the recorded portion of savings already allocated to savings envelopes and held in budget-excluded accounts equals the sum of all signed envelope balances plus unallocated funds. The recorded outside-budget portion represents actual money already assigned to savings, never additional cash or ordinary unallocated funds. Include temporary deficits exactly once. Use allocation eligibility independently of dashboard visibility. For each excluded account, the recorded portion must be supported by its actual funds. A user explicitly chooses the purpose of a transfer that changes this portion.
- During reconciliation, show the recorded balance, observed balance and difference. Let the user record a missing transaction or record the difference as a separate adjustment visible in history and reported in a separate “Корректировки” row in future Analytics (D341).
- Correcting an opening balance recalculates subsequent history and allocatable funds for eligible accounts. A current adjustment takes effect today and preserves earlier balances. Explain both choices before confirmation.
- Starting in version 1.0, several savings envelopes may optionally reference the same savings account for comparison. Calculate the difference as the actual account balance minus the sum of the linked envelope balances. Display a discrepancy for review. Linking itself does not post movements or automatically set either balance, and envelope funds are not counted as additional cash. Q467.1 confirms this comparison-only relationship. Account inclusion in the budget remains independently configurable. A transfer of already assigned savings into a budget-excluded account preserves savings envelope balances (Q470).

### Voluntary reconciliation

Difference = observed account balance − current recorded account balance. Recompute after posting a missing transaction. A confirmed match updates the last reconciliation date without creating a financial entry. For a confirmed difference, post a current balance adjustment with an optional comment. Exclude it from income and spending.

For a budget-eligible account, add a positive adjustment to unallocated funds and offer distribution. Cover a decrease from unallocated funds first. Require the user to select envelopes and amounts for the remainder. For an excluded savings account, reduce unassigned funds there first. If assigned savings exceed the remaining cash, require the user to select the affected savings assignments and reduce their envelope balances by the uncovered amount. Use actual assignments independently of comparison links.

Review one account at a time in the MVP. Version 1.0 adds combined review of selected accounts. Apply the checks, adjustments and funding changes atomically after confirmation. Each expense, income or transfer saved during the review takes effect immediately. Canceling reconciliation retains those transactions, discards pending changes including any unsaved adjustment and leaves the last reconciliation date unchanged (D319).

### Changing account inclusion and type

When enabling budget inclusion for an existing excluded account, preserve assigned savings envelope balances and remove the corresponding portion from savings held outside the budget. The remaining, unassigned actual funds become ordinary unallocated funds. When disabling budget inclusion, preview the effects, and let the user identify already assigned savings to retain outside the budget and other funds to release from the budget. Require full coverage of the reduction caused by disabling inclusion. The D387 transfer warning does not relax this check. Inclusion changes do not move actual money between accounts or create income or spending. On type change, preserve the user's chosen inclusion switches. Apply type-based defaults only during account creation.

## Returning after inactivity

The MVP retains balances and supports individual reconciliation and manual redistribution. Starting in version 1.0, after 30 days without financial activity, show the duration and require account reconciliation. Recording or confirming a transaction, allocating funds or reconciling balances restarts the timer. Opening the app alone leaves it unchanged.

Confirm each current account balance. Use the existing Balance adjustment entry for differences, with no special return label. Exclude adjustments from income and spending. Preserve opening balances and prior history.

Show the previous balance of every active savings and reserve envelope, including the emergency fund. Require the user to confirm or correct each amount, including zero. Keep confirmed balances. Reset required, everyday and discretionary envelopes to zero. Preserve envelope definitions, goals and earlier movements.

Unallocated funds = reconciled allocation-eligible account total + confirmed portion of previously allocated savings held outside the budget − sum of confirmed savings and reserve envelope balances. Compare the confirmed savings and reserve balances with the actual funds represented in this calculation. If their combined balance exceeds those funds, show the discrepancy and require correction before committing. Apply the reconciliation together and exclude the reset from income and spending.

Ordinary month transitions and voluntary single-account checks do not trigger this reset. Active users can reconcile an individual account at any time. The MVP has no separate voluntary full reset.

Allow bulk marking of missed occurrences as skipped during reconciliation, with no balance effect. Keep actual unpaid commitments outstanding and future recurrence intact.

Mark missing periods as No data and exclude them from averages, forecasts and habit analysis. Label partial periods as Incomplete data. Resume from today without requiring missing entries. Calculate the allowance from current funds and remaining days. Offer a plan for the rest of the month, including an editable copy of a previous plan if the current plan is still unapproved.

## Archiving

**Expense category deletion (D251).** Allow permanent deletion of one unused active or archived category or subcategory after explicit confirmation. Preset origin and cosmetic edits do not count as use. Transaction history or approved plan references require archiving. Block deletion while any active or archived child, draft plan reference, envelope link or scheduled payment reference remains. Recheck ownership and dependencies at deletion time. Never cascade deletion.

**Expense categories (D250).** Archiving a subcategory affects only that child. Before archiving a parent, show the count and names of all active children affected. Resolve active scheduled references across the affected branch first. On confirmation, archive the parent and those children atomically. Preserve account balances, actual spending, transaction history and approved plan history.

Restoring a parent restores only children archived with it. Leave previously archived children archived. Require an active parent before individual child restoration. For any name conflict across the active category list, request a replacement name before restoring the group atomically. Canceling either action leaves all records unchanged.

Allow the user to distribute a positive envelope balance across multiple active envelopes or move it to unallocated funds. Require the destinations to account for the full remaining balance before confirming reallocation and archiving together. Canceling leaves all balances and links unchanged. Reallocation is neither income nor spending.

Archiving an envelope clears favorites and category defaults and excludes it from new transactions. Preserve the name, style, tags, movements and previous analytics. Restore at zero with the saved appearance and tags. Require a new name if the original is in use. Leave favorites, category defaults and payment links unset.

Allow permanent account deletion only when the opening entry is the sole movement and there are no confirmed reconciliations, including matches (D323, D324). Warn that deletion is irreversible and show any nonzero opening amount that will be removed. Delete the opening and account together. A zero balance alone does not establish that an account is unused. Delete only unused envelopes and categories. Archive items with history or approved plan references. Resolve active scheduled references by changing or canceling them first. Accounts and envelopes must have zero balance before archiving. Transfer remaining account funds, reallocate positive envelope balances to another envelope or unallocated funds, and cover deficits first. Allow cancellation and later restoration of archived items.

In the MVP, transfer the full positive balance before archiving. Version 1.0 adds a transfer within the archive flow. Require settlement of a negative balance. Allow individual replacement of scheduled account references. Version 1.0 adds bulk replacement. Restore at zero with history and settings preserved. Resolve active name conflicts before restoration. Make the restored account the default if it is the only active account, otherwise retain the current default.

Exclude archived categories from new entry and by default from copied plans. Preserve historical reports and all approved plans, including the current one.

Before archiving an income source, require cancellation or reassignment of its future scheduled payouts. Preserve recorded receipts and their historical source. Exclude archived sources from new receipt selection and frequent source shortcuts.

## Manual envelope reallocation

Allow a positive-balance active envelope to fund one or more distinct active destination envelopes or return money to unallocated funds. The user chooses each positive amount, and the sum may equal or be less than the source balance. Reject any total exceeding the current source balance. Preview source balance minus the total and each destination balance plus its assigned amount. Revalidate at confirmation and apply all movements together. Allow an optional comment for the combined movement.

Reallocation preserves actual account balances, income, expenses and approved plans. Recalculate funding gaps, goal progress and the [daily allowance](#daily-allowance) from the projected balances before confirmation, and actual balances afterward. Where required payments become underfunded, show their missing amounts and due dates and require explicit confirmation. When withdrawing from a savings goal, show its projected progress. Apply the existing protection and deficit-coverage rules.

Block new allocations while any ordinary account has a negative balance. Keep its actual balance visible and allow corrective transfers.

## Transfers between owned accounts

Treat the principal as a single transfer with two linked movements. Debit the source and credit the destination by the same amount. Exclude both movements from income and expenses. A plain account transfer leaves all envelope balances unchanged, including across the budget boundary. Only an explicit envelope instruction debits the selected amount from the chosen envelope of any type, including required payments. Credit a destination envelope only if specified. Apply the instruction with the transfer without a second cash debit. The source and destination accounts must be distinct and active. Reject future dates. Store the actual time and optional comment. Require explicit confirmation for an ordinary account overdraft.

Moving existing savings to an excluded savings account preserves their purpose. Track where assigned savings are held separately from instructions to debit an envelope. Never count the same funds as a new contribution.

A return transfer of previously allocated savings to an eligible account preserves the savings envelope balances and reduces the recorded portion held outside the budget by the returned amount. Such funds remain allocated to savings until the user reallocates them or records an expense. It does not create unallocated funds or an additional contribution.

Transfers of unassigned funds out of the budget reduce unallocated funds. Returning those funds increases unallocated funds. Transfers within the budget have no unallocated-funds limit. When an ordinary outbound transfer exceeds available unallocated funds, show the uncovered amount in the existing form and allow saving without requiring coverage (D387). Keep any cash overdraft confirmation separate. Reconciliation decreases still require full coverage. Never debit envelopes automatically.

Require an explicit purpose choice for transfers where savings and other funds receive different treatment. A mixed transfer can contain amounts for both purposes, which must sum to the principal. Validate each portion against the applicable savings or budget rules and commit the linked account and budget movements together in one transfer event.

On creating a budget-excluded savings account with an actual positive opening balance, offer optional allocation of its existing money directly to savings envelopes. The user chooses each savings envelope and amount within the account's unassigned actual funds. Confirmed assignment increases the savings envelope balances and recorded savings held outside the budget by the same amount, with no change to physical account balances, period income or ordinary unallocated funds. Treat previously accumulated money that predates budget tracking as an opening savings balance, outside current-month contribution actuals. Money not assigned remains outside the budget.

For transfers between two excluded savings accounts, keep savings envelope balances and ordinary unallocated funds unchanged. Move the relevant recorded savings portion between the actual accounts if the transfer includes previously allocated savings. Any unassigned portion remains outside the budget.

Record a fee as part of the transfer without assigning or creating an expense category (D311). Envelope funding in 0.3.0 is independent of categories. Debit the fee from the source account in addition to the principal. Count only the fee as spending. Preview both account balances including the fee, and save, edit or reverse the linked movements and fee together. A transfer across accounts with different headline-inclusion settings can change the displayed total.

Allow changes to both accounts, amount, fee, date, time and comment. Preview all affected balances, including accounts removed from the transfer. When deleting, return the principal to the sender, remove it from the recipient and reverse any associated allocation changes. Restore the fee to the sender and its funding source and remove it from reported spending in the same operation.

## Planning and savings

Automatically save edits to the monthly draft across visits. The user explicitly approves a plan, including after the month starts. Warn before approval. Corrections are allowed until 48 hours after original approval. Editing never extends that deadline. A draft remains a draft when the month starts. Income, spending and allocations remain available before approval.

For a source with dated payouts, total the expected amounts for that month. For an unscheduled source, allow a manually entered monthly estimate. Count the source once in expected income.

Enter the category target manually when planning at parent level. For a detailed plan, derive the parent target from the sum of its subcategory targets. Attribute expenses without a subcategory directly to the parent category. Count each amount once when rolling up categories and spending groups.

Include each scheduled recurring or one-time occurrence once in its draft month's category, including when copying a plan. Scheduled payments count toward an explicit category target. Preserve that target even if scheduled commitments exceed it. For example, a 3,000 RUB pass within a 10,000 RUB transport plan leaves 7,000 RUB for other planned spending. A 7,000 RUB bill against a 5,000 RUB target leaves the target at 5,000 RUB. Report actual spending only on confirmation. Draft changes and plan approval do not post transactions or allocate money. Apply a recurring payment revision to occurrences from the chosen effective date in all affected drafts. Preserve earlier occurrences, explicit category targets and approved plans.

Users can still schedule or record unexpected one-time expenses, such as a doctor visit. Track them outside the approved plan. Show confirmed amounts in the appropriate category and in the unplanned total, counting each expense once. A scheduled visit affects actuals only after confirmation. Reallocation, deficit coverage and corrections to actual transactions preserve planned amounts. Planning 20,000 RUB and spending 25,000 RUB produces a −5,000 RUB variance even after full funding.

- Income variance = received income − expected income.
- Spending variance = planned expenses − actual expenses.
- Planned savings capacity = expected income − all planned expenses.
- Planned remainder = planned savings capacity − planned savings contributions.
- Savings capacity based on receipts = received income − all planned expenses.

For the Planning banner only, display “Можно отложить” as max(0, planned savings capacity). Calculate the planned remainder from the original signed capacity so the deficit includes any excess of planned expenses over expected income. Actual receipts and spending do not change these plan figures.

Allow approval with zero expected income. If the planned remainder is negative, show the projected shortfall and allow confirmation. Existing balances may cover it. The planned remainder measures the monthly plan independently of cash on hand and unallocated funds.

Include required, everyday and discretionary expenses in the expense plan. Track intended savings contributions separately to avoid deducting them twice. For example, 143,000 RUB received against 85,000 RUB of planned expenses gives 58,000 RUB of capacity before contributions and overruns. Exclude carried balances from the planned remainder. Use the existing unallocated balance as the amount available for additional allocation. Apply the [funding rules](#suggested-envelope-funding) without deducting posted spending or contributions again.

Each savings goal requires a target amount. A deadline is optional. The user chooses each month's intended contribution and manually selects the destination and amount for actual contributions. Show opening balance, planned and actual contributions, withdrawals, closing balance, progress, required monthly contribution and estimated completion when sufficient data exists.

For an active goal with a deadline, recommended monthly contribution = max(0, target amount − current savings) ÷ number of calendar months from the current month through the deadline month, inclusive. A deadline later this month leaves one month. The recommendation guides the user's choice and never overwrites the planned contribution. For a passed deadline follow the [goal lifecycle](#savings-goal-lifecycle).

### Savings and reserves

Savings and Envelopes share the same balances and movements. Total saved = sum of active savings envelope balances + sum of active reserve balances. Include the emergency fund once in reserves. Include assigned savings held outside the budget. Account balances and transfers of already assigned funds between accounts add nothing to the total. For a past month, use closing balances at the end of the selected month and only that month’s activity for the performance summary.

Ordinary reserves have an optional target and no deadline in 0.3.0 (D370). The user may designate one reserve as the emergency fund with a fixed target in the personal MVP. Version 1.0 adds a target based on months of total expenses. The reference period for that option remains open.

Use existing allocation and reallocation rules for top-ups. A purchase can draw directly from savings or follow a reallocation to a spending envelope. Count the purchase once. Offer to reassign any remainder.

For the combined monthly summary, count new funds entering savings or reserves as contributions. Count funds released to a spending envelope as withdrawals at reallocation. Count a purchase paid directly from savings as a withdrawal and an actual expense. A later purchase from a previously funded spending envelope counts as an expense only. Transfers among savings goals and reserves appear in both movement histories and contribute zero to both combined figures. Opening balances and reconciliation adjustments affect balances and history only.

Compare monthly net savings growth with the planned savings contribution. For a positive plan, fulfillment = net savings growth ÷ planned contribution. A plan is met when net growth reaches the planned amount. Keep gross contributions and withdrawals visible separately. Existing balances cannot satisfy the month's plan.

Require additional confirmation before spending or reallocating money from the emergency fund. Preview the amount taken, projected balance and percentage of the target remaining in the fund.

For an individual goal, net monthly growth = contributions − withdrawals + reallocations received from other savings or reserve envelopes − reallocations sent to them. Count each movement once. Apply the same rule to reserves. Exclude opening amounts and reconciliation adjustments. Compare this net amount with the individual monthly plan. Internal reallocations cancel in the combined result. A goal may exceed 100% while another falls short.

Monthly internal reallocation per goal or reserve = amounts received from other savings or reserve envelopes − amounts sent to them. Use the presence of at least one such movement in the selected month to determine report visibility. The combined value is zero because each internal movement has both a sender and a recipient.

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

When required commitments consume or exceed the available pool, show zero available today. Show any remaining payment shortfall separately through Baksik. Count each reservation once.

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

## Block 3 funding calculation proposal

Pending owner review for stage 3.4. This extends the earlier balance equality for D387 and negative opening totals. It keeps existing coverage rules for other operations.

- At a given cutoff, take signed cash in eligible accounts, add only the attributed savings still held in excluded accounts and subtract all signed envelope balances. Use effective dates and the applicable account eligibility. Count a negative envelope once. Exclude targets, plans and credit limits.
- Call the result R. Free funds = max(R, 0). Uncovered amount = max(−R, 0). Never post either value as a movement. This is a funding mismatch, distinct from an individual account overdraft or an individual envelope deficit.
- Eligible cash + attributed outside savings + uncovered amount = signed envelope balances + free funds. R at zero gives zero for both. The equality alone cannot verify journal integrity.
- Proposed consequence for approval. New unassigned eligible money first reduces an existing gap. Only the excess becomes free. A return of already assigned outside savings changes physical location only. Neither case automatically reverses envelope choices.
- Example in RUB. From 100,000 eligible and 90,000 assigned, move 30,000 unassigned outside (D387). Free falls from 10,000 to zero and the gap becomes 20,000. Returning 5,000 leaves a 15,000 gap. Receiving 25,000 next leaves 10,000 free. No envelope entry is needed. A separate negative ordinary account still blocks new allocations (D386), even if free funds are positive.

## Standalone reallocation

The owner can reassign available money between active envelopes at any time. Record equal and opposite envelope entries together, without account movements, income or spending. A later expense counts once under the purpose selected for that expense. Cancelling the purchase leaves an already confirmed reallocation intact.

### Inline first purchase (D390)

For a new empty envelope created in an ordinary eligible purchase draft, use free funds equal to the expense when sufficient and permitted. Recheck availability before the cash debit. Record the linked assignment and spending as separate changes with one account debit. Count only the purchase in spending, with no income or savings contribution. Keep standalone reallocations independent. This replaces the earlier default for that specific first-use path. Do not silently fund a shortfall or bypass the negative-account rule.

## Purchase coverage (D393)

For this transition, residual equals eligible account balances less the sum of signed envelope entries. Free funds equal the greater of zero and residual. An eligible purchase consumes its full amount once from cash and once from its envelope. The linked allocation equals the positive shortfall against the current envelope balance. Require sufficient free funds and no negative account for a new allocation. A newly drafted envelope starts at zero. Confirm the allocation explicitly for an existing envelope. This supersedes deferred coverage for new purchases.

An excluded account purchase records its purpose without consuming eligible funds. Preserve eligibility at posting. Deleting a purchase restores the original split. Reduce its linked allocation first on a decrease. For an increase, use remaining envelope funds before increasing the linked allocation. Independent allocations survive. Historical mappings never generate financial entries.
