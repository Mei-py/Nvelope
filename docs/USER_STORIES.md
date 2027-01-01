# User stories and acceptance criteria

Across Nvelope, I can see which planned actions are unavailable. Their controls remain visible, appear disabled and show no tooltips (D246).

These scenarios describe intended behavior. The [financial rules](BUSINESS_LOGIC.md) define calculations. Stories span releases. Follow the [scope review](ROADMAP.md#personal-mvp-scope-review) for release assignments.

In the personal MVP I can use cards, search and favorites, enter purchases quickly, inspect prioritized warnings manually and review one month's category totals. After a break I can verify accounts individually and redistribute funds manually. I can track assigned savings and transfer them between accounts.

I can tell what happened and what to do next from the message, amounts and actions even when events share the same neutral Baksik illustration.

## Shared dialogs and feedback

I can still see the title and actions while scrolling a long form. I can find validation errors below the affected fields. While saving, I see progress and cannot submit again. If saving fails, I can retry without retyping. A successful action shows a three-second message in the bottom right. I can still see any unresolved financial warnings.

## Home · Check the account total in 0.2.0

I can create my first account or record income and expenses directly from Home. I see empty sections for favorite envelopes, savings, warnings and upcoming payments. I can see where I will allocate money once funding is available.

I can see today’s “Всего на счетах” on Home. It matches the total in Accounts, where I can check individual balances.

I can select a month to compare income and spending and see the difference. The banner still shows today’s account total.

## Home · Review recent activity

On Home, I can see the five latest transactions in the selected month. If that month has fewer than five transactions, I see only those entries. Income and expense rows show only an icon, a name and an amount. I see a transfer only if it is among those five transactions. As in history, I see the sending and receiving accounts, a blue amount without a plus or minus sign and any fee below it (D313). For income, I see the source name or “Доход” if I left the source blank. I can select a row to check the date, time, account and any comment without leaving Home or losing the selected month. I can edit a supported transaction or confirm its deletion directly from the Home dialog. When I select “Все операции”, I see all transactions for the month and year I selected on Home.

## Home · Customize favorites and savings

In 0.3.0 I can see up to six starred envelopes and their current balances on Home (D439). I can manage favorites with the gear, fill an empty slot or open a card to top up, redistribute or record an expense. The full dashboard lets me select up to three savings goals. In 1.0 I can reorder items by dragging while editing the group.

With five favorites, I see one neutral envelope with a plus and no visible label. Selecting the plus lets me search by name among envelopes outside my favorites or choose “Создать конверт”. Opening a filled envelope shows its balance, linked transactions and shortcuts to add funds, redistribute money or record an expense in a centered dialog over Home. If slots two and four are empty and I choose the fourth, the second stays empty. I can turn off the preselected star to create without pinning or cancel without saving (D454).

With two selected goals, I see both and “Добавить цель” without a third empty card.

## Home · Track goals and upcoming payments

I can choose up to three savings goals for Home and open “Все накопления” to see all goals. I see the next five payments in due-date order, or all upcoming payments if fewer are scheduled. I can open “Все платежи” for the full list. A funding shortfall warning appears directly above upcoming payments when applicable.

## Envelopes · Find and compare balances

I can use up to 100 characters for the name and 1,000 for the description. Another active envelope in my budget cannot have the same name with different case or spacing, even in a different group. In 0.3.0 I set a target and optionally a deadline for savings. A reserve can have a target and has no deadline. Changing these settings preserves the earlier values in history.

On my first visit I see cards grouped by type. I can collapse a group and still see its count and balance. I can compare the share of my monthly plan spent with my current envelope balance. I see the combined amount set aside in the banner and can select savings or reserves separately in the sidebar. In 1.0, if I switch to the list and return later, the list opens again with the same favorites.

I can create an envelope from a group with its type preselected. I choose an icon and a color grouped by hue and see a live preview. I can add categories, a description and a favorite flag. Version 1.0 adds tags. I can leave the balance at zero or continue to allocation without changing my plan. My choice stays recognizable across themes and remains available when new colors are added. I can use the same colors for accounts, envelopes, expense categories and income sources. Icons keep the same style across the palette. On desktop I can see all 80 colors at once and check a shade’s name by hovering or focusing it.

I can reuse the same icon and color on two envelopes. The rectangular icon I see before saving matches the one on the overview. If I cancel initial funding, my new envelope remains at zero. I can scroll through 15 labeled sections of different sizes and use any icon in the library for an account, envelope, expense category or income source. I can scan each group without captions or numbers under the icons.

I can jump to a group from the left or scroll through all 482 icons. I can try a new icon before confirming it. When I reopen the picker, I see my confirmed icon highlighted.

I can link electricity, water and heating to one utilities envelope. I can also schedule a new payment while choosing links. Linking alone records no expense.

I can select a whole category and exclude individual children. When I fully link a category, new children inherit its envelope. I can see previous assignments before confirming changes.

I can see the monthly total separately from one-time payments. A newly created payment is selected when I return to my draft. If I abandon the envelope, I choose whether to keep the new payment. I can confirm a new default or split the actual expense at posting.

I am warned before a category switches its default envelope. I can review the impact of a type change and keep my earlier reports intact.

I can switch groups without scrolling back up. In 1.0, when I switch between cards and list, my current group, search, filters and sorting stay in place. Cards have consistent dimensions across groups, including those with warnings or goal progress.

I can read the entire balance even when a warning applies. I can hover over a truncated name or open the envelope to read it in full. I can hover over or tap a compact warning icon to read its explanation.

When an envelope is both over plan and negative, its card highlights the deficit and its details show both conditions. In 1.0, when there are no warnings, I can see a brief tip about my budget. I can disable tips while keeping Baksik and important financial warnings visible.

In the MVP, groups stay in their standard order and reopen on my next visit. In 1.0, collapsed groups stay collapsed across visits and I can drag groups and reorder envelopes within them in edit mode. I still see active envelopes with zero balances.

I can select a star on a card or in details to add or remove a favorite immediately. In the editor I can change the favorite switch and still cancel the draft. If I try to add a seventh, a notification in the corner tells me to unstar another envelope first. My six favorites stay selected, the seventh star stays empty and I can keep browsing.

I can collapse or expand all five groups at once and create an envelope from an empty group showing a zero total. In 1.0 I can use tags to group envelopes across types. I see my balance and spending even without a plan. With a plan, I also see the planned amount and percentage spent.

When one envelope is negative and another needs funding for an upcoming payment, Baksik shows the negative balance first. I can switch manually to the payment shortfall. In 1.0 it also appears automatically after eight seconds and I can hover to pause. With one warning I see no carousel controls.

From Envelopes, I can open a centered dialog to edit or archive an envelope and review its full movement history.

I can search by name and filter by type, favorites or balance status, including zero. I can sort each group by name or balance. In 1.0 I can also filter by tags and set a custom order. I can review the summary and start creating an envelope, allocating funds or moving money between envelopes.

## US-01 · Plan ahead

I can copy a prior month into a partly completed draft without losing entries, including zeros. I can record income, spend and allocate while the plan remains a draft. I see totals for detailed categories and dated payouts. Recurring bill changes update affected drafts while approved plans keep their original amounts. I can choose a contribution after reviewing the recommendation and distinguish the month's planned remainder from money available for allocation today.

I can start with all active categories, manage bills inside their categories and see when my original target was too low. I can record a purchase directly under Groceries. I can expand Salary to check each payout, estimate irregular income by month and review contributions to all my savings and reserve envelopes.

I can manage payments alongside income, expenses and savings on one screen. I can resume my draft later, enter a category total or break it down by subcategory, and see scheduled bills included once. I can review group totals and the remaining planned amount as I type. I can approve a month funded from existing balances even with zero expected income. If the plan has a shortfall, I see it before confirming. Once the month starts I can compare actuals in the same tables and spot overspending. I see expanded spending groups and outlined plan amounts when I open the draft. The copy button names the previous month. I see each section total next to its heading. I can select a spending group total to reveal its categories and choose which amounts to change. While scrolling, I can see how much I could save and how much remains after planned contributions. A red deficit replaces the remainder when the plan falls short. When planned expenses exceed income, I see zero available to save. I can check the approval status and tell when the plan is locked because the field outlines disappear. Recorded activity updates comparisons while the banner keeps the approved plan figures. I see how long I can correct an approved plan. The deadline and savings recommendations disappear when corrections close. I can spot overspending in a category even when its group is within budget. Income above plan appears green and pending income stays neutral during the month. I can still add expenses from Home or Transactions.

I want to plan next month before receiving my salary. I can copy a prior period or use a template, carry recurring commitments into the plan, schedule large expenses and set monthly savings contributions. My original plan remains fixed so I can see overruns after moving money between envelopes.

I can approve a draft, correct input errors briefly and schedule a new doctor visit later. When I confirm payment, I see the unexpected expense alongside the approved plan.

## US-02 · Allocate a paycheck

When I record income, I can review suggested amounts for required payments. I choose which amounts to confirm. I can divide the remainder manually or leave it unallocated.

I see a prompt for a receipt of 1,000 RUB or more on any account and can allocate smaller receipts manually. I can include previously unallocated money, autofill required payments, override suggestions and see projected balances, required shortfalls, estimated savings capacity and today's available amount before confirming. Funding above a suggestion leaves my plan intact.

I can enter the amounts and due dates of two bills in one required envelope so that autofill can prioritize the earlier bill (D91, D420). I can repeat a bill monthly and adjust one amount without rewriting a previous payment (D423). If I raise my Internet rate from March onward, my manually entered April discount stays intact (D424). I can skip April or stop the series from April while keeping March arrears and all payments already made (D429).

When bills share a due date, I can edit the suggested top-up per envelope. Coverage within an envelope updates automatically (D422, D430).

I can fund bills across month boundaries. The first suggestion covers 30 days. When I return, my period choice is remembered, but I choose a fresh date for a custom period (D425).

I can accept, change or remove a suggested Internet bill when entering an expense. I can also start the expense from the bill in envelope details. If I pay 4,000 RUB toward a 7,000 RUB bill, I can keep 3,000 due or close the bill for less. Only the unpaid remainder affects autofill (D421, D427). Opening a future month to check a bill does not change the suggestion for this month. I can still open that future bill and start its expense explicitly.

I can select rent, electricity and water together, adjust each amount and match a single bank debit to all three bills (D428, block 7).

I can preserve my manually entered amounts when filling required payments, clear entries or reset the draft, and see the totals while scrolling. In version 1.0 I can set the threshold, autofill other groups and return to a saved draft with refreshed balances. I can correct an amount exceeding available funds and review the total for each group before confirming.

I can open a reallocation dialog from the Envelopes page or an individual envelope, search for destination envelopes by name within their groups and send money to several destinations or back to unallocated funds. I can use the entire available amount, compare current and projected balances and today's allowance, review an upcoming payment gap or reduced savings progress and add a comment before confirming the combined movement. I can cover part or all of a deficit and leave extra for future purchases in one step. I see both amounts before confirming (D440). During a budget shortfall I can still move assigned funds and see how much of a release will become free (D441). I see how much I can move without reducing payment coverage and acknowledge only new or increased bill shortfalls (D445). I can change the shared bill review period from either distribution or reallocation (D446). I can inspect the original split and comment and correct balances with a new reallocation (D449).

When a move would create a payment shortfall, I must acknowledge the warning myself before confirming. With many destinations, I can scroll and still see the total and confirmation buttons.

## US-02a · Budget with variable earnings

I can save a new receipt with the current date and time. I can open “Доп. настройки” to change either value or add a comment. Below the sources I see a checkbox for the nearest open payout only when one exists. I can uncheck an exact match. I choose whether to wait for the remainder or close the payout. Only waiting asks me for a date. I see any excess without another confirmation. Unchecking the link hides the comparison and lets me record a separate receipt while keeping the payout open. I can check my revised allowance after early payment. From Home I can confirm, move or skip an overdue payout without changing future dates. I can correct a receipt link later. When I delete a linked receipt, the amount still due reflects any other receipts. I see additional earnings in the usual comparison of actual and planned income.

I can create an income source by entering a name and choosing its icon and color manually. I see a neutral preview before choosing a style. My choices persist when I rename or restore the source (D273).

I can select an existing source when I enter its name during income entry. I can reuse an archived name and rename the archived source on restoration if needed. Only receipts without a source appear under “Без источника”.

I can save income without a source. If I create a source while entering income, I return to my draft with the new source selected and all other entries intact. If I cancel the income entry, the saved source stays in Settings. If my search finds no source, I can use the search text as the new source name and edit it before saving.

I can choose a frequent or recently created source, create one with a name, icon and color or record income under “Без источника”. I see how the receipt affects the account and unallocated funds. I can plan a future payout, confirm a planned receipt with the actual amount or record an independent receipt. My interest on a savings account counts as income and I can assign it like any other receipt.

I can start from savings with no income schedule or plan a monthly amount for freelance work. I can enter individual payments or one daily total. If I forget a payment, I can record it tomorrow with yesterday's date. Days without entries require no action.

## US-03 · Record a purchase

If a purchase would take my account below zero, I can switch accounts, add missing income and return to my filled expense form, or explicitly confirm the negative balance. I see the updated projection before saving. If I cancel the purchase after saving the income, the income stays on my account. When I add missing income from a purchase, the account and date are already filled in. I enter the receipt time myself.

When I open a new income or expense form directly, I see the current date and time. If I change the date, the time stays as shown until I change it myself. I can choose a time later today for either transaction. My balance changes as soon as I save, and the time I chose appears in my history.

I can create my first envelope while recording a purchase. When spending from an existing empty envelope, I can confirm coverage from unallocated money. When bills exhaust today's funds, I see zero available and any payment gap separately. After archiving my last account I can still plan and read history. I can restore or create an account to record transactions.

I see my newest categories until frequent categories fill four desktop shortcuts or five phone shortcuts. On desktop I see “Все” at the end of the same row. I see the paying account beside the amount. I can open “Все” to search without moving the form or its buttons. If I choose another category, I see it in the last slot for this entry, even when I resize the window. The selected tile has a mint outline and tint. I can keep a manually selected envelope when changing categories and schedule future payments. I can type the amount immediately, pick a frequent category or search by name, and save with a parent category. I see the funding source. When I start from an envelope, its linked categories appear first. I can open “Доп. настройки” to change the date or time and add a comment. I can compare balances and today's allowance side by side before saving. For consecutive expenses I can keep the account and date and enter fresh purchase details. When I save and add another expense, the next purchase uses the current time for today or the previous purchase time for a past date. I can edit the time in either case.

I can create my first category while entering a purchase. When I save the category, it is already selected and everything else I entered is still there. If I cancel the expense, I can still use the saved category next time. If the name already belongs to an active category or subcategory, I can select it right there and keep my draft. If my search finds no category, I can edit the suggested name copied from my search. I can switch to a subcategory just as in Settings and keep the name I typed or edited.

If I have no account, I can create my first one while entering an expense. When I return, the new account is selected and I can finish the purchase with all my previous entries intact. When I create my first account from income or expense entry, the opening date matches the transaction date. I can move the opening date earlier without changing the transaction date. The hint tells me whether to enter the balance before the transaction or the balance on the earlier opening date.

I can record one expense and split it across categories. For each line I can accept a suggested envelope, select another or use unallocated funds. I can enter line amounts first, fund the same category from different envelopes and check the calculated total against my receipt. The total and save controls stay visible as I scroll through the items. I see linked rows for each line in Transactions and one account debit. I can edit or remove the selected line, check the revised total and balances, or choose to delete the whole purchase in the same dialog. I can return to simple entry after a warning and keep the total and first funding choice. If an envelope goes negative, I immediately see the amount needed and options to cover it. I see one projected balance for each envelope even if several lines use it.

I see how much is missing before saving a new purchase. I can move money between envelopes beforehand or record a purchase and cover it later (D389, D407). If I spend 1,500 RUB from an empty Groceries envelope with no free funds, I can confirm a balance of −1,500. My account and spending reflect the purchase immediately. I can open the deficit from Baksik or envelope details and cover some or all of it without recording the purchase again. I can leave the remainder for the next distribution. If I use reserved bill money, I see the bill shortfall until I restore it.

Before saving a 1,500 RUB purchase, I see how much will remain in Groceries. With 500 there now, I see −1,000 if I defer coverage, −800 if I add 200, and zero if I add 1,000. The payment account stays selected. I still get a separate warning if that account would go below zero (D404, D414).

I change Health from Everyday to Reserve on June 7. On June 10 I enter a 1,500 RUB pharmacy purchase dated June 5. I see one June 5 expense under Reserve. Other Health purchases I already recorded before the change keep their Everyday classification (D408).

I can see the expense amount, original envelope balance and amount requiring coverage. When several funding sources are available, I can enter amounts myself or ask for an editable proposal. When one expense causes several shortfalls, I can review the coverage for each in one dialog. Within a group of equal priority, I see suggested contributions proportional to available balances (D419).

When I reduce a purchase covered from several sources, I see the proposed returns in reverse contribution order. I can adjust the amounts and review the resulting balances before confirming (D418).

I can expand additional funding sources and inspect warnings where applicable. If I close the coverage modal while entering an expense, I return to my expense form with my previous entries.

## US-04 · Check today's allowance

I can see the day's allowance, spending so far and the remaining amount. If I exceed the allowance, I see the excess and the updated outlook for the rest of the period.

My everyday and discretionary envelopes and unallocated money support my [daily allowance](BUSINESS_LOGIC.md#daily-allowance). Rent, Vacation and my Health reserve stay out of it. I can set aside money for an unexpected doctor visit without entering a target or deadline. A clinic payment covered by Health leaves today's allowance unchanged. Confirming a required payment already protected in my allowance does not deduct its funding gap twice. Forecasts use completed recorded days and explain when there is insufficient data.

I can choose whether my funds should last until month end or payday. I can enter a single payday, add an optional advance and select which payments affect my allowance. When I change jobs, I can schedule new dates without changing prior receipts.

If a scheduled receipt is delayed, today's allowance uses actual funds through the end of the expected date, then uses the next known eligible payout or my month end.

If a paycheck arrives in parts, I can confirm the amount received and specify when I expect the rest. If a payment is late, I can confirm, reschedule or skip it.

## US-05 · Cover an upcoming bill

I can set a reminder schedule per bill. A shortfall warning shows the due date and missing amount. I can review eligible savings and confirm a reallocation. Locked goals stay out of suggestions.

I can open a payment top-up dialog from its warning, compare the payment amount with what I have reserved and choose funding sources, including a proposed distribution. I can contribute partially and see the updated gap. If bills share one envelope, I see which upcoming bill is covered first. For an unlinked payment, I can see the amount to reserve and optionally link an existing envelope. I can see planned income expected before the bill without treating it as received money.

I can see all dated receipts expected before a payment in a compact list. With no expected receipts the information area is hidden. For an overdue payment I can see how many days it has been overdue.

## US-06 · Review savings

If I use savings after meeting my monthly plan, I can see how much to replenish the next time I allocate money. When I move savings between goals, I see the change in each goal's progress and the same combined result. I decide how much to contribute.

I can create a goal from Savings and see it in Envelopes. I can set aside money for ongoing needs without a target or deadline and designate one reserve with a fixed target as my emergency fund. I see it first, followed by my goals and other reserves. I can review the combined balance, separate subtotals and monthly contributions and uses. When I choose a goal to fund, it is already selected for allocation or reallocation. Both summary cards stay visible as I scroll. I see the emergency fund card only after I designate one. For a dated goal I see the deadline and suggested monthly contribution together. Only reserves with a target have a progress bar. I can add either a goal or a reserve here. Selecting a past month shows its closing balances and results. I can see how far I exceeded my plan or whether savings fell. Without a plan I still see the monthly figures.

I can see how much I added, how much I used and how much I actually saved toward my monthly plan. Moving funds between goals leaves combined contributions and withdrawals unchanged. Releasing savings for groceries counts as savings used immediately. Paying for groceries later counts as spending once. Before using my emergency fund I confirm the amount after reviewing the projected balance and progress.

I can optionally link several savings envelopes to one physical savings account. I can compare the total balances assigned to their goals with the actual balance of that account and review any difference. Setting the link itself leaves the account and envelope balances intact.

I can keep Vacation savings on a card or move them to a savings account. My goal balance, contributions and daily allowance stay the same. With 30,000 RUB on deposit and 20,000 in Vacation as my only assignment, 10,000 is still free. I choose whether to set that money aside.

I can record savings accumulated before starting the budget as opening goal balances. Interest is income. I can pay directly from my chosen savings envelope using any account with the same purchase coverage rules.

## Access and privacy

I can ask an administrator to reset a forgotten password. If I fail to sign in five times within 15 minutes, further attempts are limited for 15 minutes. Other users cannot view or change my financial records through a direct link or form submission. The admin interface exposes user management only.

## First use · Start a budget

The optional walkthrough is scheduled for 0.8.0 ([D275](DECISIONS.md)).

I can reveal my password while signing in and choose whether to stay signed in for 30 days. I can set a display name, create my first account, create my own expense categories or leave the list empty, and configure income and my allowance. I can see which of four steps I am on, go back without losing entries, skip steps or finish early with completed data saved. If I skip setup entirely, I start with an empty calendar-mode budget and setup does not reopen automatically. Home keeps its usual sections with prompts and actions. Until I have an account, the allowance amount and spending progress stay hidden. From Home I can create an account or envelope, record income or start a plan. Baksik invites me to create my first account. If I select “Добавить доход” before I have an account, I can create one and return automatically to income entry. After creation I see the regular Home banner while sections without data keep their prompts.

## Settings · Manage preferences and budget data

I can enter rubles with a decimal comma or point and group thousands with spaces. If I enter more than two fractional digits, I can correct the amount before saving.

I can read a full name even when a card shortens it. I can enter a multiline account comment and correct overlong text without losing my input.

When I create an account or a top-level expense category, I choose its type before saving. I start with an empty category list and create my own categories in the MVP (D272).

My budget starts on Moscow time. My financial day stays consistent across devices and while traveling. Changing the budget time zone preserves the dates I already recorded.

If my connection drops while creating an account, I can retry without duplicating my account or opening balance.

If another tab changes my budget, I can keep my draft open and choose whether to refresh. I review changed financial figures before confirming again.

I start with one empty personal budget without creating it manually. Only my own financial records appear in lists, suggestions and totals. Changing my theme leaves my budget unchanged.

I can open Settings to see my active expenses catalogue and income sources, expand categories to read their subcategories, and see an archive count for each catalogue. Each empty list offers its own creation action.

I can identify each active expense category by name alone. As with account names, extra spaces or changes in case cannot create duplicates. If a name is taken anywhere in my category list, I must choose another one. I can change a subcategory icon independently. Changing the parent color updates the whole branch. I choose one spending type for a category and all its subcategories.

In 1.0 I can reorder categories, merge them and move multiple transactions to another category at once.

I can archive a single subcategory or review the names and count of active children before archiving a category. Restoring it brings back only the children archived with it. I can rename conflicting entries or cancel without changes. I can permanently delete an unused category or subcategory directly from either list after confirmation. Deleting a parent cannot remove its children.

I can set a greeting name independently of my login, change my password and sign out. I can switch themes in any section and see my choice on another device. I can preview the effect of a budget setting before confirming it. I can expand expense categories, see their default envelopes and find the archive below the list. Before archiving an income source I can cancel or reassign future payouts while keeping earlier receipts. I can check today’s allowance and see the relevant dates in payday mode. I can edit categories and sources using the pencil on each row and expand either archive below its list after checking its count.

## Analytics · Review a month

I can open the selected month's envelope history from a contribution or withdrawal amount. When money moved between savings goals or reserves, I can see how much each gained or released through those movements.

I can switch months and see what I received, spent and saved. I can expand spending categories, compare income sources and check progress for each goal and reserve. I can find expenses I never budgeted for and planned categories with no spending. Without a plan I still see actual amounts and shares. Selecting an actual income or spending amount opens matching transactions for that month. I can compare spending shares as percentages and check totals in each table while the summaries stay visible. Hovering over a linked actual amount underlines it. When I return from those transactions, I see the same month and position in the report.

## US-07 · Review the year (version 1.0)

I can compare periods by income source, spending category and savings activity. I can identify the categories with the largest overruns and review spending trends.

## US-08 · Set up and reconcile an account

I can change the chart period while keeping the same history month and vice versa. I see seven days of balances and the current month's history by default. Blue transfer amounts show the direction with a plus or minus sign.

I can see how much entered and left the account each day, including transfers. I see today’s balance by default and can request the balance on a specific date.

I can choose debit, cash, savings or “Другой”, then select an icon, color and headline display setting. I can open any account with zero or a positive amount. A negative amount blocks creation. I can correct the opening amount or date before any other movement on the account and review the new totals before confirming. My opening funds enter my budget without increasing monthly income. If my bank shows a different balance, I can save a separate adjustment or enter missing expenses, income or transfers one at a time. When balances differ, I see that an adjustment changes my balance without counting as income or spending. In future Analytics I can review adjustments on a separate row (D341). For a missing transaction the account is preselected and I enter each amount myself. After each save I return to the updated difference without retyping the observed balance. If I cancel the review, my saved transactions remain, the draft adjustment is discarded and the last check date stays unchanged.

I can see the effect of my name, type, color, icon and settings in a live card preview, enter the observed opening date and reuse a bank name previously entered. My savings account is part of my budget from the start. I can make another account the default, open a funded account and distribute its opening money now or later, and use a separate reconciliation action when editing its displayed balance.

When I add a deposit, I can see how the opening affects my budget and unallocated money. I can hide the deposit from the headline and still use its funds. Archiving or restoring a zero-balance account leaves my budget and envelopes unchanged (D399).

With 10,000 RUB on my card and 30,000 in Vacation, I correct the opening of a second account from 40,000 to 15,000 before any later movement. I see the 5,000 shortfall before confirming. Vacation keeps its 30,000. I can record purchases while the warning remains, but new allocations pause until I cover the shortfall (D410).

I can hide an account from the displayed total without changing my budget or daily allowance. I see feedback below a duplicate name and can create the account only with valid required entries and an opening date that is today or earlier. When active accounts exist, a default account is available for new expense entry and I can change it. My account names keep their capitalization. Changing case or adding extra spaces cannot create a duplicate active account.

My first account becomes the default automatically. I see the default first in its group and the other accounts in each group from newest to oldest. If I deselect or archive it while another active account exists, I choose the replacement.

I can see the headline balance and the total in my budget, create an account, start a transfer and reconcile balances from Accounts. I see cards grouped by type with counts and balances. In 1.0 I can reorder accounts within a group and switch between cards and a table. My view choice persists across visits. I see the account name, icon, optional bank, type, balance and a default-account marker when applicable. I can temporarily hide balances on the overview.

After the upgrade I can still look up earlier account balances, income, spending, transfers and envelope entries. I can see how much was free from the time my budget switched to all accounts. I can tell when an earlier amount is unavailable and when I actually had zero free (D403).

At my next sign-in I can go straight to my usual screen. I see any active balance warnings and can decide later how to assign the newly available money (D412).

I can confirm matching balances without retyping them, see when I last checked each account and investigate discrepancies without losing my observations. In 0.2.0 I can review the difference and comment before saving an adjustment. In 0.3.0, if my balance falls by 500 RUB with only 200 free, I choose the remaining 300 from my envelopes before saving. I see one [adjustment](BUSINESS_LOGIC.md#voluntary-reconciliation) and no additional spending. Version 1.0 lets me review and save several checks together.

If any account would go below zero today or its overdraft would grow, I see the account and projected amount even when my overall balance is positive. I can add missing income or confirm the overdraft if the operation is otherwise valid. After saving I can check the negative balance against my bank. Income on another account does not prompt me again. Once all overdrafts clear I can allocate available funds again (D404).

When distribution is paused, Baksik tells me why in the Envelopes summary. I can open the overdrawn account directly. If my total cash falls short of my assignments, I see how much is missing and can check my accounts (D413).

When I select an account card, Transactions opens with that account selected. The pencil opens account settings and the eye toggles balance visibility. I can search its movements and change the period. I can review the balance trend in Analytics or request a balance for a specific date. Selected overdrafts reduce my displayed total. If a transaction predates opening, I can review the opening date first.

The first visit opens cards. On a laptop I see fixed debit, savings and cash columns once I have an active account. Empty types show a zero count and disappear on phones. I can collapse a nonempty group while browsing, and all groups expand when I return. I can find the archive link with its count, and one visibility control hides every monetary amount on the page, including the group and overview totals.

## US-09 · Move money between accounts

I have 50,000 RUB on my card and have already assigned 20,000 to Vacation. I move 20,000 to my deposit. I now have 30,000 on the card and 20,000 on deposit. Vacation still holds 20,000 and I still have 30,000 free. I do not have to explain this transfer or fund Vacation again (D399).

I can start a transfer from Home, Accounts or Transactions without leaving the page I am using (D307). If I have fewer than two active accounts, I can see the transfer button but cannot open the dialog (D308).

If I start a transfer for a specific account, that account is the sender. Otherwise my default account is selected. With two active accounts, the other one is selected as the recipient. With more than two, I choose the recipient myself (D309).

The transfer starts with the current date and time. I can change the date to a past day without losing the time or edit the time myself. Even if I choose a later time today, both balances update as soon as I save (D314).

I see a disabled zero fee when I start a transfer. I can enable the fee, enter its amount and check the total debit. Switching it off excludes the fee. A transfer fee has no category (D311). I see one history entry with the fee below the transfer amount. Only the fee counts toward total spending (D312). Editing or deleting the transfer updates both accounts together.

My transfer form preselects the default account or the account whose details I opened. I can swap sender and recipient, view their balances and projected amounts, enter the actual date and time and add a comment. If a real transfer overdrew my account, I can record it after acknowledging the warning. When I move 20,000 RUB from my card to savings, I see the same budget and free funds. With a 100 RUB fee paid from free money, both decrease by 100. If I choose a funded envelope instead, its balance and my budget decrease by 100 while free money stays unchanged. I can correct the source later. Removing the transfer restores the previous balances.

From 0.3.0, I can choose a funding source for the fee independently of categories. I can transfer money between my accounts even when everything is assigned. I can correct an overdraft by transfer while new allocations are paused. Only an explicit envelope instruction changes an assignment. The account transfer posts once.

## US-10 · Retire an account

I can delete a mistaken account with only an opening balance. Before I confirm, I see the amount I would lose from my records. Any later movement or confirmed reconciliation limits me to archiving. I can transfer a positive balance or settle an overdraft before archiving. I replace scheduled references individually. Version 1.0 adds bulk replacement and a transfer within the archive flow. I see recently archived accounts first and can inspect their transactions in read-only mode. I land on the month of the last visible transaction or the archive month if there are none. I can confirm restoration from the archive, choosing a new name only on conflict. The account returns at zero with its settings and applicable default status.

If deleting a mistaken account would leave 10,000 RUB on my accounts against 30,000 in Vacation, I see the 20,000 shortfall before confirming. I can cancel or delete the account and keep Vacation unchanged. I see zero free and a warning until I resolve the gap. I cannot make new allocations while the gap remains (D406).

## US-11 · Confirm a planned payment

I can link a dentist visit to my health envelope. On its due date I receive a reminder, review the amount and account and confirm the payment. Each recurring bill follows the same confirmation flow.

## US-12 · Review a trip (version 1.0)

I can apply the same trip tag to a savings envelope and expenses in several categories. If only one line of a purchase is for the trip, I can tag that line and see just its amount in the trip total.

## US-13 · Refunds and deletion recovery (version 1.0)

I can link a partial refund to a purchase, see both events and review net spending. If I delete an entry by mistake, I can restore it within 30 days.

## US-14 · Check spending pace (version 1.0)

On April 10, I see April 1–10 compared with all of March by default. I can switch to March 1–10 or hide the comparison columns. I can exclude required expenses to understand how my discretionary spending changed.

## US-15 · Control savings insights (after the MVP)

I can turn automatic savings insights off and back on in settings while retaining access to my reports.

## US-16 · Start a new month

I can enter purchases immediately, review the previous month later and keep a plan I prepared in advance. If I have no plan, I can start empty or select which parts of an earlier plan to copy.

## US-17 · Reconcile a completed month

I can inspect account and envelope balances on a past date. Before I enter a forgotten expense, I see how it may affect the completed period and current balances. After confirmation, my previous manual reallocations remain in history.

I can keep an archived category or replace it with an active one. I can correct a comment without restoring an archived envelope or reopening a month. I restore the envelope before changing the expense amount or deleting it.

When I move a purchase between months, I see the effect on both before confirming. I can review the revised results against the original plans. If a correction creates a deficit, I can save now and cover it before confirming the affected month again.

## Transactions · Review account activity

My opening balance is included in the account balance. It stays out of Transactions even when I filter by that account. When I select expenses only, transfer fees disappear with their transfers from both the list and the totals.

I can recognize lines from the same purchase and see which account sent a transfer and which received it. I can open and reset filters above the list while keeping matching transactions in view.

I can remove the selected account chip without losing my dates, search or other filters. I can see the number of active filters and review updated totals as I change them. I keep my place and filters after editing a transaction. When I return through the main navigation, I see all transactions for the current month.

I can browse the current month, switch months or select dates. I can search by part of a comment, category, subcategory or income source name regardless of case. I use the account filter to choose a specific account. I can combine search with type, account and amount filters and the shared category or income source selector. With all types selected, I see both groups in the same list. I can select Transport to see its direct expenses and all its subcategories, or Taxi to see only taxi expenses. From 0.3.0 I can also filter by envelope. On my laptop I can scan spending on the left and income on the right. On my phone I see amounts in one column. I can load 50 more operations at a time. I can see the net gain or loss for each day at a glance. When I select one account, I see its net change from the matching movements. When a day continues across pages, its net amount stays the same. The filtered period totals and difference stay the same. I can find purchases by envelope and inspect allocations in the envelope itself. I can start an expense, income or transfer from the list.

## US-18 · Correct a transaction

When I correct a 1,500 RUB purchase to 1,200 RUB, I see one purchase and 1,200 RUB in spending. If I delete it, the purchase leaves my totals immediately. The app keeps the full history for 30 more days, then removes it if the purchase remains deleted (D400–D401). In version 1.0 I can review earlier values and [recover a deleted transaction](#us-13--refunds-and-deletion-recovery-version-10).

I spend 1,500 RUB from empty Groceries and later move 1,500 from Vacation to cover it. When I correct the expense to 1,000, I see 500 in Groceries. The paying account balance rises by 500. The transfer from Vacation stays intact and I see a single 1,000 expense (D409).

I correct a fully funded 500 RUB purchase to 700. If I have 100 RUB free, I can put it toward the difference and see −100 in Groceries. I can also keep the free money and see −200 in Groceries. I can review the new balances before confirming either choice (D407).

If an old purchase was labelled Groceries without using its envelope, correcting 1,500 RUB to 1,200 returns 300 to my account and increases my free funds by 300 when there is no shortfall. Switching the paying account also leaves my envelopes alone. If I then delete the purchase, the last paying account gets 1,200 back once (D402).

I can see how much of a receipt will cover an existing budget shortfall and how much will become available to distribute. If I change only the receiving account, my free money and envelope balances stay the same.

When I reduce my salary from 50,000 RUB to 40,000, I can use 6,000 free and release 4,000 from Vacation. If I change the same salary back to 50,000, I can put 4,000 back in Vacation or keep all 10,000 free. If I correct it to 42,000 first and return 2,000, the next increase to 50,000 offers only the remaining 2,000. I still see one salary payment (D405).

When correcting a split expense, I see the line count and can change the category in a dropdown. I see a warning only when I select another paying account. I can compare the old and new line amounts, purchase totals and balances in one table. I can confirm deletion of one line or the entire purchase in one dialog showing both amounts. Neither option is preselected. A single remaining line appears as an ordinary expense. I see a brief success message after an edit or deletion. In the MVP I record a missed item separately. I see the saved amounts and can check the projected balances before deleting. Canceling returns me to my unsaved edits. For an ordinary expense I see the confirmation immediately.

I can change a balance adjustment amount or comment or delete the adjustment. I can see when a change affects a prior reconciliation and start another check. I must explicitly accept a new or increased overdraft even when reducing or moving income. The receipt deletion checks still apply. To correct a transaction type I delete the old entry and record a new one.

I can select a purchase, receipt or transfer in the list and correct it in the same form I used to create it. I can cancel edits or confirm deletion of a duplicate when the financial rules allow it.

I can delete a duplicate receipt when both the receiving account and my unallocated funds cover it. If deletion is blocked, I can correct the amount. Changing the receiving account alone leaves my assignments and free funds unchanged.

I can edit both transfer accounts, amount, fee, date, time and comment and see the resulting balances. Deleting a transfer reverses its fee and restores the funding source. I can still read archived account history and must restore the account before correcting its transactions.

I can change a category without switching envelopes. Deleting a duplicate expense reverses its linked coverage. When I reduce a paycheck beyond unallocated funds, I choose which envelopes to draw from.

## US-19 · Use remaining funds next month

My 5,000 RUB grocery balance stays in the envelope. I see a suggested 15,000 RUB contribution toward my 20,000 RUB monthly plan and choose how much to add.

## US-20 · Review funding suggestions

I can group multiple planned categories under Food. A café visit paid from Travel counts toward my café spending and reduces the Food suggestion. I can leave other categories unlinked. For savings I see how much of this month's planned contribution remains, even if I already have a large balance.

## US-21 · Return after a break

In the MVP I can reconcile accounts individually and redistribute funds manually after a break. The guided flow below belongs to version 1.0.

I can see how long I was away, reconcile my accounts and confirm or correct each savings and reserve envelope, including my emergency fund. I can then redistribute the remaining funds, skip missed entries in bulk, keep unpaid bills visible and plan for the rest of the month. My earlier history remains available.

## US-22 · Retire an envelope

I can move remaining funds or cover a deficit, resolve scheduled references and archive an empty envelope. I can still review its history and restore it. For each active bill I can choose a replacement envelope or keep the bill without a link, independently of where I move the money (D442). When I move a partially paid bill, earlier payments stay in their original envelope and the new envelope covers the remainder (D450).

Before changing type, I can compare today's available amount before and after the change. I can split the remaining balance across several envelopes and confirm archiving once. I can find the archive even when empty, filter an archived envelope's history and open individual transactions. I receive an irreversible deletion warning before deleting an unused envelope.

I can search the archive by name and see archive dates. If a name is taken, I can supply a new one. My restored envelope keeps its appearance and history, retains tags from version 1.0 onward and starts at zero without old category, payment or favorite links.

After renaming, I see the current name on earlier transactions. I can review how a type change affects savings and spending eligibility, resolve payment conflicts and keep the balance intact.

## US-23 · Finish a goal

After spending from a reached goal, I can mark the purpose fulfilled or keep saving. I can reassign any remainder before archiving.

## US-24 · Retry a save

If the connection drops, I can retry with the values I entered. The same submission posts once. I can enter identical income or expenses separately without a duplicate warning.

### Reallocate before spending (D389)

I can move 1,500 RUB from Entertainment to Groceries before shopping. My bank balance stays unchanged. When I later record a 1,500 RUB grocery purchase, only the purchase appears in my spending report, under Groceries.

### First purchase (D390)

With 100,000 RUB free, I can enter a 1,500 RUB purchase and create Groceries within the draft. I see 1,500 RUB coming from free funds. After saving, the new envelope has zero remaining, spending is 1,500 RUB and free funds are 98,500 RUB. I can optionally select a category inside Groceries.

## Envelope purposes (D391–D394)

- I can identify active subcategories on a card and compare their spending in the existing details dialog.
- I can select an envelope or child in one search or create an envelope with the purchase. Cancelling leaves no draft records.
- I can review a shortfall before posting and recover the original funding split when deleting a purchase. I must cover the full amount of a new purchase on any account before saving.
- I can find old purchases by the reviewed correspondence while retaining their original labels.
- I can add the first or another subcategory directly from envelope details and manage it later in the editor.
- I can add a child to the selected envelope while entering a purchase. Cancelling the purchase discards the child draft.
- I can choose an envelope alone or specify a category within it for more detailed reporting (D397).
