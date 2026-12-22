# User stories and acceptance criteria

These scenarios describe intended behavior. The [financial rules](BUSINESS_LOGIC.md) define calculations.

## Home · Review recent activity

I can see the five latest transactions on Home, or all available entries if there are fewer than five. Each row shows only the category and amount. I can select “Все операции” to review dates and other details in the full history.

## Home · Customize favorites and savings

I can use the gear beside each section to choose three to six favorite envelopes and up to three savings goals. I can replace or remove a favorite and reorder items by dragging only while editing that group.

With five favorites, I see one neutral envelope with a plus and no visible label. Selecting the plus lets me search by name among envelopes outside my favorites or choose “Создать конверт”. Opening a filled envelope shows its balance, linked transactions and shortcuts to add funds, redistribute money or record an expense in a centered dialog over Home.

With two selected goals, I see both and “Добавить цель” without a third empty card.

## Home · Track goals and upcoming payments

I can choose up to three savings goals for Home and open “Все накопления” to see all goals. I see the next five payments in due-date order, or all upcoming payments if fewer are scheduled. I can open “Все платежи” for the full list. A funding shortfall warning appears directly above upcoming payments when applicable.

## Envelopes · Find and compare balances

On my first visit I see cards grouped by type. I can collapse a group and still see its count and balance. I can compare the share of my monthly plan spent with my current envelope balance. I see the combined amount set aside in the banner and can select savings or reserves separately in the sidebar. If I switch to the list and return later, the list opens again with the same favorites.

I can create an envelope from a group with its type preselected. I choose both the icon and palette color myself and see a live preview. I can add categories, tags, a description and a favorite flag. I can leave the balance at zero or continue to allocation without changing my plan.

I can reuse the same icon and color on two envelopes. The rectangular icon I see before saving matches the one on the overview. If I cancel initial funding, my new envelope remains at zero.

I can link electricity, water and heating to one utilities envelope. I can also schedule a new payment while choosing links. Linking alone records no expense.

I can select a whole category and exclude individual children. When I fully link a category, new children inherit its envelope. I can see previous assignments before confirming changes.

I can see the monthly total separately from one-time payments. A newly created payment is selected when I return to my draft. If I abandon the envelope, I choose whether to keep the new payment. I can confirm a new default or split the actual expense at posting.

I am warned before a category switches its default envelope. I can review the impact of a type change and keep my earlier reports intact.

I can switch groups without scrolling back up. When I switch between cards and list, my current group, search, filters and sorting stay in place. Cards have consistent dimensions across groups, including those with warnings or goal progress.

I can read the entire balance even when a warning applies. I can hover over a truncated name or open the envelope to read it in full. I can hover over or tap a compact warning icon to read its explanation.

When an envelope is both over plan and negative, its card highlights the deficit and its details show both conditions. When there are no warnings, I can see a brief tip about my budget. I can disable tips while keeping Baksik and important financial warnings visible.

When I return, groups I collapsed stay collapsed. In edit mode I can drag groups and reorder envelopes within their groups. I still see active envelopes with zero balances. If I try to add a seventh favorite, I can choose one of the six to replace or cancel without changing my favorites.

I can collapse or expand all five groups at once, use tags to group envelopes across types and create an envelope from an empty group showing a zero total. I see my balance and spending even without a plan. With a plan, I also see the planned amount and percentage spent.

When one envelope is negative and another needs funding for an upcoming payment, Baksik shows the negative balance first. The payment shortfall appears after eight seconds. I can hover to pause or switch manually. With one warning I see no carousel controls.

From Envelopes, I can open a centered dialog to edit or archive an envelope and review its full movement history.

I can search by name, filter by type, tags, favorites and balance status, and sort by name, balance or custom order. I can review the summary and start creating an envelope, allocating funds or moving money between envelopes.

## US-01 · Plan ahead

I want to plan next month before receiving my salary. I can copy a prior period or use a template, carry recurring commitments into the plan, schedule large expenses and set monthly savings contributions. My original plan remains fixed so I can see overruns after moving money between envelopes.

I can approve a draft, correct input errors briefly and schedule a new doctor visit later. When I confirm payment, I see the unexpected expense alongside the approved plan.

## US-02 · Allocate a paycheck

When I record income, I can review suggested amounts for required payments. I choose which amounts to confirm. I can divide the remainder manually or leave it unallocated.

I can set a minimum receipt amount for the prompt and allocate smaller receipts manually. I can include previously unallocated money, fill one group at a time, override suggestions and see projected balances, required shortfalls, estimated savings capacity and today's available amount before confirming. Funding above a suggestion leaves my plan intact.

I can preserve my manually entered amounts when filling a group, clear entries or reset the draft, and see the totals while scrolling. I can leave the page and return to my saved draft with refreshed balances. I can correct an amount exceeding available funds and review the total for each group before confirming.

I can open a reallocation dialog from the Envelopes page or an individual envelope, search for destination envelopes by name within their groups and send money to several destinations or back to unallocated funds. I can use the entire available amount, compare current and projected balances and today's allowance, review an upcoming payment gap or reduced savings progress and add a comment before confirming the combined movement.

When a move would create a payment shortfall, I must acknowledge the warning myself before confirming. With many destinations, I can scroll and still see the total and confirmation buttons.

## US-02a · Budget with variable earnings

I can start from savings with no income schedule or plan a monthly amount for freelance work. I can enter individual payments or one daily total. If I forget a payment, I can record it tomorrow with yesterday's date. Days without entries require no action.

## US-03 · Record a purchase

I can record one expense and split it across categories. For each line I can accept a suggested envelope, select another or use unallocated funds. I see one history entry, one account debit and the correct totals by category. If an envelope goes negative, I immediately see the amount needed and options to cover it.

I can cover the gap from several sources or defer it and keep entering transactions. Before finalizing the affected month, I must cover the outstanding deficit. If I use reserved bill money, I see the shortfall until I restore it.

I can see the expense amount, original envelope balance and amount requiring coverage. I can enter amounts from several funding sources myself or ask for an editable proposal. I can cover part of the deficit now and return later from the warning or envelope details. When one expense causes several deficits, I can review the coverage for each in one dialog.

I can expand additional funding sources and inspect warnings where applicable. If I close the coverage modal while entering an expense, I return to my expense form with my previous entries.

## US-04 · Check today's allowance

I can see the day's allowance, spending so far and the remaining amount. If I exceed the allowance, I see the excess and the updated outlook for the rest of the period.

If I overspend an envelope excluded from the allowance, the uncovered expense reduces the available amount until I fund it from other excluded funds. Confirming a required payment already protected in my allowance does not deduct its funding gap twice. Forecasts use completed recorded days and explain when there is insufficient data.

I can choose whether my funds should last until month end or payday. I can enter a single payday, add an optional advance and select which payments affect my allowance. When I change jobs, I can schedule new dates without changing prior receipts.

If a scheduled receipt is delayed, today's allowance uses actual funds through the end of the expected date, then uses the next known eligible payout or my month end.

If a paycheck arrives in parts, I can confirm the amount received and specify when I expect the rest. If a payment is late, I can confirm, reschedule or skip it.

## US-05 · Cover an upcoming bill

I can set a reminder schedule per bill. A shortfall warning shows the due date and missing amount. I can review eligible savings and confirm a reallocation. Locked goals stay out of suggestions.

I can open a payment top-up dialog from its warning, compare the payment amount with what I have reserved and choose funding sources, including a proposed distribution. I can contribute partially and see the updated gap. If bills share one envelope, I see which upcoming bill is covered first. For an unlinked payment, I can see the amount to reserve and optionally link an existing envelope. I can see planned income expected before the bill without treating it as received money.

I can see all dated receipts expected before a payment in a compact list. With no expected receipts the information area is hidden. For an overdue payment I can see how many days it has been overdue.

## US-06 · Review savings

I can compare monthly intended and actual contributions, see progress toward a target and spend from a goal. A purchase from savings appears once in spending reports.

I can optionally link several savings envelopes to one physical savings account. I can compare the total balances assigned to their goals with the actual balance of that account and review any difference. Setting the link itself leaves the account and envelope balances intact.

I can move savings previously assigned to several goals into a savings account excluded from the budget. I still see the saved amounts in my goals and the physical balances in their respective accounts, without an additional contribution or change to my daily spending allowance.

I can choose whether a transfer out of my budget moves money already assigned to savings or other funds. I can move the saved money back to an eligible debit account without losing its goal assignments. When I create an excluded savings account that already holds money, I can assign some or all of it directly to savings goals without making it available for everyday spending.

I can record savings accumulated before starting the budget as opening goal balances. I can record interest paid into an excluded account as income and spend directly from an assigned savings envelope or explicitly from my unassigned outside-budget funds, with a required expense category. My existing savings assignments remain intact when enabling account inclusion, and I can review which funds stay assigned when disabling it. Type edits preserve my inclusion settings.

## US-07 · Review the year

I can compare periods by income source, spending category and savings activity. I can identify the categories with the largest overruns and review spending trends.

## US-08 · Set up and reconcile an account

I can choose an account type, icon, color and inclusion settings. My opening funds appear in eligible totals without increasing monthly income. If my bank shows a different balance, I can look for a missing transaction or save a separate adjustment.

I can see the effect of my name, type, color, icon and settings in a live card preview, enter the observed opening date and reuse a bank name previously entered. My new savings account starts outside the budget. I can make another account the default, open a positive budget-eligible account and distribute its opening money now or later, and use a separate reconciliation action when editing its displayed balance.

I can explicitly include a savings account in the budget if I choose, with or without a savings envelope link. I see feedback below a duplicate name and can create the account only with valid required entries and an opening date that is today or earlier. When active accounts exist, a default account is available for new expense entry and I can change it.

My first account becomes the default automatically. If I deselect or archive it while another active account exists, I choose the replacement.

I can see the headline balance and the amount available to the budget, create an account, start a transfer and reconcile balances from Accounts. I can switch between cards and a table and see accounts grouped by type with their counts and group balances in either view. I see the account name, icon, optional bank, type, balance and default-account or budget-excluded marker when applicable. I can hide amounts visually and review balance history in an account's details.

The first visit opens cards. I can collapse a nonempty group while browsing, and all groups expand when I return. I can find the archive link with its count, and one visibility control hides every monetary amount on the page, including the group and overview totals.

## US-09 · Move money between accounts

I can select two accounts, enter an amount and optionally add a fee with a funding envelope. Only the fee appears in expenses. Editing or deleting the transfer updates both accounts together.

My transfer form preselects the default account or the account whose details I opened. I can swap sender and recipient, view their balances and projected amounts, enter the actual date and time and add a comment. I can categorize an optional fee and choose its funding source. When transferring across the budget boundary, I see the appropriate purpose choices. If a real transfer overdrew my account, I can record it after acknowledging the warning.

I can accept the suggested envelope for a fee category or choose a different funding source. I explicitly choose the purpose of a transfer when it changes budget treatment. If I transfer 10,000 RUB composed of 6,000 RUB in already assigned savings and 4,000 RUB in other funds, I can record both portions within one transfer.

If I transfer money to a savings account outside the budget without a linked envelope, unallocated funds cover the amount first. If necessary, I choose which existing envelopes release the remaining amount. When I move those savings back into a budget-eligible account, the money becomes unallocated and I can distribute it.

## US-10 · Retire an account

I can transfer the remaining funds before archiving an account, access its history afterward and restore it later.

## US-11 · Confirm a planned payment

I can link a dentist visit to my health envelope. On its due date I receive a reminder, review the amount and account and confirm the payment. Each recurring bill follows the same confirmation flow.

## US-12 · Review a trip

I can apply the same trip tag to a savings envelope and expenses in several categories. If only one line of a purchase is for the trip, I can tag that line and see just its amount in the trip total.

## US-13 · Correct history

I can link a partial refund to a purchase, see both events and review net spending. If I delete an entry by mistake, I can restore it within 30 days.

## US-14 · Check spending pace

On April 10, I see April 1–10 compared with all of March by default. I can switch to March 1–10 or hide the comparison columns. I can exclude required expenses to understand how my discretionary spending changed.

## US-15 · Control savings insights

I can turn automatic savings insights off and back on in settings while retaining access to my reports.

## US-16 · Start a new month

I can enter purchases immediately, review the previous month later and keep a plan I prepared in advance. If I have no plan, I can start empty or select which parts of an earlier plan to copy.

## US-17 · Reconcile a completed month

I can inspect account and envelope balances on a past date. Before I enter a forgotten expense, I see how it may affect the completed period and current balances. After confirmation, my previous manual reallocations remain in history.

## US-18 · Correct a transaction

I can delete a duplicate income entry when both my unallocated funds and the receiving account cover its full amount. If deletion is blocked, I can still correct the amount.

I can change a category without switching envelopes. Deleting a duplicate expense reverses its linked coverage. When I reduce a paycheck beyond unallocated funds, I choose which envelopes to draw from.

## US-19 · Use remaining funds next month

My 5,000 RUB grocery balance stays in the envelope. I see a suggested 15,000 RUB contribution toward my 20,000 RUB monthly plan and choose how much to add.

## US-20 · Review funding suggestions

I can group multiple planned categories under Food. A café visit paid from Travel counts toward my café spending and reduces the Food suggestion. I can leave other categories unlinked. For savings I see how much of this month's planned contribution remains, even if I already have a large balance.

## US-21 · Return after a break

I can see how long I was away, reconcile my accounts and confirm or correct each savings and reserve envelope, including my emergency fund. I can then redistribute the remaining funds, skip missed entries in bulk, keep unpaid bills visible and plan for the rest of the month. My earlier history remains available.

## US-22 · Retire an envelope

I can move remaining funds or cover a deficit, resolve scheduled references and archive an empty envelope. I can still review its history and restore it.

Before changing type, I can compare today's available amount before and after the change. I can split the remaining balance across several envelopes and confirm archiving once. I can find the archive even when empty, filter an archived envelope's history and open individual transactions. I receive an irreversible deletion warning before deleting an unused envelope.

I can search the archive by name and see archive dates. If a name is taken, I can supply a new one. My restored envelope keeps its appearance, tags and history and starts at zero without old category, payment or favorite links.

After renaming, I see the current name on earlier transactions. I can review how a type change affects savings and spending eligibility, resolve payment conflicts and keep the balance intact.

## US-23 · Finish a goal

After spending from a reached goal, I can mark the purpose fulfilled or keep saving. I can reassign any remainder before archiving.

## US-24 · Retry a save

If the connection drops, I can retry with the values I entered. The same submission posts once. I can still record two intentional purchases for identical amounts.
