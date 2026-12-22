# Interface requirements

## Visual direction

Combine a modern financial dashboard with a friendly character. Use the owner's Baksik illustration as the mascot and app icon. Pair a Nvelope wordmark with a graphic mark. Include Baksik in the working interface as well as sign-in, onboarding, guidance, empty states, goal celebrations, monthly reviews and errors. Keep amounts easy to scan. Use concise neutral Russian labels and friendly informal singular phrasing in mascot tips.

Offer manual switching between light and dark themes. Use balanced spacing and compact planning and history tables. Allow switching between a list and cards inspired by folded paper envelopes.

Use consistent 1 px card outlines and matching corner radii across all pages, including Home. Use pale blue outlines with soft shadows in light mode and muted teal outlines with minimal shadows in dark mode.

Keep Baksik at the right of the daily allowance banner at the scale of the first concept. Retain the folded-paper envelope design. Increase margins and spacing between sections. Use raster images for design reviews.

Let users choose three to six favorite envelopes for Home. Provide a link to the full collection. Increase spacing between panels while preserving the amount of information shown.

Use light variant B (Petrol with Marine accents). Pair mint navigation and navy text with a light off-white page background. Use soft gradients that echo the envelope colors, such as mint to sky blue on Baksik's banner. Keep tables and forms on solid backgrounds.

The [approved light palette](design/berry-pastel-light.png) uses a cool off-white page background (approximately `#F0F4F8`) and a pastel berry Leisure envelope with navy text. Approval covers colors only. Review the logo and alternative layouts separately.

Use a slate navy background, deep petrol navigation and mint highlights in dark mode. Preserve the banner gradient. Keep envelope fills subdued and balances legible. Use muted raspberry with white text for the sample Leisure envelope in dark mode.

Use berry for expense amounts. Each envelope color has a pastel light variant and a deeper dark variant. Switch shades automatically with the theme while retaining the user's color selection.

Use the [revised dark palette](design/berry-revised-dark.png) as the working reference. Verify expense text contrast at actual sizes during implementation and adjust shades as needed. Avoid pale pink amounts.

Implementation proposal: define shared color tokens for each theme. Keep expense text and envelope fills independent so contrast adjustments to amounts leave envelope colors unchanged.

### Approved logo

Keep the approved [concept 14 silhouette](design/logo-concepts-04.png), combining the gold coin from [11 and the envelope from 13](design/logo-concepts-03.png). Favor petrol and darken the pale mint envelope in dark mode.

Use [14B, bottom row](design/logo-14-comparison.png) in both themes. Keep the subtle gradient, diagonal paper folds, darker teal in dark mode and gold coin. Verify the mark at actual navigation size during implementation.

Set the Nvelope wordmark in Fredoka 700 at normal width (100), paired with mark 14B in both themes. See row B of the [font specimen](design/logo-font-specimen.png) for the actual lettering. The [sidebar comparison](design/logo-sidebar-01-fredoka.png) approximates it. Interface typography remains open.

### Desktop Home

Use two columns on wide screens with generous spacing. Place all eight sections in a full-width top bar with an icon beside each label. Show the five latest transactions and a “Все операции” button opening the full history. Limit row text to the category and amount. Omit dates and account names on Home. The Operations section will carry the details.

Use the [approved combined layout](design/home-combined.png). Place the daily allowance and quick actions beside the monthly summary. Run one row of favorites across both columns. Below it, place recent activity and savings on the left and upcoming payments on the right. Place a shortfall warning directly above payments when applicable.

Let users select up to three savings goals for Home and open “Все накопления”. With fewer than three selected goals, show only the selected goals and an “Добавить цель” button below them. Omit empty goal cards. See the [dark Home preview](design/home-dark.png) for two goals. Show up to five upcoming payments, earliest due first, and link to “Все платежи”.

Use one shared grid with two equal-width columns, consistent outer edges and the same column gap in every row. The favorites panel spans both columns. The daily allowance card including its quick actions and the monthly summary must share top and bottom edges. Keep the approved generous vertical spacing.

Gear buttons beside favorites and savings open their selection dialogs. Allow adding, removing and replacing favorites and choosing which goals appear. Enable drag-and-drop only while editing the corresponding group.

Use six fixed slots. Each unused slot shows a neutral envelope with a centered plus and no visible label, as in the [five-favorite preview](design/home-five-favorites.png). Give the control an accessible name. The plus opens a [searchable picker](design/home-dark-picker.png) of envelopes outside favorites with a “Создать конверт” action.

Selecting a filled envelope opens a [centered details dialog](design/home-dark-details.png) over the entire page, including navigation. Show the balance, linked transaction history and actions “Пополнить”, “Перераспределить” and “Добавить расход”.

The [light](design/home-five-favorites.png) and [dark](design/home-dark.png) Home designs are approved. The [amber warning variant](design/home-dark-amber.png) is under review. It uses a dark surface with an amber icon and left stripe. The approved 14B mark takes precedence over logo variations in previews.

### Modal dialogs

Keep the mint outline and dim the full page, including navigation. Support dismissal via the close button, a backdrop click or Escape. If there are unsaved changes, ask before discarding them. Canceling dismissal preserves the open dialog and all edits.

### Envelopes

Group envelopes under collapsible headings for required, everyday, discretionary, savings and reserve envelopes. Default to cards and remember the user's last choice of cards or list. Show total allocated, unallocated funds, required top-up against the plan and funds in savings. Offer “Создать конверт”, “Распределить” and “Перераспределить”.

Show the icon, name, prominent current balance, monthly plan, spending to date, spending progress and a favorite star on spending cards. Search by name, filter by type, tags, favorites and balance status, and sort by name, balance or custom order.

Prefer compact cards with small envelope icons. Keep the count and total balance visible in each group heading even when collapsed. Combine savings and reserves in one summary line while showing separate balances in the sidebar. Place Baksik beside contextual tips in the summary using a different pose from Home. Both views share the same favorites.

Spending percentages show the share of the monthly plan spent. Goal progress shows how much has been saved toward a target. Opening an envelope here extends the Home dialog with editing, archiving and full movement history.

Keep the [grouped table](design/envelopes-list-v2.png) with numeric spending percentages and progress bars for targets. Use the intermediate card layout with compact spending text in [light](design/envelopes-light.png) and [dark](design/envelopes-dark.png) themes. Keep the balance prominent. Under the name show “Потрачено 0 из 5 000 ₽ · 0%”. Without a monthly plan, show only the balance and spent amount, e.g. “Потрачено 0 ₽”. Omit the denominator and percentage.

For the full overview, stack groups vertically with three equal columns on wide screens. Additional envelopes add rows. Keep incomplete rows left aligned and preserve the size and shape of the shared envelope icon across cards. Use a soft gradient behind Baksik. These refinements supersede the earlier previews where they differ.

Use the [approved group sidebar and cards](design/envelopes-sidebar-v2.png) below the full-width banner. Keep the main navigation at the top. Show “Все” and five groups with balances. Keep group collapse controls in the full overview. Reuse the [Home](design/home-five-favorites.png) banner gradient and spacing between panels. Preserve the existing Envelopes banner height. Use white pictograms on uniform envelope icons and label the combined savings and reserve balance “Отложено”.

The [savings presentation](design/envelopes-savings.png) and [dark everyday cards](design/envelopes-everyday-dark.png) are approved. Keep the thin dark-theme outlines. Both views share the banner, sticky group sidebar and toolbar. Switching views preserves the selected group, search query, filters, sort order and favorites. Preserve each envelope's chosen icon and color across views despite illustration differences.

Keep group backgrounds and equal card dimensions across groups at a given viewport size. Avoid an empty row for optional statuses. The [approved card layout](design/envelopes-inline.png) places status beside the balance and progress beside the target. The two-column detail illustrates card contents only. Retain three columns on wide screens.

Use the approved [light](design/envelopes-overview-light.png) and [dark](design/envelopes-overview-dark.png) overviews as the current references. Wrap names to two lines, then use an ellipsis. Reveal the full name on hover and in details. Show the full amount, reducing its type size only within readable limits. If the warning cannot fit beside the amount, replace its text with a colored icon. Show the explanation on hover or activation.

Use the [approved list spacing](design/envelopes-list-v4.png) with separate spending and goal column headings. The list uses dashes for missing plan and percentage values and keeps actual spending visible. These layout rules supersede earlier previews.

With multiple warnings, advance every eight seconds, pause on hover and offer manual navigation and pause. Hide rotation controls for a single message.

Offer one action to collapse or expand all five fixed groups. Empty groups retain their heading, zero total and “Создать конверт” action. Use tags for custom groupings.

Baksik shows one message. Prioritize negative balances, then shortfalls for upcoming required payments, spending above plan, unallocated funds and finally tips or achievements. Automatically rotate multiple warnings in priority order in the same space. Omit the “Все предупреждения” link.

Remember each group's collapsed state across visits. In edit mode, allow dragging whole groups and reordering envelopes within their own groups. Keep active envelopes with zero balances visible. Omit a hide-zero filter. When a user tries to add a seventh favorite, open a dialog listing the six current favorites and let the user choose which to replace. Canceling keeps the selection intact.

Use the [four approved statuses](design/envelopes-states.png) with icons and labels. Amber indicates a funding gap, berry indicates spending above plan, red indicates a negative balance and green indicates a reached goal. When both overspending and a negative balance apply, prioritize the deficit on the card and show both in details.

Use Baksik with a calculator on Envelopes. In the absence of warnings, show a brief tip based on the current budget if tips are enabled. Otherwise show just the illustration. Turning off tips keeps Baksik and important financial warnings visible. Track artwork in the [dedicated interview round](ROADMAP.md#dedicated-interview-round--baksik-illustrations).

### Create and edit envelopes

Open a centered dialog above the dimmed page. Require a name, type, icon and color. Briefly explain each type and preselect the originating group when applicable. Start with no icon or color selected. Offer a broad curated palette without custom colors. Generate the folded envelope gradient and theme variants from the chosen color. Update the preview as the user edits.

Offer optional linked categories, tags, description and favorite status. Keep monthly planning separate. For savings goals require the target amount and offer a deadline. Follow the [creation and editing rules](BUSINESS_LOGIC.md#envelope-creation-and-editing) for conflicts and type changes. Offer “Создать” and “Создать и пополнить”.

Use two columns with fields on the left and appearance and preview on the right. Offer 40 curated colors grouped by hue. Different envelopes may share an icon and color. Disable both creation actions until all required fields are complete and explain what is missing. Reuse the overview card component in the preview, including its rectangular envelope, proportions, pictogram, gradient, spacing and inline goal progress. Older mockups showing square icons or 24 colors are superseded.

Use the shared searchable icon library for envelopes, categories and accounts. Required, everyday and discretionary envelopes can link multiple scheduled payments, including new ones created from this flow.

Light references include [palette and preview](design/create-palette.png), [icon picker](design/picker-icons.png), [categories](design/picker-categories.png) and [payments](design/picker-payments.png). Review the exact shades and icon set separately.

**Approved dark dialogs.** See [everyday](design/create-everyday-dark.png), [required](design/create-required-dark.png), [savings](design/create-savings-dark.png), [icons](design/picker-icons-dark.png), [categories](design/picker-categories-dark.png) and [payments](design/picker-payments-dark.png).

Show current envelope assignments in the category picker. Select all children when selecting a parent and allow individual exclusions. Show a partial selection when appropriate. Use “Платежи” with a selected count and monthly total. List one-time payments separately. Preserve the draft during payment creation and return to the picker with the new payment selected. If creation of the envelope is canceled, ask whether to retain the new payment without a link.

### Editing and archive review

Prefill the creation form for editing. Show actual spending and the read-only balance in the preview. Offer “Отмена” and “Сохранить изменения”. Confirm [type changes](BUSINESS_LOGIC.md#envelope-creation-and-editing) before applying them. Hide deletion unless the envelope qualifies under [archiving rules](BUSINESS_LOGIC.md#archiving).

Before a type change show today's available amount before and after the change. For an eligible deletion require a short confirmation explaining that deletion is irreversible.

Keep “Архив” and its count at the bottom of the sidebar even at zero. Use a searchable table with archive dates and a restore action. Opening a row shows movement history with filters and links to transaction details. Show a name warning and replacement field only on conflict. In the empty state show “Здесь будут храниться архивные конверты” with Baksik holding a box. Artwork is deferred to the illustration round.

Offer unallocated funds, a single envelope or a split across multiple envelopes for a positive balance. Confirm the full reallocation and archive together. The before/after allowance and multi-envelope option extend the original mockups below.

| Q333 design references | Light | Dark |
| --- | --- | --- |
| Edit | [Light](design/envelope-edit-light.png) | [Dark](design/envelope-edit-dark.png) |
| Type change | [Light](design/envelope-change-light.png) | [Dark](design/envelope-change-dark.png) |
| Remaining funds | [Light](design/envelope-archive-funds-light.png) | [Dark](design/envelope-archive-funds-dark.png) |
| Archive | [Light](design/envelope-archive-light.png) | [Dark](design/envelope-archive-dark.png) |
| Restore | [Light](design/envelope-restore-light.png) | [Dark](design/envelope-restore-dark.png) |

Use the same saved pictogram throughout. Progress fills must match their numeric labels even where the illustrations differ.

## Personal MVP

Use Russian labels, dates in DD.MM.YYYY format and RUB amounts such as 125 000,50 ₽. The eight sections are Home, Accounts, Envelopes, Transactions, Planning, Savings, Analytics and Settings. Place commitments under Planning and categories under Settings.

Home shows total account funds, monthly income and expenses, today's allowance and usage, upcoming payments and warnings, envelope balances, savings progress and recent transactions. Provide quick actions for expense, income, transfer and allocation.

The following views span multiple releases. See the [MVP requirements](PRD.md) for the initial scope.

## What the user needs to see

| View | Key information and actions |
| --- | --- |
| Dashboard | Total funds in accounts, period income and expenses, available budget, savings progress, recent transactions and upcoming bills. |
| Accounts | Drag to reorder within type groups, toggle balance visibility and choose a default account for new transactions. Support cards and list views, both grouped by account type. Show per-account history and a balance chart in details. |
| Today | One shared daily allowance, spent amount, remaining amount, progress and remaining days. Show the excess as a negative balance with a text warning. |
| Monthly plan | Income by source and expenses by category with plan, actual and variance columns. Show potential savings and a separate contribution plan. |
| Envelopes | Show the monthly plan, spending to date, current balance and suggested top-up during allocation. Support manual reallocation and overspending alerts. |
| Goals | Opening balance, contribution plan, actual deposits, withdrawals, closing balance, target and progress. Include a history and optional deadline. |
| Analytics | Period comparisons, annual overview, spending breakdown, income and savings trends. |
| Notifications | Spending warnings, commitment reminders, shortfalls and suggested actions. |

## Plan approval and allowance settings

Allow skipping income setup. For each source, ask for a name and frequency. Make expected amounts optional. Recommend a mode using the [daily allowance rules](BUSINESS_LOGIC.md). Daily and irregular earners can enter receipts later with the original date. Do not prompt them to fill days without entries.

Offer explicit approval from the draft with a warning and show the correction deadline. Keep one-time expense entry accessible after approval. Show the unplanned total and mark newly encountered spending categories as outside the plan.

Offer month-end and payday modes at first use. Calendar mode needs no payout dates. In payday mode start with one date, offer additional payouts and let users select which affect the allowance. Group salary and advance under one source by default. In Settings allow a change effective today, next month or on a chosen date. Show today's available amount in whole rubles on Home and kopecks in details. Show overspending separately when available funds are exhausted.

## Funding suggestions

After an eligible receipt at or above the configurable threshold (default 1,000 RUB), show the receipt, previous unallocated funds, combined available amount and required top-up. Offer “Распределить сейчас” and “Позже”.

Use a dedicated page under Envelopes with top navigation, a return link and a table with collapsible groups. Show envelope, monthly plan, spending, current balance, suggested top-up, editable allocation and projected balance. Offer “Заполнить обязательные” and per-group “Заполнить по плану”. Show how much an override exceeds the suggestion.

Update available funds, draft allocations, remainder, mandatory funding gap, estimated savings capacity and today's available amount before and after the draft. Follow the [financial rules](BUSINESS_LOGIC.md#suggested-envelope-funding).

**Q355 initial previews.** [Receipt](design/allocation-income.png), [initial table](design/allocation-start.png), [required payments](design/allocation-required.png), [complete draft](design/allocation-full.png), [shortfall](design/allocation-shortfall.png) and [confirmation](design/allocation-review.png). Baksik with the calculator is temporary.

**Q356–Q366 accepted behavior.** Use the approved general layout and adjust spacing if necessary during implementation. For spending groups use “Конверт”, “План на месяц”, “Потрачено”, “Сейчас”, “К пополнению”, “Распределить” and “После распределения”. For savings use “План взноса” and “Внесено за месяц” in the plan and activity columns. Omit favorite controls on this page. Suggestions are informational. Users enter amounts manually or trigger group fills. Allow clearing an individual field, resetting a group and resetting all with confirmation. Group fills preserve manually entered values, including explicit zeros, unless the user explicitly chooses to overwrite them.

Keep the available, allocated and remaining totals visible in a compact pinned summary without Baksik as the user scrolls. Highlight a negative draft remainder and the excess in berry and disable the review action. On review, summarize the totals per group. Save draft entries on departure and recheck current balances on return. Offer to resume or start over.

**Q368–Q372 approved previews.** [Light theme](design/allocation-light-v2.png), [over-allocation](design/allocation-overage.png), [pinned summary](design/allocation-sticky.png) and [dark theme](design/allocation-dark.png). These supersede the corresponding Q355 compositions. Confirm distribution using group totals without expandable lists. Use the approved shared palette, icons, typography and spacing when implementing the page. Baksik's final artwork remains part of the dedicated illustration round.

Group planned expenses without envelopes in a separate list. Offer to create an envelope, link an existing one or leave the category unlinked. Show a dash for an envelope without a plan and zero for a fully funded plan. Keep manual funding available in both cases.

For savings, show the existing balance, monthly contribution plan, contributions this month and remaining contribution. See [funding calculations](BUSINESS_LOGIC.md).

## Manual envelope reallocation

Open a centered modal above the dimmed page from “Перераспределить” in the Envelopes toolbar or a specific envelope's details. Preselect the source when launched from its details. Present a searchable envelope selector with five type groups, icons, names and current balances. Allow a positive source envelope to fund one or several destination envelopes or return funds to “Нераспределённые”.

Show an editable amount and “Вся сумма” shortcut, with the amount available for the selected destination accounting for other entered amounts. Provide a control to add a destination and show the total to redistribute. Show current and projected balances for all participants. Preview today's available amount when affected. Use the existing berry feedback and disable confirmation if the total exceeds the source balance. Show required payment due dates and projected shortfalls before confirmation, and changes to savings-goal progress when funds are withdrawn. Use an optional comment and one confirmation for the whole movement. See the [rules](BUSINESS_LOGIC.md#manual-envelope-reallocation).

**Q384–Q388 approved layout and behavior.** Use the single-destination and split-destination compositions in both themes. Render the same form structure in each theme, including the current balance in each selected recipient row, aligned inputs, the same balance preview and totals, and consistent control placement. Place the amber warning and its acknowledgement immediately after the balance and allowance totals and before the comment. The acknowledgement starts unchecked and confirmation remains disabled until selected when required. For many recipients, scroll the content within the modal and keep the total and footer buttons pinned.

Single-destination references in [light](design/reallocation-single-light.png) and [dark](design/reallocation-single-dark.png), split destinations in [light](design/reallocation-split-light.png) and [dark](design/reallocation-split-dark.png). The original warning previews in [light](design/reallocation-warning-light.png) and [dark](design/reallocation-warning-dark.png) have mismatched layouts and are superseded by the shared structure above. Background amounts and envelope color variations are illustrative. Apply actual live balances and identical saved envelope colors throughout the interface.

The revised warning previews in [light](design/reallocation-warning-light-v2.png) and [dark](design/reallocation-warning-dark-v2.png) use the same field order and show the initial unchecked acknowledgement with disabled confirmation. Both are approximations of the shared component's exact geometry.

## Overspending and month-end review

Show the shortfall and funding choices immediately when an expense exceeds its envelope balance. Keep this prompt distinct from the warning for an overdrawn account.

**Envelope deficit coverage (Q389–Q402).** Open a centered “Покрыть дефицит” modal using the shared reallocation form style. When recording an expense, show the affected envelope, expense amount, balance before the expense and amount requiring coverage. Display funding sources in priority order with their saved icons, names, current available amounts and editable contribution inputs. Show savings, reserves and required envelopes under “Другие источники”, with applicable protection and shortfall warnings. Offer “Предложить распределение” to populate a user-editable proposal according to the existing [coverage rules](BUSINESS_LOGIC.md#envelopes-and-commitments). Show the amount covered, remaining deficit and projected balance. Allow partial coverage and provide “Сохранить” and “Покрыть позже” actions during expense entry. Use “Сохранить” for both full and partial coverage. Closing with the X returns to the expense form with its entered data intact.

When one expense affects several negative envelopes, show one dialog with a separate coverage block for each. Provide a direct entry point from Baksik's deficit warning and the affected envelope details to cover an already recorded deficit. In that case the modal displays the current deficit and confirms reallocation only.

**Q398–Q402 approved previews.** Full coverage in [light](design/deficit-full-light.png) and [dark](design/deficit-full-dark.png), partial coverage in [light](design/deficit-partial-light.png) and [dark](design/deficit-partial-dark.png), and three funding sources in [light](design/deficit-multi-light.png) and [dark](design/deficit-multi-dark.png). All states use the same component structure. Use the approved “Сохранить” text in place of “Сохранить с покрытием” shown in the previews. Actual envelope icons, colors, balances and geometry follow the shared components during implementation. The example uses a 3,000 RUB expense, 1,000 RUB envelope balance and 2,000 RUB deficit. Partial coverage applies 1,500 RUB and leaves a 500 RUB deficit.

### Upcoming payment funding (Q403–Q410)

The upcoming payment warning identifies the payment, days remaining, payment amount and unfunded amount. Offer “Пополнить” to open a centered modal using the deficit-coverage layout. Show the linked envelope, due date, payment amount, funds reserved for that payment and the remaining top-up in amber. Reuse the source picker, editable priority-based proposal, additional protected sources and partial funding behavior. Show the projected shortfall, projected envelope balance and change in today's allowance. Keep warnings visible until fully funded. For an unlinked occurrence, show the amount to reserve and offer an optional existing envelope link. If estimated income has a date before the due date, show the expected amount and date in a separate informational area. See the [funding rules](BUSINESS_LOGIC.md#funding-upcoming-payments).

**Q412–Q415 approved previews.** [Light theme](design/payment-funding-light.png) and [dark theme](design/payment-funding-dark.png) use identical form structure. The fictional example shows a mortgage due in five days and a 3,000 RUB funding gap; an earlier estimated salary is shown separately. If several dated receipts are expected before the payment, list them compactly in date order. Hide the informational area when there are none. For an overdue payment, display the elapsed number of days in red, e.g. “Просрочено на 2 дня”. The preview funds the full gap from unallocated money and demonstrates that today's allowance is unchanged when the shortfall was already deducted. Use saved icon colors, actual balances and shared component dimensions during implementation.

Offer review now or later when a month ends. Show income, planned and actual spending, spending variance, income less spending and actual savings contributions. Let users review remaining funds and confirm reallocations. Version 1.0 adds category highlights, savings plan performance, daily overrun counts, outstanding commitments and previous-month trends to this summary.

## Accounts overview

**Q421–Q430 approved behavior.** Provide “Создать счёт”, “Перевести средства” and “Сверить балансы” at the top. Use the existing mint-to-blue gradient banner with temporary Baksik artwork. Show “Всего на счетах” for the headline account total and “Средства в бюджете” for allocation-eligible funds. These are independently configured totals. See [account reporting](PRD.md#account-reporting).

Offer card and table layouts and remember the chosen mode. Group accounts by their type in both modes. Show account name, saved icon and color, current balance, optional bank, account type and a default-account marker where applicable. Use a distinct account card style with shared gradients, corners and outlines. Omit favorite controls and all card-number digits. Let the user conceal balances globally or for an individual account. Concealment is a visual preference independent of account inclusion settings. Show current balances on the overview and place dated balance history and trends in account details.

**Q430 original layout concepts.** [A — ungrouped cards](design/accounts-concept-a.png), [B — grouped cards](design/accounts-concept-b.png), and [C — bank-grouped table](design/accounts-concept-c.png).

**Q431–Q437 approved composition.** Adopt the two-column account cards from B and table structure from C. Group all accounts by type in either view and remove the grouping selector. This supersedes the grouping choices from Q426 and the bank grouping illustrated in C. Show the number of accounts and sum of balances in each group heading. Keep one global balance-visibility eye next to the page title, individual visibility controls, “По умолчанию” and “Вне бюджета” labels. Use fictional accounts with headline funds of 205,000 RUB and budget-eligible funds of 165,000 RUB. Preserve the same saved account icon colors across presentation modes.

**Q438–Q444 approved previews.** Cards in [light](design/accounts-cards-light.png) and [dark](design/accounts-cards-dark.png), type-grouped table in [light](design/accounts-list-light.png) and [dark](design/accounts-list-dark.png). All four show the same three groups and their sums. Align spacing and typography with the approved shared components during implementation.

Use cards on the first visit and remember the selected display mode thereafter. Display groups only when they contain at least one active account. Users may collapse a type group during the current visit, with all groups expanded on the next visit. Keep the “Архив” link at the bottom with the archived account count. The global visibility control conceals all monetary amounts on the overview, including both headline amounts, group totals and individual account balances. The individual controls affect the selected account's displayed balance only.

## Account creation

Explain the difference between correcting the opening balance and adjusting today's balance.

**Q445–Q455 and Q457–Q463 approved behavior.** Use a centered two-column modal, with account data and inclusion settings on the left and shared icon and palette pickers and a live account-card preview on the right. Require a unique active name and show duplicate-name feedback directly below the name field. Show a brief explanation of the selected type. Bank name is optional, with suggestions from the user's previously entered banks, and is omitted for cash accounts. Start the opening balance at zero and allow the user to enter its observed date today or in the past. The user manually chooses the icon and palette color. Disable creation until all required inputs are valid. Show a default-account switch and replace the previous default when a different account is selected. Require one default account whenever active accounts exist.

Provide separate switches “Учитывать в общей сумме на счетах” and “Использовать средства в бюджете”. Both default to enabled for ordinary accounts. For a newly created savings account, default the budget-inclusion switch to disabled while keeping headline inclusion enabled. The user may explicitly enable budget inclusion. Savings accounts may optionally be linked to savings envelopes. Borrowed funds always remain ineligible.

After creating a budget-eligible account with a positive opening balance, offer to distribute the funds through the existing allocation flow, with the option to defer. In the edit dialog prefill saved data, show the current balance in the live preview and offer a separate “Сверить баланс” action. Follow the [account balance rules](BUSINESS_LOGIC.md#accounts-and-reconciliation).

For a newly created budget-excluded savings account with a positive opening balance, offer a separate optional allocation to savings envelopes only. The funds remain outside the everyday budget and the user may defer assignment.

When editing an existing account's budget-inclusion setting, preview the impact on the ordinary budget, affected envelopes and savings assignments before saving. Keep the existing switches when changing account type. See [account inclusion rules](BUSINESS_LOGIC.md#changing-account-inclusion-and-type).

**Q457–Q458 approved previews.** Savings account creation in [light](design/account-create-light.png) and [dark](design/account-create-dark.png), debit account editing in [light](design/account-edit-light.png) and [dark](design/account-edit-dark.png). The creation example shows headline inclusion enabled and budget inclusion disabled by default; the edit example shows a read-only current balance with the reconciliation action. Preview card shape, swatches and icons follow the eventual shared components and curated palette. The dimmed account overview is illustrative.

Automatically mark the first active account as default. When the user deselects or archives the default, offer to select a replacement if another active account exists. If all accounts are archived, designate the next created account as default.

## Return after inactivity

Show elapsed inactivity and reconcile accounts first. For each savings and reserve envelope show its previous amount and require confirmation or correction. Preview the envelopes that will reset, combined savings and reserves and the remaining amount to distribute. Let the user retain unpaid bills and skip missed occurrences in bulk. Offer planning from today. Label missing and partially recorded periods separately.

## Account fields

Require a name, type, color and icon. Default the opening balance to zero. Offer bank name and a comment as optional fields. Omit payment card numbers. Provide independent switches for inclusion in total funds and availability for allocation.

For credit cards, show the credit limit, outstanding debt, own funds, available credit, minimum payment, payment due date and grace period end date.

## Transaction entry

Disable repeat submission while saving. On connection loss, keep the form populated, communicate the uncertain save status and offer a retry that checks the previous result. If another device changed the balance, show current figures and any new shortfall.

Offer income, expense and transfer in quick actions. Expose other event types in their relevant views. Support quick expense entry by amount and category, using visible defaults for account and funding, plus reusable purchase templates.

The expense form requires amount, account, category, funding source and date. Default to today and the current time. Offer a subcategory only when the chosen category has children. Allow unallocated funds as a funding source. For unassigned funds in an outside-budget account, allow “Вне бюджета” as an explicit funding source. A missing category shows “Выберите категорию” and blocks saving. When the funding source is explicitly outside the budget, display “Расход будет учтён в категории без списания из конверта”. Show editable time, comment and multiple tags under additional details. For a split expense, show each line's amount, category and funding source together with the remaining amount to assign.

### Transfer entry (Q483–Q491)

Use a centered modal with account selectors for sender and recipient, current account balances, editable amount, date, time and optional comment. Preselect the default account as sender, or the originating account when entered from account details. Offer an icon button to swap the two account selections. Select distinct active accounts. Allow the current or a past transfer date.

Offer optional commission entry. When a commission is present, let the user select the fee category and the applicable expense funding source. Suggest the category's default envelope when configured. Show current and projected balances for both accounts, including the fee. When a transfer crosses the budget-inclusion boundary, show the relevant choice of moving already assigned savings or other funds and any additional funding selections needed. Start the purpose choice unselected and require the user to select it where applicable. Support a mixed transfer with editable amounts for already assigned savings and other funds, with one saved transfer. When the account balance would become negative, warn the user and require explicit confirmation that the transfer already occurred. Follow the [transfer rules](BUSINESS_LOGIC.md#transfers-between-owned-accounts).

**Q493–Q498 approved previews and refinements.** Ordinary transfer in [light](design/transfer-normal-light.png) and [dark](design/transfer-normal-dark.png), transfer with a fee in [light](design/transfer-fee-light.png) and [dark](design/transfer-fee-dark.png), and transfer of existing savings in [light](design/transfer-savings-light.png) and [dark](design/transfer-savings-dark.png). All variants share the same selectors, amount and time fields, balance preview and footer. The fee example uses a fictional category and envelope label. The savings example shows a selected purpose after user interaction, lower budget-eligible account funds and unchanged savings envelope balances. Apply actual account data and consistent component dimensions during implementation. Mixed-purpose transfer entry is approved and extends the previewed form.

## Categories

Start with an editable preset or an empty list. Presets cover housing, food, transport, health, beauty, clothing, home, pets, leisure, education, communication, subscriptions, gifts, debt payments and other expenses. Income sources include salary, advances, bonuses, cashback, interest, side work, gifts and other income.

Allow two levels. Support creating categories during entry, editing names, icons and colors, reordering, choosing default envelopes, archiving, merging and moving transactions between categories. Apply the same controls to presets.

## History

Search comments. Filter by period, amount, account, category, envelope, transaction type and tags. Sort by date or amount, group by day, week or month and show filtered totals. Support bulk recategorization and export of selected records to Excel or CSV.

Allow editing the amount, date, time, account, category, envelope and comment. Offer the new default envelope when changing categories. Confirm expense deletion. Preview before-and-after values for negative balances, completed periods, affected reserves and linked financial movements. Keep comment edits simple. Version 1.0 adds duplication and 30-day recovery.

## Reports and calendar

Offer Overview, Expenses, Income, Plan vs Actual, Savings, Comparison, Habits and Annual Report tabs. Default to the current budget period. Offer today, yesterday, current and previous weeks, previous budget period, trailing three or six months, current and previous years, all time and custom dates.

Compare adjacent months, the same month across years, quarters, years, arbitrary ranges or multiple months. Show explicit dates. Default to the full previous month and offer a switch to equivalent elapsed dates.

The expense table shows category, amount, share of spending, change in currency and percentage change. Let users hide both change columns. Offer Excel and CSV when report export launches, followed by PDF reports and PNG charts.

Use donut charts for composition, bars for comparisons, lines for trends, cumulative savings charts, daily heatmaps and progress bars. Offer tables alongside charts where useful.

Group the annual report by income source, expense category and goal. Show monthly columns, totals and averages. Allow collapsing groups, switching between plan, actual and variance, highlighting overspending, opening cell transactions and exporting to Excel.

Each tag page shows linked envelopes, savings, spending by category, transactions and dates of use. A separate calendar offers week and month views with planned and actual income and spending, commitments, daily allowances, overspending and zero-spend days. Selecting a day opens its details.

## Example labels

For the [grocery scenario](BUSINESS_LOGIC.md), display “Available in groceries · 3,000 RUB” in the envelope and “Below plan · 8,000 RUB” in the monthly report.

Form layout and empty-state compositions remain open. Review responsive layouts in the [dedicated round](ROADMAP.md#dedicated-interview-round--responsive-design) after all page designs and Baksik illustrations.
