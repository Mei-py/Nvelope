# Verification scenarios

Write tests alongside features at each [milestone](ROADMAP.md). At 0.1.0 verify that two users cannot access each other's financial records. At 0.8.0 verify the entire [personal MVP](PRD.md) workflow through the start of the next month, including carryover and reconciliation. Test tooling and commands are pending implementation.

The examples below span multiple releases.

## Allocation review

- At the default threshold, record 999 RUB and then 1,000 RUB. Only the latter triggers the prompt. Defer and verify both receipts remain available.
- On April 1 in calendar mode, start with 3,000 RUB unallocated, 1,000 RUB in utilities, 5,000 RUB in groceries and 2,000 RUB in transport. Receive 100,000 RUB. With 40,000 RUB still due for required payments this month and no other activity, verify 103,000 RUB is available for allocation. Draft 40,000 RUB to required payments, 23,000 RUB to everyday spending, 7,000 RUB to discretionary spending and 33,000 RUB to savings. Expect zero unallocated after confirmation. The whole-ruble daily preview stays at 2,333 RUB after required funding and falls to 1,233 RUB after savings.
- Repeat with a 30,000 RUB receipt and the mortgage due first. Fill 33,000 RUB toward the mortgage and show remaining gaps of 2,000 RUB for the mortgage, 4,000 RUB for utilities and 1,000 RUB for internet. No funds move before confirmation.
- From the full 103,000 RUB draft, increase the savings entry from 33,000 to 40,000 RUB. Verify a negative 7,000 RUB remainder, berry warning and disabled review. Reduce the entry to restore review. Actual balances, cash and monthly plan remain unchanged throughout the draft.
- Set a group entry manually, including an explicit zero, and fill the group. Verify both kinds of manual entry survive. Explicit overwrite updates them. Clearing an entry makes it eligible for the next fill. Cancel a reset-all confirmation and verify entries survive.
- Leave an incomplete draft, change underlying unallocated funds and resume. Verify refreshed projections and a choice to resume or restart. Revalidate availability at confirmation. Verify a pinned summary matches the live totals when scrolling and the final review groups the amounts correctly.

## Manual envelope reallocation

- Start with 8,000 RUB in groceries, 1,000 RUB in health and 40,000 RUB in a savings goal. Move 3,000 RUB to health and 2,000 RUB to savings. Verify projected and confirmed balances of 3,000, 4,000 and 42,000 RUB respectively. With 10 days in the allowance horizon, moving 2,000 RUB outside the eligible pool reduces today's allowance by 200 RUB. Verify that actual spending and the approved plan are unchanged.
- Select several destinations and use the whole remaining amount for the final one. Attempt to exceed the source balance and verify berry validation and disabled confirmation. Cancel and verify no movements. Interrupt a combined confirmation and verify atomicity.
- Move 3,000 RUB from an envelope reserved for a fully funded 35,000 RUB mortgage payment due in five days. Verify the projected shortfall and due date before confirmation, and keep the shortfall warning until replenished. Verify reduced goal progress when withdrawing savings, and retain an optional comment with the grouped movement.
- Verify the shortfall acknowledgement starts unchecked and confirmation remains disabled until selected. Compare field order and placement in both themes and verify the total and buttons stay visible while scrolling many destination rows.

## Envelope deficit coverage

- Record a 3,000 RUB expense from Entertainment with an opening envelope balance of 1,000 RUB and 6,000 RUB unallocated. Verify the prompt shows a 2,000 RUB deficit. Fill and edit the suggested amounts. Confirm 2,000 RUB from unallocated funds and verify Entertainment is zero and unallocated funds are 4,000 RUB. Expense and account debit are recorded once.
- Cover 1,500 RUB instead and verify Entertainment is −500 RUB, unallocated funds are 4,500 RUB and the remaining deficit warning persists. Open it from Baksik and then envelope details. Confirm another 500 RUB and verify the warning clears without a second expense.
- Split one expense across two underfunded envelopes and verify separate blocks within a shared modal. If both blocks request funds from the same source, reject the total beyond its current balance. A failed save rolls back all linked movements and the expense.
- Verify the primary button reads “Сохранить” for both full and partial coverage. Expand “Другие источники” and inspect savings, reserve and required envelopes with their applicable warnings. Close the modal during expense creation and verify the expense remains an editable draft with all entered values and no posted movements.

## Upcoming payment funding

- With a mortgage due in five days for 35,000 RUB and 32,000 RUB attributed from its linked envelope, show a 3,000 RUB gap. If that gap is already deducted from today's allowance, confirm a 3,000 RUB contribution from unallocated funds. Verify the gap is zero, the allowance is unchanged and the payment is still awaiting confirmation.
- Instead contribute 2,000 RUB and verify the remaining gap of 1,000 RUB and persistent warning. Add an expected income date and amount before the due date and verify these appear as context without increasing the amount available or reducing the current gap.
- Add several dated expected receipts before the payment date and verify their compact chronological list. Remove the estimates and verify the information area is omitted. Pass the due date by two days and verify the red overdue label with the elapsed day count.
- Link two unpaid occurrences for 10,000 and 15,000 RUB due on successive days to one envelope with 12,000 RUB. Verify that 10,000 RUB is attributed to the first and 2,000 RUB to the second, leaving a 13,000 RUB gap. A shared envelope balance is attributed only once. An unlinked payment offers an optional link and shows its amount to reserve.

## Daily allowance edge cases

- With a 1,500 RUB daily allowance, spend 3,000 RUB from a savings envelope holding 1,000 RUB. Verify provisional eligible spending of 2,000 RUB and today's excess of 500 RUB. Cover the deficit from another allowance-excluded envelope on the same day and verify the provisional eligible spending is removed. Coverage from eligible funds must clear the deficit without subtracting the expense twice.
- Confirm a required 35,000 RUB payment with 32,000 RUB already attributed from a required envelope and its 3,000 RUB gap already deducted from the allowance. Verify the resulting 3,000 RUB excluded-envelope deficit replaces the previous deduction with zero additional charge to the allowance. Cover the deficit and confirm it is accounted for once.
- With two completed recorded days, verify insufficient forecast data. Add a third completed day, including a zero-spending day, and verify the average uses all three. Later use a rolling seven-day window and omit an incomplete current day from the average, while today's actual spending updates the remaining balance.
- On the expected payout date, delay the receipt past midnight. Verify the calculation uses actual funds through that day, then advances the horizon to the next known eligible payout. In the absence of another eligible payout use month end.

## Accounts overview

- With 205,000 RUB in headline-included accounts, of which 165,000 RUB is allocation eligible, verify the overview shows these two independently calculated totals. Switch an account's visual balance visibility and verify neither total nor envelope allocations change.
- Switch cards and table and revisit Accounts. Verify the selected display mode persists, all active accounts appear exactly once grouped by type, and group counts and totals agree with their accounts. Verify the default and budget-excluded indicators and that account forms and overview omit favorite controls and card-number digits. Open account details to inspect the requested historical date without changing the current overview balance.
- Visit Accounts for the first time and verify cards are selected. Collapse a group, revisit and verify all nonempty groups are expanded and empty groups are absent. Verify the archive link and count, including zero. Activate global concealment and verify headline, group and individual amounts are hidden in both display modes without changing their calculated values.

## Account creation and editing

- Create an ordinary account with a 10,000 RUB opening balance dated before today, manual icon and color, and both inclusion switches enabled. Verify the dated opening event increases eligible funds by 10,000 RUB and does not increase income. Defer allocation and verify the opening event remains recorded.
- Create a savings account with an opening balance of 40,000 RUB. Verify headline funds increase by 40,000 RUB while budget funds do not increase with default settings. Verify its preview carries the outside-budget label and the budget switch initially displays off.
- Reject a duplicate active account name, offer previous bank names in the optional bank field, and omit the bank field for cash accounts. Change the default account and verify the previous designation clears. Edit account details and confirm the current balance remains read-only in the preview with a separate reconciliation action.
- Create a savings account and explicitly enable budget inclusion. Verify that only actual eligible funds become available for allocation. Test a future opening date and missing required icon or color, and verify creation remains disabled. Verify the duplicate-name error appears below the field and the default account remains defined whenever active accounts exist.
- Create the first account and verify it becomes the default. Deselect or archive the default when another active account exists and verify a replacement is required. With no active accounts, verify the next created account becomes default.
- Transfer 10,000 RUB from an eligible account to an unlinked excluded savings account with only 6,000 RUB unallocated. Verify the user must select envelopes to release the remaining 4,000 RUB, and the account and purpose movements commit together. Reverse the direction of a new 10,000 RUB transfer and verify it becomes unallocated. Both transfers leave income and spending totals unchanged.
- Link two existing savings envelopes with balances of 20,000 and 10,000 RUB to a savings account holding 30,000 RUB. Verify their sum matches the account. Change the observed account balance to 32,000 RUB in a separate reconciliation and verify a difference of 2,000 RUB, without any automatic adjustment of the linked envelope balances from the comparison itself.
- Start with 100,000 RUB in an eligible debit account, with 20,000 RUB assigned to Vacation and 10,000 RUB assigned to Laptop. Transfer the already assigned 30,000 RUB to an excluded savings account. Verify debit 70,000 RUB, savings account 30,000 RUB, headline 100,000 RUB, budget-eligible accounts 70,000 RUB, unchanged envelope balances, unchanged previously recorded contributions and unchanged daily allowance. Verify the savings funds held outside the budget are included once in the conservation check.
- Return 10,000 RUB of the previously assigned savings to the debit account using the existing-savings mode. Verify debit 80,000 RUB, savings account 20,000 RUB, unchanged envelope balances and ordinary unallocated funds, and a 10,000 RUB reduction in the recorded amount of savings held outside the budget.
- Create an excluded savings account holding 100,000 RUB in opening funds. Optionally assign 40,000 RUB to Vacation and 30,000 RUB to Laptop. Verify 70,000 RUB of funded savings is recorded outside the budget, 30,000 RUB remains unassigned outside it, and headline balance, budget-eligible funds and ordinary unallocated funds do not change during the assignment. Reject amounts beyond the available actual balance.
- Treat the pre-existing assigned opening funds as starting goal balances and verify current-month contribution actuals remain unchanged. Record 2,000 RUB interest on an excluded savings account and verify income rises by 2,000 RUB without increasing ordinary unallocated funds.
- Record a 20,000 RUB flight expense paid from a budget-excluded account using assigned Vacation savings. Verify both actual account and envelope balances decrease once, category spending rises once, and the allowance stays unchanged. Record spending from unassigned outside-budget funds and verify no envelope or ordinary unallocated balance changes. Reject any expense line without a category.
- Enable budget inclusion on an excluded account containing 100,000 RUB, of which 70,000 RUB is already assigned to savings. Verify existing goal balances are preserved, the recorded outside-budget savings portion is released, and ordinary unallocated funds rise by 30,000 RUB. Disable inclusion with a confirmed purpose preview and verify allocations and actual balances remain consistent. Change account type and verify the user's inclusion switches are preserved. Transfer assigned savings between two excluded accounts and verify the recorded savings portion moves with the money without changing goal balances.

## Transfer entry

- Open from the general actions and account details. Verify the default or originating sender is selected, the recipient must be distinct, and the swap action updates account selections and projections. Record a current or past date and reject a future date.
- With 45,000 RUB in the source and 8,000 RUB in the destination, transfer 10,000 RUB and record a 100 RUB fee under a chosen category and funding source. Verify the projected and confirmed balances of 34,900 RUB and 18,000 RUB respectively, and that only the 100 RUB fee is counted as spending. Canceling leaves all balances unchanged.
- For a transfer across budget-eligibility settings, verify the appropriate purpose options appear and their projected effects follow the previously approved rules. Verify an attempted overdraft shows a warning and requires explicit confirmation that the transfer already occurred.
- Verify the applicable transfer purpose starts unselected and blocks confirmation until selected. Record a 10,000 RUB mixed transfer into an excluded savings account with 6,000 RUB of previously allocated savings and 4,000 RUB of ordinary funds. Verify the source and destination account principal changes are 10,000 RUB each, assigned savings are preserved, ordinary budget funds decrease by 4,000 RUB independently of the already assigned portion, and history contains a single transfer event. Reject purpose amounts that do not sum to the principal. Check the fee category suggests its configured default envelope and accepts an override.
- When saving an expense without a category, display the category error and block the save. When explicitly spending unassigned funds outside the budget, display the separate informational warning and preserve envelope balances.

## Envelope creation and editing

- Compare the type-change preview with today's available amount after confirmation. Canceling must leave the amount unchanged.
- Archive a 2,500 RUB envelope by assigning 1,500 RUB to groceries and 1,000 RUB to savings. Reject an incomplete split. Check cancellation preserves links and balances. After confirmation verify zero source balance, both destinations credited exactly once and unchanged cash, income and expenses.
- Check the empty archive entry, search and filtered history with transaction details. Restore a free name without a rename prompt. Cancel deletion of an unused envelope and verify it remains active.

- Rename an envelope and check that old transactions display its current name while their original amounts and classifications remain unchanged.
- Convert an everyday envelope holding 15,000 RUB to savings with a 100,000 RUB target. Verify 15% in text and bar length, unchanged cash and no new movement. Check the revised allowance. Reverse the type and verify goal history survives.
- Block conversion with a deficit. Test reassignment, unlinking and cancellation for incompatible scheduled payments. Preserve the schedules in every case.
- Verify archive clears category and favorite links. Restore with a name conflict and check that the new unique name, zero balance, retained tags and prior history coexist without restoring old links. Hide deletion for envelopes with movements or approved plan references.

- Select a whole parent, add a child and verify inheritance. Exclude one child and verify that it stays excluded after saving. Decline a conflicting reassignment and verify the original default.
- Select monthly payments of 1,800, 700 and 2,500 RUB plus a one-time payment. Expect a monthly total of 5,000 RUB and a separate one-time entry. Confirm that a split at posting does not create multiple defaults.
- Create a payment from an envelope draft. Verify retained inputs and preselection. Cancel the envelope and test both keeping the new payment unlinked and discarding it. Existing payments must remain intact.

- Check for 40 palette choices, no custom color entry and no automatic selections. Verify disabled actions explain missing fields. Save two distinct names with the same icon and color. Compare preview and overview icon dimensions, gradient and pictogram in each theme.
- Cancel initial funding. Verify the envelope still exists at zero. Link multiple existing and new scheduled payments to each eligible type. Check that no allocation or expense is posted.

- Start from a group. Verify only the type is preselected. Require both visual choices and preview changes in both themes. Reject duplicate active names within the budget.
- Create with funding and stop before confirming allocation. Verify zero balance and unchanged cash, available funds and monthly plan.
- Decline a category reassignment and verify the previous default remains. Confirm a reassignment and override the suggestion on a single expense line.
- Change an envelope type after recording spending. Verify earlier reports and movements remain unchanged and later activity follows the new rules.

## Modal dismissal

Test the close button, backdrop click and Escape separately. Each closes an unchanged dialog immediately. With pending edits, canceling the confirmation keeps the values intact. Confirming discard closes the dialog without saving.

| Scenario | Expected result |
| --- | --- |
| Plan income of 100,000 RUB before receipt | Allocatable funds stay unchanged. |
| Set a monthly estimate with no payout dates | Create no daily occurrences or reminders. Allow budgeting from opening balances. |
| Enter 2,000 and 3,000 RUB separately or as a single daily total for the same source | Both alternatives yield 5,000 RUB for the source and day. |
| Enter April 30 earnings on May 1 with an April 30 receipt date | Attribute income to April once. Apply the completed-period warning if applicable. |
| Edit a plan 47 hours after approval | The edit succeeds. Further edits at 48 hours are blocked. |
| Configure one salary on the 31st without an advance | February uses the 28th or 29th. March returns to the 31st. |
| Calculate April 25 through May 5 with 22,000 RUB available and 11,000 RUB in unfunded bills by May 5 | The 11-day allowance is 1,000 RUB per day. |
| Confirm 70,000 RUB against 100,000 RUB expected and schedule the remainder | Only 70,000 RUB increases the balance. The remaining expectation is 30,000 RUB. |
| Match an April 12 receipt to April 15 | Record income once on April 12. Advance the horizon and preserve the original schedule. |
| Plan 20,000, allocate 15,000 and spend 12,000 RUB on groceries | Envelope has 3,000 RUB. Monthly spending variance is 8,000 RUB. |
| Plan 20,000 RUB for groceries, spend 3,000 RUB and have 5,000 RUB left in the envelope | Suggest 12,000 RUB. Leave actual allocations under user control. |
| Link three categories totaling 28,000 RUB to Food, pay 2,000 RUB for a café visit from Travel and keep 5,000 RUB in Food | Debit Travel once. Suggest 21,000 RUB for Food. |
| Leave a planned category unlinked and an envelope without a monthly plan | Include the category in planned spending. Show a dash for the envelope suggestion and allow manual funding. |
| Start with 80,000 RUB saved, plan a 15,000 RUB contribution and deposit 5,000 RUB this month | Suggest 10,000 RUB more. Cap the suggestion at zero once the target is met or exceeded. |
| Close the month with 1,000 RUB left after paying a utility bill | The next month opens with 1,000 RUB in the same envelope. Unallocated funds stay unchanged. |
| Schedule an unexpected appointment after approval and confirm later | Keep the approved plan intact. Count the expense once upon confirmation and include it in unplanned spending. |
| Reserve 20,000 RUB for a coat from 60,000 RUB with 20 days left | Allowance is 2,000 RUB before and after the reserved purchase. |
| Open with 60,000 RUB over 20 days, spend 1,000 RUB and add 40,000 eligible RUB | Today's allowance becomes 5,000 RUB with 4,000 RUB left. |
| Receive 100,000 RUB with 60,000 RUB of unfunded bills and no other funds | Eligible funds equal 40,000 RUB both before and after funding the bills. |
| Divide 1,000 RUB over three days | Show 333 RUB on Home and 333.33 RUB in details. After two days spending 333.33 RUB each, 333.34 RUB remains. |
| Plan 20,000 RUB and spend 25,000 RUB after adding 5,000 RUB to the envelope | The report retains the original plan and shows a 5,000 RUB overrun. |
| Cover a deficit using two sources and interrupt the second movement | Roll back the combined save. A successful retry posts one expense and both funding movements once. |
| Defer a 2,000 RUB deficit with 5,000 RUB unallocated and no other envelopes | Eligible accounts total 3,000 RUB. Block final review until covered and allow next-month entry. |
| Use 2,000 RUB reserved for a bill after confirmation | Warn until replenished. Suggest restoring the missing 2,000 RUB on the next sufficient receipt. |
| Spend 3,000 RUB with 1,000 RUB in entertainment and 5,000 RUB unallocated | Immediately offer to cover 2,000 RUB. After confirmation from unallocated money, entertainment holds zero, unallocated funds hold 3,000 RUB and spending totals 3,000 RUB. |
| Defer April review with a May plan already prepared | May transactions are available and the existing plan is preserved. |
| Copy a plan with a scheduled monthly bill | Include the occurrence once and exclude actuals and unchecked one-time expenses. |
| Pay an April 30 bill on May 2 | Keep its funds reserved until payment. Mark April's occurrence paid late, count one May expense and keep the May occurrence separate. |
| Confirm a backdated purchase after review | Recalculate affected historical balances and retain manual reallocations. |
| Pay for groceries from two accounts | Both purchases reduce the shared grocery envelope once each. |
| Open an eligible account with 85,000 RUB | 85,000 RUB becomes allocatable. Period income stays unchanged. |
| Spend 1,000 RUB from an ordinary account holding 500 RUB | Require confirmation before recording the negative balance. |
| Reconcile 15,350 RUB against 14,850 RUB | Record a separate −500 RUB adjustment if confirmed. |
| Transfer 10,000 RUB between two included accounts | Income, expenses, envelope balances and total funds stay unchanged. |
| Add a 100 RUB fee to that transfer | Source falls by 10,100 RUB, destination rises by 10,000 RUB. Expense and envelope debit are each 100 RUB. |
| Delete the transfer with its fee | Restore both account balances and the fee envelope. Remove the fee from expenses. |
| Link goals worth 200,000 RUB to a savings account holding 180,000 RUB | Show a 20,000 RUB gap. Count the account once in the total if included. |
| Record a mortgage commitment | The outstanding mortgage principal leaves the displayed account total unchanged. |
| Allocate 5,000 RUB from unallocated money to everyday spending | Total cash and the eligible daily pool stay unchanged. |
| Spend 2,000 RUB from an envelope holding 500 RUB | Balance becomes −1,500 RUB. Offer to cover the deficit. |
| Receive 143,000 RUB with 85,000 RUB planned expenses | Receipt-based savings capacity is 58,000 RUB before contributions and overruns. |
| Spend 2,000 RUB against a daily allowance of 1,500 RUB | Show −500 RUB today. Recalculate tomorrow from remaining funds and days. |
| Spend above the daily allowance on three days in seven | Show a trend warning under default settings. |
| Cover an upcoming bill from savings | Exclude locked savings. Move money only after confirmation. |
| Fund a goal and then purchase from it | Only the purchase contributes to spending. |
| Split 5,000 RUB into 3,000 for groceries, 1,200 for home and 800 from unallocated funds for pets | One history entry and one 5,000 RUB debit. Category totals sum to 5,000 RUB. Each funding source falls by its share. |
| Select a category without children | Hide the subcategory selector and clear any previous subcategory. |
| Refund 4,000 RUB in February against a 10,000 RUB January purchase | January spending stays at 10,000 RUB. February shows a 4,000 RUB refund. Net spending across both months is 6,000 RUB. |
| A one-time or recurring payment becomes due | Notify the user. Balances stay unchanged until confirmation. Repeated confirmation posts only once. |
| Delete a split expense and restore it within 30 days | Reverse and reinstate the account debit and every line exactly once. |
| Filter a 5,000 RUB expense with 3,000 RUB of groceries by groceries | Both the row and filtered total show only 3,000 RUB. |
| Reallocate money from a tagged goal | Tagged spending stays unchanged. |
| Remove a suggested tag before saving an expense | The expense stays outside the tag report. |
| Tag only the 2,000 RUB trip line in a 5,000 RUB purchase | Trip spending increases by 2,000 RUB. The account debit remains 5,000 RUB. |
| Compare 25,000 RUB in groceries out of 100,000 RUB spent with 20,000 RUB in groceries last month | Show a 25% share, +5,000 RUB change and +25% change. |
| Contribute 35,000 RUB and withdraw 5,000 RUB on income of 150,000 RUB | Net growth is 30,000 RUB and the savings rate is 20%. |

See [financial rules](BUSINESS_LOGIC.md) for calculation details.
| Carry 5,000 RUB into May, add 15,000 RUB and record a missed April purchase of 2,000 RUB | May opens at 3,000 RUB. The contribution remains 15,000 RUB and the balance becomes 18,000 RUB. The 20,000 RUB plan stays fixed. |
| Delete a 3,000 RUB expense funded by 1,000 RUB in entertainment and 2,000 RUB of linked coverage from groceries | Restore 3,000 RUB to the account, 1,000 RUB to entertainment and 2,000 RUB to groceries. |
| Reduce a paycheck by 10,000 RUB with 4,000 RUB unallocated | Ask the user to release the remaining 6,000 RUB from envelopes. |
| Archive an envelope with a deficit or active scheduled payment | Require coverage and resolution of scheduled references before archiving. Preserve history. |
| Archive a category in an approved plan | Keep the approved plan intact and omit the category by default when copying. |
| Correct the opening balance versus entering a current adjustment | Only the opening correction changes historical balances before today. |
| Save 160,000 RUB toward 150,000 RUB | Show 106.7% and 10,000 RUB surplus. Ask about completion when funds are used. |
| Retry after losing the response to a committed transfer | Return the existing result. A separate intentional submission can still succeed. |
| Interrupt a transfer after the first debit | Roll back all linked changes. |
| Spend 3,000 RUB from 5,000 RUB on one device, then attempt 4,000 RUB on another | Show the updated 2,000 RUB balance and a 2,000 RUB shortfall. |
| Open the app without financial activity for 30 days | Require reconciliation at the threshold. Viewing the app alone does not reset the timer. |
| Reconcile 235,000 RUB to 222,000 RUB after a break. Confirm 50,000 RUB in one savings envelope and correct the emergency reserve to 70,000 RUB | Preserve 120,000 RUB in savings and reserves, reset other envelopes and leave 102,000 RUB unallocated. Exclude the 13,000 RUB adjustment from spending. |
| Confirm combined savings and reserves above the reconciled eligible account total | Show the difference and require correction before applying any reset. |
| Reconcile one account during active use | Use the standard balance adjustment label without resetting other allocations. |
| Skip missed occurrences and keep one unpaid bill | Preserve the unpaid bill and future schedule. Skipping adds no cash movements. |
| Resume mid-month after missing two months | Mark the gap as missing, exclude it from averages and label the partial month incomplete. |
| Delete a 5,000 RUB receipt with exactly 5,000 RUB unallocated and 5,000 RUB in its account | Both balances reach zero. Actual income falls by 5,000 RUB. |
| Attempt the same deletion with either balance alone below 5,000 RUB | Block deletion in both cases. Preserve all balances and allow amount correction. |
