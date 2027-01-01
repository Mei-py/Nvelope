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

### Backdated purchase classification

**Accepted (D408).** When recording a purchase, use the selected envelope's current type at first save, including for a past purchase date. The financial date and time place the debit and expense in history. They never select a former envelope type. Keep the optional child category separate. No historical type picker is needed.

Health changes from Everyday to Reserve on June 7. A 1,500 RUB pharmacy purchase made on June 5 and first recorded on June 10 counts as Reserve spending on June 5. A purchase already recorded on June 5 keeps its Everyday classification. Count each purchase once. A later rename updates the displayed name and a later type change leaves both classifications intact. Preserve the [original funding treatment](#historical-purchases-after-the-transition) of earlier purchases (D402).

## Expense details and tags

For a first purchase, allow an inline envelope funded from sufficient free money. Offer [deferred coverage](#purchases-during-a-shortfall) if needed. Keep unallocated funds nonnegative and debit the account once.

Record one manually entered expense with one paying account and one or more lines. No bank transaction is required. For a split purchase, calculate the total as the sum of line amounts in kopecks. Recompute it on every line change and verify it again before posting. The same category may occur on lines funded by different envelopes. Aggregate those lines by category in analytics. Record payments from different accounts as separate MVP expenses. Reject future dates for actual expenses. Debit the account once for the total. Require a purpose for each line. Record the amount under that envelope and its optional category. Review funding choices for splits in block 7. Count only the lines when aggregating category totals.

A purchase from a fully funded savings or reserve envelope reduces cash and the envelope by the same amount. Record spending once. Changing the paying account does not change the purpose. For new purchases the envelope supplies the purpose and the optional child supplies reporting detail (D391, D397). Preserve the earlier category and spending type on legacy records.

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

Record monetary cashback and bank interest as actual income on any account. Apply the same allocation rules to interest on savings accounts. Exclude loyalty points.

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

Offer only the nearest open payout for the selected source. Use the occurrence's revised date when present. Preselect a match when the receipt date and amount both match, and allow the user to decline. A matched receipt credits the receiving account once and counts toward the selected payout. An independent receipt leaves the expected payout open. Include additional income in actuals and the ordinary plan variance without a separate classification. Apply the [allocation prompt](#suggested-envelope-funding) independently of account type.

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

Before envelope funding ships, allow a correction that creates or increases a cash overdraft only after showing each affected balance and obtaining explicit confirmation (D338). This includes reducing or moving income and reversing a transfer. Receipt deletion still requires full coverage under the rules below. Without assignments, the signed remainder is the total across all accounts.

Allow a signed nonzero adjustment amount and comment to be corrected, or remove the adjustment (D336). Keep its account and time fixed. Preserve the recorded and observed balances as originally confirmed. Void the linked confirmation on a financial change and exclude it from the latest valid check. Warn before a financial change affecting an already reconciled period and offer a new reconciliation afterward (D337). Never automatically change a subsequent adjustment to absorb the difference.

Require restoration of any archived account involved in a transaction before editing or deleting it. Keep its history readable.

Restore an archived envelope before changing the amount of an expense funded by it or deleting that expense. Comment-only edits require no envelope restoration. An existing expense can retain its archived category. Offer only active categories as replacements.

Allow edits to past and current transactions. Before a financial correction to a completed month, warn about effects on reports and current balances and require confirmation. Moving an expense between months requires a warning naming both months. Recalculate both months, subsequent opening balances, current balances, daily allowances, savings and reports. Preserve combined spending when only the date changes. Support account and envelope balances as of any date.

On save, clear review confirmation for each confirmed month whose financial results changed. Preserve approved plans, their original correction deadlines and manual reallocations. Invite the user to review the revised results. A comment-only edit preserves review status and requires no financial confirmation.

Allow corrections that create an envelope deficit. Offer the existing immediate, partial or deferred coverage flow. Block reconfirmation of the affected month until the deficit is covered. Keep the current month usable.

- Apply amount differences and offer coverage for new deficits. A category change updates reporting and offers the new default envelope as a separate choice.
- Switching envelopes reverses and reapplies funding while preserving category and account. Switching between owned accounts moves only the account debit.
- Confirm expense deletion. Reverse the account debit, expense lines and coverage movements linked specifically to the purchase. Preserve independent reallocations.
- Treat all receipts alike across accounts. For a reduction, use unallocated funds first and ask which envelopes should supply any remainder. Increases add to the signed remainder. Offer [restoration of previous releases](#increasing-a-corrected-receipt) and replenishment of required reserves. Apply each confirmed amount once.
- Delete a receipt only when both the receiving account and unallocated funds individually cover the full amount. Remove it from actual income. If either check fails, keep amount correction available. Preserve existing purchases and independent allocations.
- Correct the receiving account by reversing the original credit and applying the corrected credit together. Moving an unchanged receipt affects only those account balances. Count income once.

Deleted entries leave calculations immediately. Version 1.0 adds duplication and recovery for 30 days. Decide how to delete purchases with linked refunds during the version 1.0 review.

### Increasing a corrected receipt

**Accepted (D405).** Preserve releases made to cover reductions of a receipt. If the owner later increases the same receipt, offer to restore the released amount to the original envelopes. Only an explicit confirmation creates a top-up. Declining keeps the increase available under the usual funding rules. Keep intervening allocations and a single corrected receipt.

A single 50,000 RUB receipt funds 30,000 in Rent and 14,000 in Vacation, leaving 6,000 free. The owner corrects the receipt to 40,000. Use the 6,000 free first. The owner selects 4,000 from Vacation for the remaining difference. The account now holds 40,000, Rent holds 30,000, Vacation holds 10,000 and nothing is free. The release creates no spending or second cash debit.

Correcting the receipt back to 50,000 makes 10,000 available. Offer to restore 4,000 to Vacation. Accepting leaves 14,000 in Vacation and 6,000 free. Declining leaves 10,000 in Vacation and 10,000 free. The account holds 50,000 in either case.

Limit each offer to the outstanding release for that envelope. The combined offer cannot exceed the smaller of the increase and the funds available after correction. Recheck allocation eligibility (D404). If the receipt rises only to 42,000, offer at most 2,000. If accepted, a later increase to 50,000 can restore only the remaining 2,000. A comment edit, an unchanged amount or a different receipt cannot trigger this offer.

## Month transition

Start the next month automatically. Users can enter transactions while deferring the previous month's review and confirmation of remaining allocations. Preserve any plan already prepared. Otherwise offer an empty plan or a copy of the previous or another month. Templates follow in version 1.0.

Copy selected planned income, expenses, commitments and savings contributions by default. One-time expenses are opt-in. Exclude actuals and avoid duplicating scheduled occurrences. When copying into an existing draft, fill only blank fields. Preserve manual entries, including explicit zeros.

In the MVP, retain every positive balance in its envelope across months, including surplus after a bill is paid. Keep outstanding commitments reserved. Only a manual reallocation moves the remaining money. Month boundaries create no cash or allocation event.

## Suggested envelope funding

Combine the newly received amount with previously unallocated funds. Prompt for each receipt of at least 1,000 RUB. Smaller receipts remain available for manual allocation. The MVP supports autofill for required payments. Version 1.0 adds a configurable threshold and autofill for other groups. Deferred allocation never reverses the receipt. Filling a group prepares an editable draft. Prioritize required payments by earliest due date when funds are limited. Keep any uncovered amount visible. Allow funding above a suggestion within available funds without changing the approved plan. Apply allocations only on confirmation.

In 0.3.0, use amounts and due dates entered from required envelopes for autofill (D420). Keep separate payments on the same envelope distinct (D91). Setting a due date or funding an envelope does not record payment.

For required-payment autofill and reallocation coverage checks (D425, D446), use the budget’s local date through the selected end date inclusive. The initial 30-day window ends 29 calendar days after today. Other choices are the last day of this month, the last day of next month or an explicit date. Include overdue unpaid bills (D29), exclude paid bills and account for existing coverage once (D103). Both workflows share one period preference. The window limits suggestions and warnings without changing payment schedules. Manual funding may exceed the suggestion within available funds. Remember the last period type and recalculate relative dates on return. A custom period needs a fresh date. Add the next-payday option with scheduled income in 0.6.0.

For monthly bills (D423), keep the configured day and use the last day of shorter months when needed. Each month has a separate amount and payment status. Keep unpaid earlier bills outstanding (D29). An individual amount may differ from the recurring amount. Only a confirmed expense changes cash.

Under D429, exclude cancelled bills from autofill and outstanding commitments. Preserve earlier arrears (D29) and all actual payments. Close a partially paid occurrence for the amount already paid (D427). Cancellation neither moves envelope money nor posts a refund.

Changing a scheduled amount (D424) updates one occurrence by default. A series revision applies from the selected occurrence to subsequent unpaid occurrences without replacing later individual overrides. Preserve earlier bills, including arrears, and paid amounts. Refresh funding suggestions immediately without moving cash or envelope funds. Correcting a posted expense does not revise the recurring amount.

For equal due dates (D422), first account for existing coverage and preserve manual inputs (D97). If funds are insufficient, each eligible bill receives the remaining available amount times its shortfall divided by the total eligible shortfall for that date. Skip fully funded bills. Aggregate by envelope before manual adjustment and confirmation (D430). Shares within one envelope describe coverage and create no separate transfers.

For D421, suggest a bill only when one open payment in the selected envelope has an outstanding amount matching the expense. Allow manual selection or no link. Prefill the outstanding amount when paying from a bill. In the current implementation, automatic matching considers overdue and current-month occurrences. Later generated occurrences remain available for explicit selection. This keeps viewing a future month from changing today's suggestion. A series day edit stays within the selected occurrence's original month to avoid generating a duplicate next month. Reschedule a single occurrence to move it to a different month. These scope choices are open for owner review.

**Partial bill payments (D427).** Paid amount equals the sum of current linked expenses. Outstanding equals zero for explicit early closure and otherwise max(0, scheduled amount − paid amount). When a linked expense is below the outstanding amount, require a choice to keep the remainder due on the original date or close only this occurrence. Only the open remainder participates in coverage and overdue calculations. Show any excess without another confirmation or crediting the next bill. Preserve planned amounts, subsequent bills and surplus envelope funds. Recompute from remaining links after edits or deletion and reverse only the affected expense. Closing a bill never creates a second debit.

Under D428, apply D427 to each linked bill independently. Count the purchase once, even when several lines pay bills in the same envelope.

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
- Record an opening balance as a distinct event outside period income. Include the opening balance of every account once. Offer an explicit assignment for pre-existing savings. Treat it as opening savings outside monthly contribution actuals. Borrowed funds are ineligible.
- Require a unique name among active accounts. Reject negative opening balances for every account type at creation (D241). Record the observed opening amount at the user-selected current or past date. Reject future opening dates. Include all own funds in the budget (D399). Default the headline display switch to enabled for all account types. Keep borrowed funds excluded.
- On creation, rename and restoration, trim account names, collapse consecutive spaces to one and reject empty results. Preserve display case. Compare active names per budget without regard to case or account type. Keep Е and Ё distinct (D243).
- In 0.1.0, allow correction of the opening amount and date only while the opening movement is the sole movement on the account (D242). Require a nonnegative amount and a date no later than today. Recheck eligibility at confirmation and update the original movement and affected totals atomically. Record no income, expense or adjustment.
- Require exactly one default account whenever active accounts exist. Automatically designate the first account. Selecting a different default replaces the previous selection. When the current default is deselected or archived, require selection of another active account if one exists. With no active accounts, leave the default unset until the next account is created. After creation with a positive opening balance, offer allocation. Deferral leaves the opening balance recorded.
- For a backdated entry, recalculate balances from its effective date through today. Use today’s balance for the preview and overdraft check. Show historical balances only in analytics or when the user requests a balance for a specific date (D279).
- If an ordinary account would go negative today, offer to change the account, record a missing transfer or income, reconcile the balance or explicitly confirm the overdraft. Envelope coverage cannot correct a cash account balance. For an expense, refresh the projected balance after saving missing income. If it is still negative, require explicit confirmation before posting the expense (D277). Commit the income independently. Canceling the expense discards only its draft and preserves the posted income and its balance effect (D278).
- Reconcile account movements and envelope assignments after every financial operation. Use the [block 3 calculation](#block-3-funding-calculation-proposal) for negative as well as positive totals.
- During reconciliation, show the recorded balance, observed balance and difference. Let the user record a missing transaction or record the difference as a separate adjustment visible in history and reported in a separate “Корректировки” row in future Analytics (D341).
- Correcting an opening balance recalculates subsequent history and allocatable funds across accounts. A current adjustment takes effect today and preserves earlier balances. Explain both choices before confirmation.
- Starting in version 1.0, several savings envelopes may optionally reference the same savings account for comparison. Calculate the difference as the actual account balance minus the sum of the linked envelope balances. Display a discrepancy for review. Linking itself does not post movements or automatically set either balance, and envelope funds are not counted as additional cash. Q467.1 confirms this comparison-only relationship. A transfer of already assigned savings preserves envelope balances (Q470).

### Voluntary reconciliation

Difference = observed account balance − current recorded account balance. Recompute after posting a missing transaction. A confirmed match updates the last reconciliation date without creating a financial entry. For a confirmed difference, post a current balance adjustment with an optional comment. Exclude it from income and spending.

Apply the same rules to every account, including savings accounts. A positive adjustment increases the signed remainder. Offer distribution when funds are available. Cover a decrease from unallocated money first. Require explicit envelope choices for the full remainder. A 500 RUB decrease with 200 free requires 300 released. Record one adjustment and no expense.

**Adjustment corrections (D336, D400).** Review a replacement against the balances with the old adjustment and its dependent releases reversed. Keep unrelated allocations intact. A comment-only edit preserves the original releases. A release must have a surviving negative adjustment. If reversing a positive amount would consume money already assigned, first free that portion through redistribution. The opening and account deletion exceptions (D406, D410) do not apply here.

Review one account at a time in the MVP. Version 1.0 adds combined review of selected accounts. Apply the checks, adjustments and funding changes atomically after confirmation. Each expense, income or transfer saved during the review takes effect immediately. Canceling reconciliation retains those transactions, discards pending changes including any unsaved adjustment and leaves the last reconciliation date unchanged (D319).

### Changing account inclusion and type

D399 removes the account-level budget switch. Preserve the headline preference on type changes. Editing the type, hiding the balance or excluding an account from the displayed total changes no financial amount. Follow the [transition for previously excluded accounts](DATABASE.md#upgrade-and-recovery) (D412).

### Existing savings at setup or upgrade

**Existing rules (D50, D150, D399).** Count each account balance once. Let the owner set aside existing savings explicitly or defer. Count the initial amount toward the goal balance. Exclude it from income and the month's savings contributions. On upgrade preserve existing assignments and verify the [change in available funds](DATABASE.md#upgrade-and-recovery) during activation. Show current amounts in the regular summary (D412). Never infer a new assignment from a savings account.

**Applying D399 and D406.** With 10,000 RUB on a card and 40,000 in a newly added deposit, the budget holds 50,000. Confirming 30,000 of existing savings in Vacation leaves 20,000 free. When the owner chooses to allocate after the upgrade, show the existing 10,000 in Vacation and confirm only the additional 20,000 needed to reach 30,000. Recheck available funds and D404. Neither action moves cash.

### Opening balance corrections

**Accepted (D410).** Keep the D242 eligibility checks. While the opening is the only account movement, preview an eligible correction against all assigned funds. If reducing it creates or increases a shortfall, show the projected cash, assignments and gap and allow explicit confirmation as for [deletion](#closing-an-account-or-correcting-a-setup-error) (D406). Keep the account, update its original opening and preserve all envelope entries. Record no income, expense or reconciliation adjustment.

With 10,000 RUB on the card and 30,000 in Vacation, correcting the deposit opening from 40,000 to 25,000 leaves 35,000 in cash and 5,000 free. Correcting it to 15,000 instead leaves 25,000 in cash, 30,000 in Vacation, zero free and a 5,000 budget shortfall. Both account balances are positive. No overdraft confirmation applies.

Keep the shortfall visible and suspend new allocations until it clears. Actual purchases remain recordable under D407. Recheck all allocation restrictions, including D404, when the gap closes. A later account movement prevents this correction. Deletion has its own restrictions under D324.

### Closing an account or correcting a setup error

**Existing rules (D324, D399).** With the same 10,000 card, 40,000 deposit and 30,000 in Vacation, first establish what happened to the money. Record only missing operations. A real transfer or purchase gives the account history. A confirmed reconciliation also blocks deletion, even when the balances match. Archive a closed account at zero and retain its history.

| What happened to the deposit | Cash after recording the actual activity | Vacation | Free |
| --- | ---: | ---: | ---: |
| All 40,000 moved to the card | 50,000 | 30,000 | 20,000 |
| 20,000 paid for the trip from Vacation and the remaining 20,000 moved to the card | 30,000 | 10,000 | 20,000 |

**Deletion with a shortfall accepted (D406).** If the deposit was added by mistake and is eligible for deletion, preview the result before changing any records. Removing 40,000 would leave 10,000 across all accounts against 30,000 assigned. The projected gap is 20,000. This budget-wide comparison cannot identify a missing transaction or the envelope to change. Explain the amounts and offer to review actual activity. Never infer a transfer, expense or release.

Allow explicit confirmation of deletion despite the gap. Recheck D324 and balances before committing. Remove the erroneous opening and account together. Preserve all assignments, show zero free and keep the current shortfall visible until resolved. Block new allocations while the gap remains. Recording the correction requires no envelope selection. Keep the existing rules for receipt deletion and reconciliation. [Actual purchases](#purchases-during-a-shortfall) remain recordable (D407).

## Returning after inactivity

The MVP retains balances and supports individual reconciliation and manual redistribution. Starting in version 1.0, after 30 days without financial activity, show the duration and require account reconciliation. Recording or confirming a transaction, allocating funds or reconciling balances restarts the timer. Opening the app alone leaves it unchanged.

Confirm each current account balance. Use the existing Balance adjustment entry for differences, with no special return label. Exclude adjustments from income and spending. Preserve opening balances and prior history.

Show the previous balance of every active savings and reserve envelope, including the emergency fund. Require the user to confirm or correct each amount, including zero. Keep confirmed balances. Reset required, everyday and discretionary envelopes to zero. Preserve envelope definitions, goals and earlier movements.

After the reset, subtract confirmed savings and reserve balances from reconciled cash across all accounts. If confirmed amounts exceed actual funds, show the discrepancy and require correction before committing. Apply the reconciliation together and exclude the reset from income and spending.

Ordinary month transitions and voluntary single-account checks do not trigger this reset. Active users can reconcile an individual account at any time. The MVP has no separate voluntary full reset.

Allow bulk marking of missed occurrences as skipped during reconciliation, with no balance effect. Keep actual unpaid commitments outstanding and future recurrence intact.

Mark missing periods as No data and exclude them from averages, forecasts and habit analysis. Label partial periods as Incomplete data. Resume from today without requiring missing entries. Calculate the allowance from current funds and remaining days. Offer a plan for the rest of the month, including an editable copy of a previous plan if the current plan is still unapproved.

## Archiving

**Expense category deletion (D251).** Allow permanent deletion of one unused active or archived category or subcategory after explicit confirmation. Preset origin and cosmetic edits do not count as use. Transaction history or approved plan references require archiving. Block deletion while any active or archived child, draft plan reference, envelope link or scheduled payment reference remains. Recheck ownership and dependencies at deletion time. Never cascade deletion.

**Expense categories (D250).** Archiving a subcategory affects only that child. Before archiving a parent, show the count and names of all active children affected. Resolve active scheduled references across the affected branch first. On confirmation, archive the parent and those children atomically. Preserve account balances, actual spending, transaction history and approved plan history.

Restoring a parent restores only children archived with it. Leave previously archived children archived. Require an active parent before individual child restoration. For any name conflict across the active category list, request a replacement name before restoring the group atomically. Canceling either action leaves all records unchanged.

Allow the user to distribute a positive envelope balance across multiple active envelopes or move it to unallocated funds. Require the destinations to account for the full remaining balance before confirming reallocation and archiving together. Canceling leaves all balances and links unchanged. Reallocation is neither income nor spending. For each active bill, choose an eligible replacement envelope or explicitly leave it unlinked (D442). Moving funds never determines this choice. Preserve schedules and history. Commit these choices with the archive and any balance split.

For the MVP keep only the current schedule assignment (D450). Preserve the series and all prior expenses in their original envelopes. Use the new link for unpaid remainders and future bills. Unlinked bills have no envelope coverage.

Archiving an envelope clears favorites and category defaults and excludes it from new transactions. Preserve the name, style, tags, movements and previous analytics. Restore at zero with the saved appearance and tags. Require a new name if the original is in use. Leave favorites, category defaults and payment links unset.

Allow permanent account deletion only when the opening entry is the sole movement and there are no confirmed reconciliations, including matches (D323, D324). Warn that deletion is irreversible and show any nonzero opening amount that will be removed. Delete the opening and account together. A zero balance alone does not establish that an account is unused. Delete only unused envelopes and categories. Archive items with history or approved plan references. Resolve active scheduled references by changing or canceling them first. Accounts and envelopes must have zero balance before archiving. Transfer remaining account funds, reallocate positive envelope balances to another envelope or unallocated funds, and cover deficits first. Allow cancellation and later restoration of archived items.

In the MVP, transfer the full positive balance before archiving. Version 1.0 adds a transfer within the archive flow. Require settlement of a negative balance. Allow individual replacement of scheduled account references. Version 1.0 adds bulk replacement. Restore at zero with history and settings preserved. Resolve active name conflicts before restoration. Make the restored account the default if it is the only active account, otherwise retain the current default.

Exclude archived categories from new entry and by default from copied plans. Preserve historical reports and all approved plans, including the current one.

Before archiving an income source, require cancellation or reassignment of its future scheduled payouts. Preserve recorded receipts and their historical source. Exclude archived sources from new receipt selection and frequent source shortcuts.

## Manual envelope reallocation

Under D440, apply each incoming amount to the destination deficit first. Any excess becomes its positive balance. Preview coverage, resulting balances, free funds and the budget gap using positive balances only for assigned funds. Keep dedicated coverage available. Never debit cash again or automatically draw from other envelopes.

D449. Preserve confirmed manual splits in envelope history. Correct balances through a new movement subject to current availability and coverage checks. Offer no edit, deletion or automatic reversal of the original split.

For D444, sum signed entries per envelope and apply the proposed split once for preview. Sum the magnitudes of negative balances for the envelope deficit total. Compute free funds and the budget gap from cash and positive balances using the same rules before and after confirmation. Do not persist derived totals.

During a budget gap (D441), allow moves within positive source balances that leave the gap unchanged or reduce it. Released amounts close the gap first. Only the excess becomes free. Show both portions before confirmation and retain the mascot warning while the gap remains. Keep new allocations blocked (D406).

Allow a positive-balance active envelope to fund one or more distinct active destination envelopes or return money to unallocated funds. The user chooses each positive amount, and the sum may equal or be less than the source balance. Reject any total exceeding the current source balance. Preview source balance minus the total and each destination balance plus its assigned amount. Revalidate at confirmation and apply all movements together. Allow an optional comment for the combined movement.

Reallocation preserves actual account balances, income, expenses and approved plans. Recalculate funding gaps, goal progress and the [daily allowance](#daily-allowance) from the projected balances before confirmation, and actual balances afterward. Apply D430 to outstanding amounts before and after the split (D445). Show the positive source balance left after covering bills in the review period, floored at zero. Show the full projected shortfall and due dates for the source and envelopes receiving scheduled commitments. Require explicit confirmation only when an individual shortfall appears or grows. A payment pool receiving only additional funds needs no withdrawal warning. When withdrawing from a savings goal, show its projected progress. Apply the existing protection and deficit-coverage rules.

Block new allocations while any ordinary account has a negative balance. Keep its actual balance visible and allow corrective transfers.

## Transfers between owned accounts

Treat the principal as a single transfer with two linked movements. Debit the source and credit the destination by the same amount. Exclude both movements from income and expenses. A plain transfer leaves all envelope balances unchanged. Only an explicit envelope instruction debits the selected amount from the chosen envelope of any type, including required payments. Credit a destination envelope only if specified. Apply the instruction with the transfer without a second cash debit. The source and destination accounts must be distinct and active. Reject future dates. Store the actual time and optional comment. Require explicit confirmation for an ordinary account overdraft.

D399 removes the distinction between ordinary transfers and transfers crossing a budget boundary. Transferring money to a savings account preserves the budget total, free funds, savings contributions and daily spending pool. No purpose split or shortfall warning is needed for the principal. Check the paying account, any fee and any explicit envelope instruction separately.

Record a fee as part of the transfer without assigning or creating an expense category (D311). Envelope funding in 0.3.0 is independent of categories. Debit the fee from the source account in addition to the principal. Count only the fee as spending. Preview both account balances including the fee, and save, edit or reverse the linked movements and fee together. A transfer across accounts with different headline-inclusion settings can change the displayed total.

Use free funds by default. An explicit fee envelope must cover the fee after reversing the previous instruction. Apply the [transfer](#transfers-between-owned-accounts) principal independently. When switching sources, restore the original contribution and deduct the replacement once. Confirm a net withdrawal from a required envelope.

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

Savings and Envelopes share the same balances and movements. Total saved = sum of active savings envelope balances + sum of active reserve balances. Include the emergency fund once in reserves. Account balances and transfers of already assigned funds between accounts add nothing to the total. For a past month, use closing balances at the end of the selected month and only that month’s activity for the performance summary.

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
- Allow partial coverage and explicit deferral (D101–D102, D407). Show the remaining deficit. Covering 1,000 RUB of a 1,500 deficit leaves the envelope at −500. Only confirmed funding changes assignments. Validate aggregate use of shared sources across all lines. Partial contributions toward an upcoming commitment remain separate from posting a purchase.
- Suggest sources in this order: unallocated funds, discretionary, everyday, savings, reserve and required envelopes. Reveal reserves and required envelopes under additional options with warnings. Respect savings protection settings when available.
- **D419.** For each priority group, take the smaller of the remaining need and the sum of eligible positive balances. Split that amount in proportion to each available balance. Calculate in integer kopecks, round each share down and award remaining kopecks by largest fractional remainder, breaking ties by ascending envelope ID. Exclude the target and archived envelopes. A 3,000 RUB need with same-priority balances of 5,000, 3,000 and 2,000 yields 1,500, 900 and 600. Only confirmed contributions change balances.
- Before drawing on a required envelope, show the resulting shortfall and due date and require explicit confirmation. Maintain the warning until coverage is restored. On each income receipt, propose replenishing underfunded commitments in earliest-due order before other allocations. The user can defer.
- For a payment shortfall, show the amount and due date. Offer a user-confirmed reallocation from eligible savings. If total funds are insufficient, show the remaining shortfall.
- Ordinary savings can be suggested for deficits. Protected savings can be suggested only for required payments. Exclude locked savings from suggestions. The owner can still move funds manually.

### Funding upcoming payments

For several unpaid occurrences linked to the same envelope, attribute its positive balance to their outstanding amounts in ascending due-date order, including overdue occurrences first. For each date, cover at most the combined unpaid amount from the remaining positive balance. For ties, divide insufficient coverage proportionally to unpaid amounts (D422, D430). Its funding shortfall is the outstanding amount minus the attributed funds. This attribution is a calculation of coverage and does not create financial events or duplicate reservations. An unlinked occurrence has no linked envelope reservation. Show the amount to reserve and offer an optional link to an existing envelope.

Allow the user to prepare and confirm funding from multiple sources with the same priority, protection and validation rules as deficit coverage. Allow partial contributions and retain the warning for the remaining shortfall. Funding a commitment moves assigned purposes or unallocated funds and does not record payment or income. It updates the shortfall and allowance immediately after confirmation. A transfer from the eligible allowance pool to cover an already deducted commitment reduces the eligible pool and the unfunded commitment amount equally, so it leaves the allowance unchanged.

Show all dated expected income occurrences before the payment date as optional context, in ascending expected-date order. Calculate current funding shortfalls and the daily allowance from actual funds, independent of income estimates.

## Daily allowance

When required commitments consume or exceed the available pool, show zero available today. Show any remaining payment shortfall separately through Baksik. Count each reservation once.

The shared daily allowance depends on the purpose of money. All owned accounts contribute to the budget (D399). Apply the following defaults to actual balances. A name, target or deadline has no effect on eligibility.

| Source | Included by default | Example |
| --- | --- | --- |
| Everyday (Повседневные) | Yes | Groceries |
| Discretionary (Свободные) | Yes | Cafés |
| Required (Обязательные) | No | Rent |
| Savings (Накопительные) | No | Vacation |
| Reserve (Резервные) | No, even without a target | Unplanned medical care |
| Unallocated money | Yes | Money awaiting assignment |

A discretionary envelope already has an assignment. Unallocated money has none. Count each amount once. Spending reserved money requires the applicable warning.

Choose the calculation horizon at first use and allow changes to the mode and payment dates at any time. Calendar mode counts today through the last day of the month, including leap days. Payday mode counts today through the next selected payout date inclusive, even across months. Recalculate on confirmation using the next eligible date. On a scheduled payout date that has not been confirmed, calculate the allowance through the end of that day using actual funds. From the following day use the next known eligible payout, or month end if none is known, until the missed occurrence is resolved. Both modes use only received funds. Monthly reporting follows the calendar in either mode.

Exclude entire envelopes or specific amounts reserved for planned purchases. Deduct the unfunded portion of each required payment due through the selected horizon, including next month's bills when applicable. Moving money into a required envelope reduces that shortfall by the same amount. Avoid deducting an existing reservation twice. Spending a fully reserved amount consumes its reservation and leaves the daily allowance intact.

1. At the start of the day, add positive everyday and discretionary balances to the [signed remainder](#block-3-funding-calculation-proposal). Deduct additional reservations and the uncovered portion of commitments due in the horizon once. Required, savings and reserve balances are already outside the pool. A negative envelope must never reduce the pool twice.
2. Adjust the opening pool for new funds and net changes in what is set aside. A plain transfer or a move between two included purposes leaves it unchanged. Moving money from the pool to a reserve reduces it. Paying a fully funded bill leaves it unchanged.
3. Divide the adjusted pool, floored at zero, by the remaining day count including today. Subtract today's eligible spending once. Display zero and the excess if exhausted. Recalculate from the remaining balances on the next day.

Example with 10 days left and no other commitments or reservations. Of 50,000 RUB, 20,000 is in Vacation, 10,000 in Rent and 5,000 in a Health reserve with no target. Groceries holds 8,000 and Cafés holds 2,000. The remaining 5,000 is unallocated. The daily pool is 15,000 and the allowance is 1,500. After spending 500 on groceries, 1,000 remains today. Paying a clinic 1,000 from Health reduces cash and the reserve equally. It leaves the same 1,000 available today. A transfer to a savings account without a fee also leaves the figure unchanged.

If a savings or reserve envelope cannot cover a purchase, allow [deferred coverage](#purchases-during-a-shortfall). Moving money from another excluded purpose leaves the pool unchanged. Funding a shortfall from the daily pool reduces that pool once. A later settlement creates no additional spending.

For a required payment already deducted as an unfunded commitment, top-ups reduce the uncovered commitment amount. If 32,000 RUB is reserved against 35,000 due, protect 3,000. Moving 3,000 from unallocated money to the required envelope closes that shortfall with no further effect on the allowance. Paying the funded bill also leaves the allowance unchanged.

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

**Accepted scope (D399).** All own money belongs to one budget. Account type and headline visibility never select money for distribution. A deposit of 30,000 RUB with 20,000 assigned to Vacation and no other activity leaves 10,000 unallocated. A second transfer between owned accounts preserves that split. Only an explicit funding instruction sets additional money aside.

**Calculation for D406–D407.** At a cutoff, sum signed cash balances across all owned accounts, including confirmed overdrafts. Count only positive envelope balances as assignments. The cash debit already reflects any uncovered purchase. A negative envelope cannot increase free funds. Omit plans, targets, unused credit and borrowed funds. Let `R = cash − assignments`. Derive `free = max(R, 0)` and `uncovered = max(−R, 0)`. Check `cash + uncovered = assignments + free`. Verify both journals independently. Never post a balancing movement.

A transfer cannot create an uncovered amount through its principal. Apply the same calculation at upgrade, including before the first assignment (D399, D404, D406–D407). With −100 RUB in total and no assignments, preserve the cash balance and show zero free and 100 uncovered. With accounts at −100 and 5,100 RUB and no assignments, show 5,000 free and zero uncovered. The overdrawn ordinary account still blocks new allocations (D386). The [daily allowance](#daily-allowance) uses the money available for everyday spending.

**Applying D399 and D404.** Start with −100 RUB on a card, zero in cash and no assignments. Distinguish the amount received from an observed balance. Show the projected account balance and free funds before saving.

| What happened | Account result | Proposed budget result |
| --- | --- | --- |
| The card received 150 RUB of income. | The card now holds 50. Record the full 150 as income once. | 50 free. The same credit clears the overdraft without a separate payment. |
| The owner received 150 RUB of income in cash. | Cash now holds 150. The card stays at −100. | 50 free. New allocations remain blocked under D386. The receipt alone gives no reason to assume a transfer. |
| The bank shows a final card balance of 150 RUB. | [Reconcile](#voluntary-reconciliation) the 250 difference. Record missing operations or confirm an adjustment for the remaining difference. | With cash unchanged and no assignments, 150 free. An adjustment contributes no income. |

**Account warning accepted (D404).** Trigger the [warning](UI_UX.md#transaction-entry) when an operation creates or increases an overdraft on any ordinary account today, even if the budget total stays positive. Offer to record missing income or change the paying account. Recheck the draft and require explicit overdraft confirmation if still applicable. Offer [voluntary reconciliation](#voluntary-reconciliation) after posting if the balance remains negative. Keep the signed balance in the budget. Pause new allocations until the last ordinary overdraft clears, then lift that restriction automatically (D386). Never repeat the warning or suggest repayment just because income arrived elsewhere.

**Scope of the warning.** An eligible [opening correction](#opening-balance-corrections) or deletion may leave a visible gap (D406, D410). Keep the separate rules for [income corrections and receipt deletion](#history-and-corrections), [purchase coverage](#purchases-during-a-shortfall) and [reconciliation](#voluntary-reconciliation). A shortfall warning alone never authorizes a withdrawal from an envelope.

### Start of free-funds history

**Accepted (D403).** For an existing budget, free-funds history starts at the instant the new rules take effect. Use the actual balances and assignments at that point. Earlier account balances, income, spending, transfers and recorded envelope entries remain available. Leave earlier free funds unavailable, even for the part of the transition day before the switch. Zero is a valid result from the switch onward.

A [correction to an older purchase](#historical-purchases-after-the-transition) still changes any later balances it affects. Recalculate free funds only for points at or after the switch. Keep the start of history fixed. The switch itself creates no cash movement or envelope entry.

## Standalone reallocation

The owner can reassign available money between active envelopes at any time. Record equal and opposite envelope entries together, without account movements, income or spending. A later expense counts once under the purpose selected for that expense. Cancelling the purchase leaves an already confirmed reallocation intact.

### Inline first purchase (D390)

For a new empty envelope created in a purchase draft, use free funds equal to the expense when sufficient and permitted. Recheck availability before the cash debit. Record the linked assignment and spending as separate changes with one account debit. Count only the purchase in spending, with no income or savings contribution. Keep standalone reallocations independent. This replaces the earlier default for that specific first-use path. Do not silently fund a shortfall or bypass the negative-account rule.

## Purchase coverage (D393)

**Stage 3.5 (D399, D407).** D393 originally required full coverage using a subset of accounts. The [current calculation](../envelopes/funding.py) includes every owned account. Confirm any proposed top-up from free funds for an existing envelope. A new inline envelope starts at zero and follows D390 when sufficient free funds are available. Never use a purchase to bypass an allocation block.

Deleting a funded purchase restores the original split. Reduce its linked allocation first on a decrease. For an increase, use remaining envelope funds before increasing the linked allocation. Independent allocations survive. Historical mappings never generate financial entries.

**Accepted for block 4 (D418).** Return the smaller of the purchase reduction and its remaining linked funding. Propose refunds in reverse order of the confirmed contributions, using the original order even if envelope types or balances have since changed. Allow the owner to edit the split across original sources. Each amount must be nonnegative and cannot exceed that source's outstanding contribution. Require the exact return total before confirmation. Reduce the remaining contributions accordingly. Return any further reduction to the purchase envelope. Independent coverage follows D409.

### Purchases during a shortfall

**Accepted (D407).** Record an actual purchase even when the envelope is empty, already negative or larger than the cash backing it. A zero envelope can use an eligible top-up from free funds in the purchase form. With 2,000 RUB free and zero in Groceries, confirm a 1,500 top-up and record the 1,500 expense together. Groceries ends at zero with 500 free. No prior distribution is needed.

Offer “Покрыть сейчас” and “Записать и покрыть позже” when the purchase exceeds its envelope balance. Preview the resulting balance and budget-wide shortfall. On deferral, debit the paying account and the selected envelope once. Show the negative envelope and offer coverage at the next distribution. Never take money from another envelope automatically. Keep D404 overdraft confirmation separate. An existing deficit does not have to be settled to record the next purchase.

Start each purchase below from the same D406 example. The account holds 10,000 RUB, Vacation holds 30,000 and Groceries holds zero. Nothing is free.

| Separate scenarios | Cash | Vacation | Groceries | Budget shortfall |
| --- | ---: | ---: | ---: | ---: |
| Before the purchase | 10,000 | 30,000 | 0 | 20,000 |
| Spend 1,500 from Vacation | 8,500 | 28,500 | 0 | 20,000 |
| Spend 1,500 from empty Groceries and defer coverage | 8,500 | 30,000 | −1,500 | 21,500 |
| After the Groceries purchase, explicitly move 1,500 from Vacation to cover it | 8,500 | 28,500 | 0 | 20,000 |

Use the [positive assignments calculation](#block-3-funding-calculation-proposal). Never add the envelope deficit to the resulting budget gap a second time. A later transfer between envelopes to settle the deficit changes neither cash nor spending. Distinguish such coverage from a new allocation during a D406 block. A receipt can reduce the budget gap without selecting a particular envelope.

### Reducing a purchase after separate coverage

**Accepted (D409).** Continue the Groceries example above. The owner corrects the deferred purchase from 1,500 to 1,000 RUB after covering it separately. Keep the 1,500 move from Vacation intact. Reducing the original debit raises cash from 8,500 to 9,000. Groceries now holds 500, Vacation still holds 28,500 and the budget gap remains 20,000. The owner sees one 1,000 expense. No extra income, refund, transfer or free funds arise.

Preserve the independent coverage even if it matches the original purchase amount. Only a [top-up linked at purchase entry](#purchase-coverage-d393) is reduced automatically under D393.

### Historical purchases after the transition

**D402.** Preserve the original accounting treatment of purchases that only classified spending. This includes earlier category-only purchases and purchases with `outside_budget` set. Editing their amount, account, date, purpose or comment leaves envelope balances unchanged. Reverse the original cash effect and apply the replacement once, updating the affected spending periods and free funds. Deletion reverses the last saved debit. Record the full change under [D400–D401](DATABASE.md#transaction-revision-history).

For example, an excluded account once held 31,500 RUB. A 1,500 purchase marked Groceries left 30,000 without using envelope money. After D399, with no other accounts or assignments, 30,000 is free. If the owner sets aside 20,000 in Vacation, 10,000 is free. Correcting the purchase to 1,200 raises cash to 30,300 and free funds to 10,300. Deleting that corrected purchase returns 1,200. Cash is then 31,500 and free funds are 11,500. Vacation still holds 20,000 throughout the correction and deletion.

A new purchase entered after the transition uses D407 even when dated before the transition. A previously funded purchase keeps its actual funding links. Changing the paying account alone never determines whether an envelope was used.
