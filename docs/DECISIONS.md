# Decision log

Question numbers refer to the original interviews. Decision IDs stay stable. Follow the [roadmap](ROADMAP.md#personal-mvp-scope-review) for release timing and the [development plan](DEVELOPMENT_PLAN.md) for implementation status.

- [D01 to D59](#budgeting-and-financial-rules) Budgeting and financial rules
- [D60 to D105](#visual-design-and-envelope-workflows) Visual design and envelope workflows
- [D106 to D123](#accounts-and-mvp-scope) Accounts and MVP scope
- [D124 to D155](#history-and-reporting) History and reporting
- [D156 to D188](#settings-planning-and-reviews) Settings, planning and reviews
- [D189 to D215](#palette-icons-and-illustrations) Palette, icons and illustrations
- [D216 to D226](#first-use-architecture-and-deployment) First use, architecture and deployment
- [D227 to D240](#foundation-access-and-shared-interface) Foundation, access and shared interface
- [D241 to D256](#block-4-product-decisions) Block 4 product decisions
- [D257 to D271](#block-4-technical-design) Block 4 technical design

## Budgeting and financial rules

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D01 | Q1–Q6, Q39 | Start with a personal web budget and manual entry. Start fresh so the old workbook serves only as a design reference. A free public service for individuals is the longer-term goal. |
| D02 | Q7–Q9, Q27–Q30 | Separate planning, envelope funding and monthly reporting. Expected income supports planning, while only received funds can be assigned. This keeps purchasing power distinct from spending variance. |
| D03 | Q10–Q16 | Support configurable periods and carryover, one currency per user and negative envelope balances so real purchases can always be recorded. Track recurring debt payments first. *D45 replaces the MVP carryover option.* |
| D04 | Q17–Q23, Q37 | Show one dynamic daily allowance. Exclude required payments by default to avoid suggesting that reserved money is available for everyday spending. |
| D05 | Q24–Q26, Q36 | Use configurable reminders and protected savings suggestions. The owner controls any reallocation. |
| D06 | Q31–Q35 | Suggest funding only required envelopes. Let the owner choose actual savings amounts and vary planned contributions monthly. A goal needs a target and may have a deadline. |
| D07 | Q38 | Support future periods, templates and annual comparisons so the owner can plan across months. |
| D08 | Q40–Q42 | Maintain the agreed 16 English documents. Update affected files after each interview round to preserve decisions across sessions. |
| D09 | Q43–Q48, Q54 | Let users organize and reconcile accounts, distinguish opening funds from income and preserve history through archiving. |
| D10 | Q49–Q50 | Treat a transfer as one linked event. Only its fee represents spending, so moving money cannot inflate expense reports. |
| D11 | Q51–Q53 | Offer optional savings links and credit card tracking. Display total account funds and omit net worth throughout the app so mortgage principal cannot obscure cash balances. |
| D12 | Q55–Q60 | Keep one manually entered expense in history. Lines separate category reporting from envelope funding, with optional defaults for faster entry. |
| D13 | Q61–Q63 | Link refunds to purchases and report them when received. Cash rewards are income. This preserves the timing of both events. |
| D14 | Q64–Q66 | Require explicit confirmation for every scheduled occurrence so forecasts cannot change actual balances. |
| D15 | Q67–Q72 | Support editable history, 30-day recovery, shared tags and filtered exports. Prioritize quick entry, comments and templates. Defer receipt files and Telegram entry. |
| D16 | Q73–Q74, Q76–Q81 | Support configurable periods and category filters. Comparing month-to-date spending with a full prior month makes rapid spending visible. |
| D17 | Q82–Q83 | Remove merchant entry and search from the earlier design. Give users a switch for automatic savings insights. |
| D18 | Q84–Q86 | Suggest removable envelope tags. Show only matching amounts for filtered split purchases to keep rows consistent with totals. |
| D19 | Q87–Q89 | Include an interactive annual report, a weekly and monthly calendar and chart and table views in the product vision. |
| D20 | Q75, Q81.1 | Compare against the full previous month by default to expose spending pace. Offer equivalent dates and optional change columns. |
| D21 | Q86.1 | Support tags on individual expense lines so unrelated purchases stay out of trip totals. |
| D22 | Q90 | Start report exports with Excel and CSV. Add PDF and PNG in a later iteration. |
| D23 | Q91 | Agree on four release stages. Select the personal MVP feature set in a dedicated round. |
| D24 | Q92–Q102 | Approve the [personal MVP](PRD.md) for a complete monthly workflow without a parallel spreadsheet. Include split purchases and defer advanced reporting. |
| D25 | Q103–Q105 | Use eight sections and a dashboard with quick actions. Start with Russian labels, RUB and day-first dates. |
| D26 | Q106–Q107 | Validate locally before moving to a server. Deliver eight working milestones from 0.1.0 through 0.8.0 with tests throughout. |
| D27 | Q108–Q110, Q112–Q114 | Start the new month automatically. Allow deferred review, individual carryover rules and selective copying of plans so daily entry can continue. *See D45 for MVP carryover.* |
| D28 | Q111 | Prompt immediately when an envelope runs short. See D31 for coverage and deferral. |
| D29 | Q115–Q116 | Keep overdue funds reserved and attribute actual spending to payment date while retaining the original obligation. |
| D30 | Q117–Q118 | Confirm edits to completed periods, preserve manual reallocations and support historical account and envelope balances. |
| D31 | Q119–Q124 | Allow immediate multi-source coverage or deferral until final review. Prioritize restoring underfunded commitments on income receipt. |
| D32 | Q125–Q126 | Keep the original plan fixed so funding adjustments cannot conceal overspending. See D34 for the correction window. |
| D33 | Q127–Q128 | Handle account overdrafts separately from envelope deficits. Check allocation integrity in the MVP and expose a summary in version 1.0. |
| D34 | Q129–Q131 | Lock the plan on explicit approval with a brief correction window of roughly two days. Allow later one-time expenses and report unplanned spending separately. |
| D35 | Q132–Q138 | Protect reserved purchases and outstanding commitments. Recalculate the opening allowance on funding changes and subtract today's spending once. |
| D36 | Q139–Q141 | Display whole rubles on Home, retain kopecks in details and offer choices at exhaustion and month end. |
| D37 | Q142 | Offer calendar and payday modes at setup and allow changes to the mode and payment dates as employment changes. |
| D38 | Q143 | Close the correction window exactly 48 hours after approval, regardless of edits. |
| D39 | Q144–Q147 | Include both modes in the MVP. Allow a single payday, optional advances and user-selected income schedules. Include the payout day because receipts can arrive late in the day. |
| D40 | Q148–Q154 | Match actual receipts to expectations, handle timing and amount differences, and apply schedule changes prospectively. Use calendar dates with month-end fallback in the MVP. |
| D41 | Q155–Q156 | Add a custom end date in version 1.0. Protect unfunded commitments through the entire allowance horizon across month boundaries. |
| D42 | Q157–Q162 | Allow optional income sources, undated monthly estimates and separate or aggregated daily receipts. Missing daily entries require no reminder. Users can backdate receipts. |
| D43 | Q163–Q164 | Support manual variable income in the MVP. Add flexible schedules in version 1.0 and historical income suggestions later. |
| D44 | Q165–Q171, Q173–Q174 | Recalculate affected balances and reports. Reverse purchase-specific coverage with a deleted expense and preserve independent movements. Keep income amounts editable. |
| D45 | Q175, Q175.1 | Supersede the MVP carryover settings in D03 and D27. Keep all positive balances in place, including settled bill surpluses. Reallocate manually. |
| D46 | Q176–Q177 | Retain internal change history and preview consequential edits. A user-facing revision history can follow later. |
| D47 | Q172, Q172.1 | For a budget-eligible account, permit deletion only when unallocated funds and the receiving account each cover the full receipt. See D138 for excluded accounts. |
| D48 | Q178 | Base suggested funding on the monthly budget. Account for spending to date and money already available in the envelope. |
| D49 | Q179–Q182 | Group plans by linked category and count actuals regardless of funding source. Preserve unlinked plans and allow manual funding of envelopes without a plan. |
| D50 | Q183 | Compare monthly savings contributions with their own plan so existing savings do not mask an unmet monthly target. |
| D51 | Q184–Q188 | Preserve financial history through archiving and distinguish retrospective opening corrections from current adjustments. |
| D52 | Q189–Q193 | Distinguish reaching a savings target from fulfilling its purpose. Allow surplus, deadline changes and continued saving. |
| D53 | Q194–Q197 | Enforce atomic changes, current balance checks and retry protection. Recover from lost connections without duplicate entries. |
| D54 | Q198 | Require account reconciliation after prolonged inactivity. Users may resume from current balances without reconstructing the missing period. |
| D55 | Q199, Q201, Q201.1 | After 30 days of financial inactivity, reconcile accounts and retain individually verified savings and reserve balances. Reset all other envelopes and redistribute the remainder. |
| D56 | Q202–Q204 | Skip missed events without posting them, distinguish missing data from zero activity and resume planning from today. |
| D57 | Q200.1, Q205.1 | Reuse the standard balance adjustment label. Keep the existing single-account correction flow for active users and omit a separate voluntary full reset. |
| D58 | Q206–Q207, Q209–Q214 | Include Baksik in everyday interactions and use a separate graphic wordmark. Offer manual light and dark themes, balanced density and envelope cards or list view. Review visual proposals as images. |
| D59 | Q208 | Keep Baksik's size and placement and the folded envelope cards. Increase whitespace, explore alternative colors and logo marks, and keep large envelope collections from crowding the dashboard. |

## Visual design and envelope workflows

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D60 | Q208.1, Q215–Q218 | Exclude lavender. Choose colors before logo and layout studies. Let users select three to six favorites and review proportions on wide screens. |
| D61 | Q208.5–Q208.7 | Keep the mint sidebar of variant B and soften the main background to off-white to reduce glare. Echo envelope colors in soft gradients. Derive the dark theme from the approved light palette. |
| D62 | Q208.8 | Approve the initial light palette with a cool off-white background. The dark palette, logo and layout remain open. |
| D63 | Q208.9 | Keep the dark palette and reduce envelope brightness and saturation to improve the visibility of white balances. |
| D64 | Q208.10–Q208.11 | Replace brown with muted raspberry for the dark Leisure example. Keep the white label and balance consistent with adjacent envelopes. |
| D65 | Q208.12–Q208.14 | Use berry for expenses. Pair each envelope color with a pastel light shade and a deeper dark shade so switching themes preserves the selected color. |
| D66 | Q208.15–Q208.16 | Approve the pastel berry Leisure envelope in light mode and retain the revised dark expense color as a working shade. Allow refinements after checking readability in the app. |
| D67 | Q215.4–Q215.6 | Retain the envelope as a budgeting symbol. Show a coin or banknote to avoid an email association while keeping the mark simple and friendly. |
| D68 | Q215.9–Q215.11 | Keep the coin and envelope silhouette from concept 14. Favor petrol and reduce the brightness of the dark theme envelope. Evaluate folds at small sizes before choosing the finish. |
| D69 | Q215.12–Q215.14 | Approve 14B in both themes. Retain the subtle folds and gradient even where they are less visible at small sizes. Keep the deeper teal in dark mode and the gold coin in both themes. |
| D70 | Q215.24 | Pair 14B with Fredoka 700 at normal width for the Nvelope wordmark. Choose typography for the interface separately. |
| D71 | Q219 | Use two columns on desktop Home to keep everyday actions and envelope balances alongside the monthly summary, payment reminders and savings. |
| D72 | Q223–Q227 | Use labeled top navigation with icons and retain wider spacing. Keep incomplete envelope rows left-aligned without stretching cards. Show five transactions and a shortcut to the full history. Section placement remains open. |
| D73 | Q229–Q231 | Extend the navigation bar across the screen. Keep recent transactions easy to scan by showing only category and amount. Reserve dates and other details for Operations. |
| D74 | Q233–Q238 | Use layout Г with a full-width favorites row and more space between panels. Keep warnings above payments. Show up to three user-selected goals and the next five payments. Revisit D72 card sizing while comparing flexible widths and fixed slots. |
| D75 | Q240–Q243 | Align all Home panels on one equal-column grid and match top card heights. Use gear buttons for selection and drag-and-drop for ordering favorites and savings goals. |
| D76 | Q244–Q247 | Keep six fixed slots with a plus on every unused envelope. Retain the approved spacing and proportions. Limit dragging to edit mode to prevent accidental reordering. Open filled envelopes directly for details and actions. |
| D77 | Q248–Q250 | Let users search unpinned envelopes or create one from an empty slot. Center envelope details over Home so users retain context. Omit unused goal slots and offer an add action below the selected goals. |
| D78 | Q252–Q255 | Approve dark Home and retain the mint modal outline. Allow closing via the close button, backdrop or Escape. Confirm before discarding unsaved changes through any of these paths. |
| D79 | Q257–Q263 | Default to envelope cards for recognition. Remember the list option for users who prefer comparing figures. Keep the same five collapsible groups and search controls in both views. |
| D80 | Q264–Q271 | Favor compact cards. Distinguish spending against a plan from progress toward a goal. Separate savings and reserves in the summary and retain group balances when collapsed. Use a distinct Baksik pose for tips. |
| D81 | Q273–Q278 | Approve the grouped table and four status styles. Prioritize a deficit over overspending on cards and keep both visible in details. Use Baksik with a calculator. Disabling tips preserves the mascot and financial warnings. Q277 remains open. |
| D82 | Q277, Q280–Q284 | Use optional budget tips when no warning applies. Persist collapsed groups and support manual group and item ordering in edit mode. Let users choose the favorite to replace at the six-item limit. Keep zero balances visible. |
| D83 | Q285–Q291 | Pair intermediate spacing with compact spending text to keep plan comparisons readable. Omit comparisons without a plan. Keep five fixed types and allow tags for flexibility. Retain empty groups for creation and offer bulk collapse. Show the most urgent warning first, with access to all warnings. *D84 revises warning navigation. D122 sets release timing.* |
| D84 | Q291.1–Q291.3 | Replace the all-warnings link in D83 with automatic rotation to reduce clutter while keeping priority order. Use a soft gradient, uniform envelope icons and three cards per row in vertically stacked groups on wide screens. |
| D85 | Q291.5–Q291.9 | Choose the sidebar to keep group totals visible while browsing. Combine savings and reserves only in the banner. Reuse Home spacing and gradient, keeping the banner height. Let users pause or navigate the eight-second warning rotation. |
| D86 | Q291.14–Q291.19 | Reserve space for status or progress to align cards across groups. Retain group backgrounds and increase list row spacing. Keep the sidebar accessible during scrolling and preserve the user's selection and filters across views. *D87 removes the reserved strip.* |
| D87 | Q291.21–Q291.24 | Supersede the reserved row in D86. Keep equal card dimensions without a blank strip on cards with no status. Approve roomier list rows and consistent dark-theme card outlines across pages. |
| D88 | Q291.25–Q291.27 | Place warnings beside balances and progress beside targets to preserve equal card heights. Use shared 1 px outlines, theme-specific colors and shadows, and matching corner radii across pages. |
| D89 | Q291.29–Q291.33 | Approve both overview themes. Prioritize exact amounts over inline warning text when space is limited. Cap names at two lines and keep full details accessible. Review responsive design across the app after the page and mascot reviews. |
| D90 | Q292–Q301 | Require manual icon and color selection from a curated palette. Generate gradients and theme variants for consistency. Keep funding separate from creation. Require unique active names, confirm category reassignment and preserve history across type changes. |
| D91 | Q302–Q309 | Use a two-column form, 40 palette colors and a shared icon library. Reuse the overview card in the preview. Allow repeated styles and multiple payment links. Retain the empty envelope if funding is canceled. |
| D92 | Q311–Q320 | Review all palette shades in both themes separately. Allow full category inheritance with exclusions. Keep one default per payment and allow splits at posting. Preserve drafts and ask before discarding a newly created payment. |
| D93 | Q321–Q328 | Use current names in movement history. Keep settings history outside the MVP. Preserve balances through type changes, resolve deficits and incompatible payment links first, and retain prior goal history. |
| D94 | Q329–Q333 | Provide a searchable archive. Retain appearance and history while clearing live links. Restore at zero under a unique name. Hide deletion when ineligible. |
| D95 | Q334–Q343 | Preview today's available amount before type changes. Combine split reallocation and archiving in one confirmation. Keep the table-only archive visible at zero, open history from rows, prompt for a replacement name only on conflict and confirm irreversible deletion. |
| D96 | Q344–Q355 | Use a configurable receipt threshold and include earlier unallocated funds. Provide one full-page table with user-triggered group fills, editable amounts and live impact previews. Keep allocation separate from plan changes. Review final mascot artwork later. |
| D97 | Q356–Q366 | Keep suggestions informational and omit favorites. Preserve manual entries during group fills to avoid accidental overrides. Provide explicit resets, a pinned summary, over-allocation validation and saved drafts with refreshed balances on resume. Review totals by group before confirmation. |
| D98 | Q368–Q372 | Approve both revised allocation themes, berry over-allocation feedback, the compact pinned summary and confirmation with group totals only. Apply shared visual components during implementation. |
| D99 | Q373–Q382 | Use a centered reallocation dialog from the overview or envelope details. Allow a single source and multiple destinations, including unallocated funds, reviewed and confirmed together. Show a searchable grouped picker, balance shortcut, projected balances, allowance impact, funding-gap and progress warnings, and an optional comment. |
| D100 | Q384–Q388 | Approve the single and split layouts and amber warning style. Use identical form structure across themes, an initially unchecked required acknowledgement of a payment shortfall, and pinned totals and footer buttons for long forms. |
| D101 | Q389–Q396 | Use the shared modal style for deficit coverage. Display the expense context and editable source contributions, offer priority-based proposals, support partial coverage and deferral, and combine multiple affected envelopes in one dialog. Reopen outstanding deficits from the warning or envelope details. |
| D102 | Q398–Q402 | Approve the coverage modal and partial balance preview. Use “Сохранить” for either full or partial coverage. Group savings, reserves and required envelopes under additional sources with applicable warnings. Closing during expense entry returns to the intact expense draft. |
| D103 | Q403–Q410 | Use an amber payment funding warning and a shared top-up modal with editable source proposals and partial funding. Assign shared envelope funds to unpaid payments in due-date order. Avoid double deduction in the daily allowance, offer optional links for unlinked bills, and show dated expected income as context only. |
| D104 | Q412–Q415 | Approve both payment funding themes. List expected receipts compactly when present, omit the area when empty and show elapsed overdue days in red. |
| D105 | Q416–Q420 | Account for unreserved deficits in allowance-excluded envelopes as available-fund usage until covered. Preserve the existing deduction when an underfunded required commitment becomes a confirmed expense. Forecast using completed recorded days with a three-day minimum and a rolling seven-day window. Advance the horizon after an unreceived payout date without adding expected funds. |

## Accounts and MVP scope

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D106 | Q421–Q430 | Use two account totals, top-level create, transfer and reconciliation actions, cards and table modes, type or bank grouping, and optional visual balance concealment. Identify the default account. Remove account favorites and card digits. Keep current balances on the overview, historical balances in details and existing Baksik artwork temporarily. *D107 fixes grouping by type.* |
| D107 | Q431–Q437 | Choose concept B cards and concept C table composition. Supersede D106's grouping options with fixed account-type grouping in both modes. Show group counts and balance totals, one global eye beside the page title, and badges for default and budget-excluded accounts. |
| D108 | Q438–Q444 | Approve both Accounts overview modes in light and dark themes. Default to cards, expand groups on each visit, omit empty type groups, show the archive count, and conceal every displayed monetary amount with the global eye control. *D122 defers the table to 1.0.* |
| D109 | Q445–Q455 | Use two-column account forms and a live preview, unique active account names, optional reusable bank names, dated opening balances, manual palette and icon selection, and a single default account. Keep new savings accounts outside the budget by default. Offer allocation of eligible positive opening funds and keep balance reconciliation separate from editing. |
| D110 | Q457–Q463 | Approve both account forms and allow explicit budget inclusion of savings accounts with optional envelope links. Accept opening dates today or in the past, show inline duplicate-name feedback and disable creation for invalid required inputs. Require a default account whenever active accounts exist. |
| D111 | Q464–Q466, Q468–Q469 | Assign the first account as default and require replacement on deselection or archiving if another active account exists. On a transfer to an unlinked budget-excluded savings account, release unallocated funds first and allow selection of envelopes for the remainder. Reverse transfers create unallocated funds without income. Q467 remains open pending shared understanding of accounts, categories and envelopes. |
| D112 | Q467.1 | A savings account can serve as the physical storage for multiple savings envelopes. Optional links support comparison of their combined balance with the actual account balance and do not themselves create financial movements. The funding effects of actual transfers remain open. |
| D113 | Q470 | Moving already allocated savings into a budget-excluded savings account preserves the balances of the savings envelopes. Count those funds once as actual savings held outside the budget when reconciling envelope balances, while excluding them from ordinary unallocated funds and the daily allowance. The transfer entry workflow remains open. |
| D114 | Q471–Q473 | Offer an explicit choice between moving existing assigned savings and releasing other funds from the budget. Allow the savings transfer regardless of comparison links, and preserve the assignments on return to an eligible account. Offer direct optional assignment of existing funds in a new excluded savings account to savings envelopes. |
| D115 | Q474–Q481 | Treat pre-existing goal savings as opening balances. Record interest and category expenses on excluded accounts. Allow direct assigned-savings spending and explicit outside-budget spending, with mandatory category validation. Preserve assignments when enabling account inclusion, preview purpose changes when disabling it, retain inclusion choices during type changes, and preserve envelope balances between excluded savings accounts. The additional outside-envelope warning remains to be clarified. |
| D116 | Q482–Q491 | Require category validation and show separate outside-envelope spending feedback. Use a centered transfer form with source defaults, swap, dated amount and optional comment, commission category and funding source, projected balances, conditional budget-boundary options and explicit confirmation of actual overdrafts. |
| D117 | Q493–Q498 | Approve the ordinary, fee and savings transfer forms in both themes. Require an explicit initially unselected purpose where budget treatment differs, suggest the fee category's default envelope, and support mixed savings and other funds in one transfer event. |
| D118 | Q499–Q508 | Reconcile selected accounts together. Record matching checks without financial entries. Let users investigate differences before adjusting balances. Use free funds first and require explicit envelope choices for any remaining shortfall. |
| D119 | Q509–Q512 | Resolve balances and scheduled references before archiving. Allow bulk replacement and preserve history and settings on restoration, subject to active name and default rules. |
| D120 | Q513–Q516 | Reuse filtered transaction history on a dedicated account page. Bring the balance chart forward to the personal MVP so users can trace changes over time. |
| D121 | Q517–Q519 | Include signed ordinary overdrafts in selected account totals. Enforce the opening date as the earliest posting date. Keep balance concealment temporary and local to the overview. |
| D122 | Q499, Q520–Q525, Q527–Q530 | Confirm the [signed reconciliation difference](BUSINESS_LOGIC.md#voluntary-reconciliation). Prioritize one complete monthly workflow over bulk actions, alternative layouts, personalization and extended reporting. Accept the [release assignments and trade-offs](ROADMAP.md#personal-mvp-scope-review). Preserve the account chart and actual savings assignments in the MVP. |
| D123 | Q526 | Limit MVP autofill to required payments and fix the receipt prompt at 1,000 RUB. Defer cross-visit allocation drafts, other group fills and threshold settings to 1.0. Users re-enter interrupted allocations in exchange for simpler draft handling. |

## History and reporting

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D124 | Q531–Q537, Q539–Q540 | Keep allocations and reallocations in envelope histories so the Transactions list shows account activity. Retain envelope filtering for purchases. Load 50 entries at a time and calculate daily and period totals over all matching entries so scrolling does not change totals. |
| D125 | Q538, Q538.1 | Keep corrections and confirmed deletion in the MVP so users can fix entry mistakes and duplicates. Open the prefilled entry form directly from an editable row. Defer a separate details dialog to 1.0. |
| D126 | Q541–Q550 | Focus the numeric amount in a centered expense form. Keep six frequent categories, contextual defaults and live projections visible. Require explicit funding when no default or originating envelope applies. Defer arithmetic input to 1.0. |
| D127 | Q551–Q553 | Start with one purchase line and expand splits on demand. For consecutive expenses keep the account and date while clearing purchase-specific values. Close and refresh after ordinary saves. |
| D128 | Q554–Q557, Q567 | Rank categories by purchase count over 90 days, breaking ties by recency. Fill remaining slots with the user's newest categories. Respect manual funding choices and offer scheduling for future dates. |
| D129 | Q558–Q564, Q566, Q568 | Derive the total from line amounts. Users compare the calculated total to the receipt themselves. Omit a separate total input, receipt matching and remainder shortcut in the MVP. Keep one comment and one paying account. |
| D130 | Q565, Q569, Q572 | Show each expense line separately in Transactions, including repeated categories funded by different envelopes. Link rows visually and retain one account debit. Aggregate by category in analytics. |
| D131 | Q570–Q571 | Open the selected line for editing in the MVP. Allow line removal with projected balances and separate confirmed deletion of the purchase. Version 1.0 opens the entire purchase and highlights the selected line. |
| D132 | Q573–Q576 | Keep the account, timestamp and comment on the purchase. Explain their scope in the line editor and preview both the line and purchase totals to preserve a single consistent debit. |
| D133 | Q577–Q580 | Confirm the chosen deletion scope and simplify a single remaining line to an ordinary expense. Show brief feedback after edits and deletions. Defer adding lines to saved purchases and deletion recovery to 1.0. |
| D134 | Q581–Q588 | Keep receipt entry short with contextual account defaults, optional sources, name-only source creation and live account and unallocated projections. Offer planning for future dates. *Name-only source creation is superseded by D273.* |
| D135 | Q589–Q593 | Let users match receipts to expected payouts or enter them independently. Explain excluded accounts before saving. Keep a single save action for MVP income entry because consecutive receipts are uncommon. Apply the allocation prompt to each qualifying receipt. |
| D136 | Q594–Q600 | Suggest only the nearest open payout for the source. Preselect exact matches with an opt-out. Preserve the original date and scope any revised date to that occurrence. Show the effect of early payment on the allowance. |
| D137 | Q601–Q604 | Use the existing plan-versus-actual comparison for extra income without a separate label. Allow linking and unlinking during edits. Recompute affected payouts from remaining receipts after corrections to avoid duplicate income. |
| D138 | Q605–Q607 | Check excluded receipts against the account's own unassigned funds. Use the reconciliation funding order for reductions. Allow receiving account corrections with budget-boundary checks to avoid charging unrelated funds. |
| D139 | Q608–Q610 | Edit transfers in the existing form and reverse linked fees with the principal. Require account restoration before corrections to keep archived balances at zero. |
| D140 | Q611–Q612 | Restore an archived envelope before changing an expense amount or deleting it to preserve the zero balance. Allow comment edits without envelope restoration. Keep historical categories selectable only as the existing value. |
| D141 | Q613–Q616 | Reopen confirmed monthly reviews when financial results change. Preserve plan approval and manual reallocations. Let users record corrections immediately and require deficit coverage before confirming the review again. Comment-only edits preserve review status. |
| D142 | Q617–Q621, Q626 | Keep payments and three planning tables on one screen. Show the live monthly summary and compare actuals in place. Allow category totals or detailed subcategory planning, with subtotals by spending group. |
| D143 | Q622–Q625 | Include each scheduled payment once in the draft and save draft changes automatically. Allow approval with zero expected income or a warned shortfall because existing funds may cover planned spending. Approval alone never moves cash. |
| D144 | Q627–Q631 | Manage scheduled payments inside their categories. Payments count toward the category target. Preserve an explicit target even when scheduled bills exceed it so the user can see planning errors. Record expenses without a subcategory under the parent. Show all active categories on a blank plan. |
| D145 | Q632–Q633 | Expand income sources to show dated payouts and support monthly estimates. Include every active savings and reserve envelope with its balance, target, planned and actual contribution and a recommendation when dated. |
| D146 | Q634–Q638 | Fill only blank draft fields when copying, preserving explicit zeros. Derive detailed category and scheduled income totals from their components. Keep daily use available during drafting and apply recurring payment revisions prospectively to drafts. |
| D147 | Q639–Q641 | Base dated goal recommendations on the remaining gap and inclusive calendar months. Keep contributions user-controlled. Exclude carryover from the planned remainder and use existing unallocated funds for actual allocation capacity to avoid double deductions. |
| D148 | Q642–Q644, Q647–Q648 | Use the same envelopes, creation form and funding flows in Savings and Envelopes. Summarize assigned balances across accounts once and show monthly inflows and uses. |
| D149 | Q645–Q646 | Let the user designate one reserve as the emergency fund with a fixed MVP target. Ordinary reserves may have no target or deadline, supporting ongoing needs. |
| D150 | Q649–Q653 | Measure monthly savings plan fulfillment by net growth. Exclude transfers within savings and reserves, opening amounts and reconciliation adjustments from combined contributions and withdrawals. Count release to a spending envelope as savings used immediately. Count the purchase as spending when paid. |
| D151 | Q654 | Require an additional confirmation to spend or reallocate emergency funds. Show the outgoing amount, remaining balance and revised target progress before commitment. |
| D152 | Q655–Q656 | Recalculate optional top-ups from each goal's net monthly growth after withdrawals or reallocations. Count an internal move against the source and toward the destination. This preserves overall progress while revealing individual shortfalls. |
| D153 | Q657–Q661 | Use one monthly Analytics page with an actuals summary, expense and income tables and savings performance. Keep the MVP focused on the selected month. |
| D154 | Q662–Q664 | Open matching transactions from actual amounts. Hide plan comparisons for months without a plan. Retain both actual-only and plan-only categories so unexpected spending and unused budgets remain visible. |
| D155 | Q665–Q666 | Open the selected month's envelope history from contributions and usage. Show signed reallocations when any internal savings or reserve movement occurred, even if the net amount is zero. This explains individual progress while keeping inactive months compact. |

## Settings, planning and reviews

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D156 | Q667–Q669, Q674 | Group Settings into profile, budget, expense categories and income sources. Keep the existing Home theme switch as the sole theme control, with a light default and a user preference shared across devices. Keep Russian and RUB fixed in the personal MVP. |
| D157 | Q670–Q673 | Preserve receipts when archiving sources and resolve upcoming payouts first. Apply simple preferences immediately and confirm financial settings after previewing their impact. Defer self-service budget reset to 1.0. |
| D158 | Q675–Q676 | Use a username and password sign-in page with Baksik and a password visibility control. Offer 30-day persistence by choice and a browser session otherwise. |
| D159 | Q677–Q681 | Offer optional four-step setup and an empty Home with direct actions. Skipping starts an empty calendar-mode budget. Let users choose individual category presets and create their own envelopes. *The category preset portion is superseded by D272.* |
| D160 | Q682–Q685 | Keep unallocated funds nonnegative. Require explicit envelope funding for any excess. For empty envelopes offer ordinary deficit coverage with unallocated funds first. Default to unallocated funds before the first envelope exists. Show zero allowance when bills consume the pool and report any shortfall separately. |
| D161 | Q686 | Keep planning and history available after archiving the last account. Require creation or restoration of an account to post actual transactions. |
| D162 | Q687–Q690 | Keep reconciliation focused on the balance difference. Offer direct missing transaction entry and keep history in account details. Show the adjustment preview only for a discrepancy. Reuse the coverage source picker when unallocated funds fall short. |
| D163 | Q691 | Approve the revised [individual reconciliation previews](UI_UX.md#account-reconciliation-archive-and-details) in both themes. |
| D164 | Q693, Q696 | Keep the seven-day chart and current-month history periods independent so users can inspect a different interval without losing their place. Use signed blue amounts to show transfer direction. |
| D165 | Q692, Q694–Q695 | Place the account card beside the chart above the history. Show daily credits and debits, including transfers, to explain balance changes. Keep exact running balances in the history and defer interactive chart tooltips beyond the MVP. |
| D166 | Q697–Q701 | Expect a short personal account archive. Keep the table newest first and defer search beyond the MVP. Preserve read-only history and the balance chart. Confirm restoration and request a replacement name only on conflict. |
| D167 | Q702 | Approve both revised [account archive previews](UI_UX.md#account-archive) for the MVP. |
| D168 | Q703–Q706 | Approve the light Transactions layout. Connect split lines with a bracket and link icon. Show direction between accounts and an unsigned blue amount in general history. Keep signs in individual account history. Expand filters inline to keep results visible. |
| D169 | Q707–Q710 | Emphasize expense entry in dark mode. Apply filters immediately and show their count. Preserve filters and scroll position during edits. Return to the current month on ordinary re-entry so stale filters do not hide transactions. Add Baksik during the illustration review. |
| D170 | Q711–Q715 | Keep category shortcuts in one row and time editing behind a clock beside the date to save space. Use branching arrows for splitting. Compare balances side by side. Keep positive balances neutral to avoid suggesting income and highlight negative values in red. |
| D171 | Q716–Q718 | Approve both ordinary expense themes and the light split form. Limit scrolling to purchase lines so users can compare a long receipt with the live total and save from any row. |
| D172 | Q719–Q723 | Show each envelope once in the split preview to avoid repeating the same balance. Approve the dark split and light income layouts. Use the same clock control for expenses and income. Show the payout checkbox only when a link is possible. |
| D173 | Q724–Q728 | Approve the dark income and inline partial receipt layouts. Leave both remainder choices unset to avoid closing a payout accidentally. Only waiting needs a date. Excess needs no confirmation. Clearing the link removes the comparison immediately. |
| D174 | Q729–Q733 | Use compact selectors and a single comparison table to keep the effect of an edit visible. Identify split lines by count. Warn about shared account changes only when relevant. Require an explicit deletion choice in one dialog to avoid accidental whole-purchase deletion without a second prompt. |
| D175 | Q734–Q739 | Base deletion on the saved transaction and preserve unsaved edits on cancel. Preview the selected impact before confirmation. Skip the scope choice for ordinary expenses. |
| D176 | After Q739 | Prioritize main section layouts. Review dialogs and notifications together later so shared patterns only need one review. |
| D177 | Q740–Q745 | Retain the stacked tables and savings columns. Rework the crowded five-metric banner. Open spending groups by default and keep plan amount borders. Name the previous month on the copy button. See D178 for subtotal editing. |
| D178 | Q746–Q750 | Reserve a full Planning banner for Baksik and move totals to section headings. Omit the calculation disclosure. Keep row spacing provisional. Selecting a subtotal exposes the categories so the user controls how changes are distributed. |
| D179 | Q751–Q754 | Pin the two-figure Planning banner with Baksik so users can see the effect of changes deep in the tables. Keep the planned remainder distinct from unallocated cash. Identify a deficit with both a label and red text. |
| D180 | Q755–Q759 | Approve the dark draft and preserve the layout after approval. Keep the banner anchored to the plan and show actuals in the tables. Floor only the displayed savings capacity at zero to preserve the full deficit. Remove field outlines when corrections close. |
| D181 | Q760–Q765 | Highlight overspending at category level even if other categories offset it. Keep pending income neutral during the month. Hide correction guidance and savings recommendations when edits close. Leave expense entry on Home and Transactions to simplify the approved plan. |
| D182 | Q766–Q771 | Pin separate balance and monthly performance cards so users can compare long-term progress with this month’s result. Give the designated emergency fund its own row. Pair deadlines with recommended monthly contributions and omit progress bars where a reserve has no target. |
| D183 | Q772–Q777 | Pair past results with closing balances for the same month. Preserve overachievement in the label while limiting bar fill. Distinguish losses from missing plans using an empty bar versus no bar. Share one Add action for goals and reserves. |
| D184 | Q778–Q784 | Keep the monthly summaries visible while users compare table totals. Use horizontal separators only. D185 supersedes the initial share bars. Underline actuals on hover to signal the transaction drill-down from D154 while preserving the normal amount colors. |
| D185 | Q785–Q787 | Show percentages alone in both Analytics themes to reduce visual clutter. Distinguish all totals consistently with bold text and subtle shading. |
| D186 | Q788 | Restore the report month and scroll position after inspecting transactions so the user can resume the comparison. |
| D187 | Q789–Q795 | Let Profile and Budget scroll away to make room for long lists. Keep Baksik in Profile. Show payout dates in Budget only for payday mode. Use indented children, edit pencils and counted inline archives. |
| D188 | Q796–Q797 | Approve dark Settings and move from the main desktop layouts to the dedicated envelope palette review. Compare the same 40 choices in both themes before selecting individual shades. |

## Palette, icons and illustrations

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D189 | Q798–Q803 | Preserve all original 40 colors, saturation, grouping and automatic theme variants. Expand by addition so existing choices stay available. The final count remains open. *D191 confirms the final count.* |
| D190 | Q804–Q808 | Keep shades 01–50 and expand the shared palette further. One icon treatment across all colors avoids visual differences caused by outlining only pale swatches. The exact style and final count are open. *D191 settles both questions.* |
| D191 | Q809–Q813 | Use all 80 colors in one 10-column desktop grid so users can compare shades without paging. Keep labels off the grid and reveal names on demand. Use the same thin dark outline around white pictograms on every shade. |
| D192 | Q814–Q817, Q819 | Use one library of 180 icons for all four object types. Scrolling by group avoids maintaining a keyword and synonym index in the MVP. Keep keyword and synonym search for a later release. *D193 reopens the count and D210 approves 482 icons.* |
| D193 | Q820–Q823 | Expand the selection beyond 12 icons per group. Keep the approved line weight, scale and outline. Omit visible icon names and numbers. Revisit the grid after deciding the inventory. This reopens the total in D192. |
| D194 | Q824–Q826 | Choose each group’s size based on its subject matter. Use names and numbers on review sheets so the owner can identify unclear symbols. Keep the picker free of visible icon captions and decide its layout after reviewing all 15 groups. |
| D195 | Q827–Q829 | Approve Home and housing. Check the revised Food and drink silhouettes at envelope size without captions because the picker omits individual labels. Retain a labeled key for review. |
| D196 | Q830–Q832 | Keep Food and drink at 40. Proceed with Transport while revising the three remaining food symbols in place to preserve review numbers. |
| D197 | Q833–Q837 | Limit Transport to 29 icons. Add car sharing, car insurance, a fine, a tow truck and a garage. Leave oil, scooter and helmet out of this group. Keep food slot 39 open pending a recognizable chips symbol. |
| D198 | Q838–Q843 | Use the packet (39A) for chips. Close Food and drink at 40 and Transport at 29. Expand Health and medicine to 32 and review the eight new drawings alongside Beauty and personal care. |
| D199 | Q844–Q848 | Retain the subjects and numbers of the 11 hard-to-recognize symbols. Review new drawings in context on envelopes. Expand Beauty and personal care to 32 and begin Clothing and accessories. |
| D200 | Q849–Q855 | Close Health and medicine at 32. Keep the approved Beauty drawings and revise only 19 and 28–32. Expand Clothing and accessories to 36 and begin Family and children. |
| D201 | Q856–Q861 | Remove toothbrush, cosmetic laser and tanning bed from Beauty and personal care without replacing them. Preserve review numbers so previous feedback still identifies the same drawings. Expand Family and children to 32. |
| D202 | Q862–Q867 | Close Clothing and accessories at 36 and Family and children at 32. Keep one paw slot in Pets and compare alternatives at envelope size. Add eight care symbols to bring Pets to 32. |
| D203 | Q868–Q873 | Use 01A as the single paw in the 32-icon Pets set. Expand Entertainment and hobbies to 36 and begin Travel. |
| D204 | Q874–Q878 | Leave four Entertainment and hobbies slots open for revised artwork. Expand Travel to 32 and begin Education and work. |
| D205 | Q879–Q884 | Remove billiards, quests and dancing. Keep embroidery. Limit Education and work to 31 subjects to avoid duplicating children’s activities across groups. Keep the ski resort slot open for revised artwork. |
| D206 | Q885–Q890 | Use skier 27A for the ski resort. Close Travel at 32 and Education and work at 31. Expand Technology and communications to 32 and begin Finance and banking. |
| D207 | Q891–Q895 | Keep the e-reader, smart speaker and taxes in their existing slots while revising the drawings. Expand Finance and banking to 32 and begin Gifts and celebrations. |
| D208 | Q896–Q901 | Close Technology and communications at 32. Replace the umbrella and coin because the emergency fund was unclear without a caption. Retain one slot for the selected design. Expand Gifts and celebrations to 32 and begin Nature and sports. |
| D209 | Q902–Q908 | Choose the cushion with a ruble (31B) for the emergency fund. Close Finance and banking and Gifts and celebrations at 32 each. Expand Nature and sports to 36 subjects. Compare direct access to all groups against a narrower picker before selecting a layout. |
| D210 | Q909–Q917 | Approve all 482 icons. Choose desktop layout A for direct access to all 15 groups. Keep navigation fixed, omit recent shortcuts and require confirmation so users can try icons without losing their current choice. |
| D211 | Q919–Q925 | Establish Baksik’s turnaround, expressions and character details before illustrating individual scenes. Reuse transparent artwork across themes and one box scene across empty archives. Keep routine forms and confirmations free of mascot artwork. |
| D212 | Q926–Q930 | Keep the forehead markings consistent while allowing small differences in body spots. Use neutral brows for the turnaround and move the tail aside to show the back. Retain the mint stripe and test darker markings. |
| D213 | Q931–Q934 | Keep the darker tone, neutral face and side-curved tail. Vary body markings while preserving the recognizable forehead pair. Review the coat before expressions. |
| D214 | Q944–Q946 | Use the [tenth turnaround](design/baksik-turnaround-v10.png) as the approved character reference. Soft contours separate the forelimbs from the torso while keeping the shoulder continuous in profile. |
| D215 | Q972 | Limit MVP artwork to the [selected placements](ROADMAP.md#baksik-illustrations). One neutral placeholder covers all events and reactions to reduce illustration work while keeping specific messages and actions. |

## First use, architecture and deployment

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D216 | Q992–Q996 | Combine first use with the empty budget and review dialogs and notifications as shared patterns. Move responsive reviews into development so implementation can start after the monthly walkthrough and technical decisions. |
| D217 | Q998–Q1002, Q1004 | Let users skip steps or finish early without losing completed setup data. Preserve the Home layout while hiding the allowance amount and progress until an account exists to avoid implying a zero allowance. |
| D218 | Q1003, Q1006–Q1010 | Keep income entry accessible on empty Home. Create the required first account in context and resume income entry to avoid a second navigation step. Reuse the existing forms during setup. |
| D219 | Q1011–Q1020 | Use [shared dialog and feedback rules](UI_UX.md#modal-dialogs). Separate brief confirmation of a successful save from persistent financial warnings so an unrelated success cannot hide an unresolved issue. |
| D220 | Q1036–Q1041, Q1043 | Keep one modular Django application with PostgreSQL and Docker Compose for local development. Django templates, HTMX, JavaScript and shared CSS components avoid maintaining a separate client and REST contract during the MVP. |
| D221 | Q1042 | Calculate financial results on the server using exact decimals and store money to the kopeck. Recheck balances on save so an earlier preview cannot overwrite concurrent changes. |
| D222 | Q1044–Q1047 | Rely on a trusted administrator for MVP password resets. Restrict admin views to user management, enforce record ownership on every request and temporarily limit failed sign-ins. |
| D223 | Q1048–Q1052 | Keep secrets outside version control, exclude financial details from diagnostics and require HTTPS on the server. Retain daily encrypted backups off the primary server for 30 days. |
| D224 | Q1053–Q1056 | Use pytest for server and financial rules, Playwright for browser workflows and GitHub Actions on push. Verify money calculations independently of browser rendering. |
| D225 | Q1057–Q1060 | Use scheduled Django management commands to keep operations simple. Validate locally, then use Docker Compose, Gunicorn and Caddy on a private Linux VPS. Back up before every update and plan rollback. |
| D226 | Q1061–Q1062 | Close discovery with a documentation review and versioned development plan. Review each working feature block with the owner before starting the next one. |

## Foundation, access and shared interface

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D227 | Block 0.1.0.1 review | Use one branch and one pull request per feature block. The extra review step lets the owner inspect changes and CI results before approving a merge into `main`. |
| D228 | Block 0.1.0.2 planning | Keep the built-in Django `User` model for the MVP. Username-based access fits the existing schema and avoids replacing the user model after initial migrations. |
| D229 | Block 0.1.0.2 planning | Limit further sign-in attempts for 15 minutes after five failures within 15 minutes. Apply the rule to application and admin sign-in. |
| D230 | Block 0.1.0.2 planning | Use a temporary protected landing page to verify access before the shared interface is ready. Refine the existing Baksik sign-in preview before final design approval. *Block 3 replaced the temporary page with the shared interface.* |
| D231 | Block 0.1.0.3 typography review | Use Manrope provisionally for the interface after comparing four typefaces. Reassess it on working screens. Keep Fredoka 700 for the wordmark. |
| D232 | Block 0.1.0.3 palette review | Retain both light and dark palettes for the first in-app review. Reassess the colors in context once the shared interface is in place. |
| D233 | Block 0.1.0.3 desktop review | Approve the [desktop shell](design/desktop-shell-v1.png) with eight top-level links and a separate page header. Mobile navigation remains open. |
| D234 | Block 0.1.0.3 mobile review | Approve [option Б, center](design/mobile-navigation-options-v1.png). A fixed bottom bar keeps four sections within thumb reach. The remaining four require an extra tap on “Ещё”. This resolves the mobile question in D233. |
| D235 | Stage 3.3 owner review | Keep the theme switch and notification bell available in every section on desktop and mobile so users can access them without returning to Home. Keep the month selector on Home. |
| D236 | Public launch planning | Schedule a dedicated load test before opening version 2.0 to the public. Keep capacity testing outside the personal MVP and retain concurrency checks for correctness as each feature ships. Use measurements to guide scaling decisions. |
| D237 | Stage 3.5 design review | Approve the [shared controls](design/shared-controls-v1.png) in both themes. Keep logo 14B. Verify proposed dimensions in the browser. |
| D238 | Stage 3.6 visual review | Approve the revised [dialogs](design/shared-dialogs-berry.png) and [feedback](design/shared-feedback-berry.png). Use berry accents for errors and deletion to match D237. Keep the existing navigation and the feedback behavior in D219. |
| D239 | 0.1.0 planning | Plan a move from CSV to grouped JSON for the icon catalogue. JSON is more verbose but stores groups directly and supports optional metadata such as search keywords. |
| D240 | 0.1.0 planning | Migrate the palette after the icon catalogue. CSV makes it easier to compare colors row by row. Nested JSON matches the theme structure the loader currently builds and keeps both catalogues in the same format. |

## Block 4 product decisions

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D241 | Block 4 interview, question 1 | Require a nonnegative opening balance for every new account. This prevents sign errors but excludes existing overdrafts at setup. Later confirmed overdrafts still follow D121. |
| D242 | Block 4 interview, question 2 | Allow opening amount and date corrections before the first subsequent movement. This fixes entry errors in 0.1.0 while deferring historical recalculation to 0.2.0. |
| D243 | Block 4 interview, question 3 | Normalize account name spacing and ignore case for uniqueness. Preserve display case and distinguish Е from Ё. This prevents accidental duplicates while retaining spelling. |
| D244 | Block 4 interview, question 4 | Use a fixed fourth type, “Другой”, in the MVP. A single shared group keeps setup simple at the cost of custom grouping. |
| D245 | Block 4 interview, question 5 | In each MVP account group, show the default first if present, then the remaining accounts by creation time, newest first. New accounts appear near the top while balance changes and renames leave the order stable. |
| D246 | Block 4 interview, question 6 | Across Nvelope, keep controls for unimplemented features visible and disabled without tooltips. This preserves the intended layout while showing actions that are not yet available. |
| D247 | Block 4 interview, question 7 | Require unique names across all active expense categories and subcategories per owner. This avoids ambiguous labels but requires distinct names even under different parents. |
| D248 | Block 4 interview, question 8 | Subcategories always share the parent color and have individually editable icons. One color per branch keeps future charts consistent. Chart design and drill-down behavior remain open. |
| D249 | Block 4 interview, question 9 | Give each parent category and its subcategories one spending type. This keeps the branch in one planning group but rules out mixed types within it. Historical reporting after a type change remains open. |
| D250 | Block 4 interview, question 10 | Archive a category and its active children together after confirmation. Track which children were archived with the parent so restoration preserves earlier individual archive choices. See [archiving](BUSINESS_LOGIC.md#archiving). |
| D251 | Block 4 interview, question 11 | Allow confirmed deletion of unused active or archived expense categories and subcategories. Never cascade deletion. This allows cleanup while protecting history and dependent records. See [deletion rules](BUSINESS_LOGIC.md#archiving). |
| D252 | Block 4 interview, question 12 | Prepare the full expense category preset catalogue in stage 4.9.1 so the category rules can be tested before first-use integration. Keep the selection interface in block 5. *Superseded by D272 for the MVP.* |
| D253 | Block 4 interview, question 13 | Use a name-based income source style catalogue (stage 4.9.2) with a standard fallback. This supports name-only entry while ensuring every source has an icon and color. Preserve manual choices and saved styles on rename. *Superseded by D273 for the MVP.* |
| D254 | Block 4 interview, question 14 | Require unique active income source names per owner under D243 normalization. Reserve “Без источника” for receipts without a source. Distinct names keep reports readable without icons. |
| D255 | Block 4 interview, question 15 | For the MVP, a single Django service maintains a stored current balance alongside authoritative movements. Faster reads require disciplined writes and read-only verification via `verify_balances`. Revisit the synchronization mechanism in later releases if needed. |
| D256 | Block 4 interview, question 16 | Give each MVP user one automatically created empty personal Budget. Scope financial records, settings, uniqueness and shared locks to it. The extra relationship separates finance from identity and allows later sharing without changing every financial foreign key. Protect budgets from user deletion. See [ownership](ARCHITECTURE.md#personal-budget-ownership). |

## Block 4 technical design

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D257 | Stage 4.1.1.1 | Use BigAutoField (PostgreSQL bigint) for all five new primary keys. This keeps joins compact and follows the project default. Reserve UUIDs for submission keys and archive batches. Sequence values never confer access. |
| D258 | Stage 4.1.1.2 | Store RUB in numeric(12,2) across financial modules. Ten integral digits suffice for the personal budget. Reject overflow before posting. See [money rules](BUSINESS_LOGIC.md#monetary-amounts). |
| D259 | Stage 4.1.1.3 | Use varchar(100) for account, category, subcategory and income source names, varchar(150) for bank names and text with a 1,000-character check for multiline account comments. Enforce [text rules](UI_UX.md#block-4-text-fields) without silent truncation. |
| D260 | Stage 4.1.1.4 | Use empty strings for optional ordinary text and SQL NULL for meaningful absence or inheritance. Preserve explicit financial zeros. See [missing values](DATABASE.md#missing-values). |
| D261 | Stage 4.1.1.5 | Store fixed account, expense and movement types as readable varchar(32) codes. Use Django TextChoices and matching PostgreSQL checks. Require explicit manual type selection. See [codes](DATABASE.md#fixed-types). |
| D262 | Stage 4.1.1.6 | Store stable icon and color IDs referencing the existing JSON catalogues. This avoids copying artwork. Django verifies membership and PostgreSQL checks [ID formats](DATABASE.md#style-identifiers). |
| D263 | Stage 4.1.1.7 | Keep calendar dates independent of technical timestamps. Use DATE for opening balances and TIMESTAMPTZ for audit fields. See [field rules](DATABASE.md#dates-and-times). D266 defines the budget time zone. |
| D264 | Stage 4.1.1.8 | Approve the [five-table schema](BLOCK_4_DESIGN.md#physical-schema) and types, subject to the four provisional fields. Share one abstract TimestampedModel for identical audit fields. Keep other fields local to avoid multiple inheritance. *D267 through D269 confirm the provisional fields.* |
| D265 | Stage 4.1.2 | Use synchronous Django post_save with an outer transaction covering user and budget creation. Keeping provisioning in Django requires explicit transaction coverage for each supported entry point. See [integration details](BLOCK_4_DESIGN.md#provisioning-decision-for-42). |
| D266 | Stage 4.1.3 | Use a validated IANA zone per budget, initially Europe/Moscow. This keeps the financial calendar stable across devices and travel. See [calendar rules](BUSINESS_LOGIC.md#budget-calendar). |
| D267 | Stage 4.1.4 | One Budget.revision protects linked writes at the cost of occasional unrelated conflicts. Keep stale forms open and preserve input until the user decides. Reassess for shared budgets or frequent false conflicts. See [revision rules](BLOCK_4_DESIGN.md#budget-revision). |
| D268 | Stage 4.1.5 | Protect account creation with a per-budget UUIDv4 key and SHA-256 digest on Account plus a disabled submit button while pending. This preserves five tables but ties retry records to account lifetime. Reconsider a separate Submission table in 0.2.0. |
| D269 | Stage 4.1.6 | Use one fresh UUIDv4 per category archive action. This identifies the exact group to restore without a history table. Preserve earlier batches and clear both archive fields on restoration. |
| D270 | Stage 4.1.7 | Reuse D243 name normalization for expense categories and subcategories on creation, rename and restoration. Share normalization across accounts, categories and income sources while keeping uniqueness separate per catalogue and budget (D247, D254). |
| D271 | Stage 4.1.8 | Serialize MVP financial writes per budget. Lock Budget first, then affected rows in ascending ID order within each table. This simplifies revision and balance consistency at the cost of parallel writes within one budget. Revisit for shared budgets. Keep verification read-only. |
| D272 | Stage 4.9.1 owner review | Defer expense category presets until after the personal MVP, with future timing and catalogue composition open. Users create their own categories and subcategories from an empty list during optional setup or in Settings. Preserve manual creation, inheritance and all catalogue integrity rules. Keep income source styling suggestions under D253. This simplifies onboarding and avoids maintaining a proposed list before user needs are established. *Income source styling was later revised by D273.* |
| D273 | Stage 4.9.2 owner review | Create income sources manually in the MVP. Start with an empty name and no selected icon or color, matching account creation. Require all three fields before saving and display a neutral question-mark preview while styling is incomplete. Keep saved style on rename and restoration. Defer the automatic name-based style catalogue and fallback. This makes source creation consistent with account and category creation. |
| D274 | Stage 4.10.1 owner review | Reuse the existing neutral Baksik as a placeholder on the right of the Settings Profile card in both themes. Defer only dedicated Profile artwork, keeping illustration work within the MVP scope (D215). |
| D275 | 0.1.0 owner review | Close 0.1.0 after blocks 1–4. Move the optional four-step first-use walkthrough to 0.8.0 so users can try the complete MVP workflow, including allowance settings. Users can already set up accounts and catalogues directly. The timing of the initial Home screen remains open. *Home timing resolved by D276.* |
| D276 | 0.2.0 owner review | Deliver the first Home screen immediately after income and expense entry in 0.2.0. Give users account balances, recent movements and direct actions as soon as they can record transactions. Keep the full dashboard and reports in 0.7.0. |
| D277 | 0.2.0 posting interview | When an expense would overdraw an ordinary account, let users record missing income from the expense form and return to the populated draft with a fresh preview. Also allow explicit confirmation of the projected negative balance so users can record a purchase that already happened. |
| D278 | 0.2.0 posting interview | Save missing income independently of the expense draft. Canceling the expense keeps the receipt and its balance effect because the money was already received. |
| D279 | 0.2.0 posting interview | Show current account balances by default. Reserve historical balances for analytics and explicit balance inquiries by date. Backdated entries update history, but only a projected negative balance today triggers overdraft confirmation. This supersedes the default running balances in D106 and D165. |
| D280 | 0.2.0 posting interview | When adding missing income from an expense, prefill the paying account and expense date. Require manual time entry so the receipt reflects when the money arrived. |
| D281 | 0.2.0 posting interview | Default a new standalone income or expense form to the current date and time. Changing the date preserves the displayed time, including manual edits. Users can adjust the time independently. D280 governs missing income opened from an expense. |
| D282 | 0.2.0 posting interview | After saving an expense and adding another, keep the account and date (D127). Use the current time for today and the previous purchase time for a past date to simplify entering older receipts. Allow manual time changes in both cases. |
| D283 | 0.2.0 posting interview | Allow any time on today’s date for both income and expenses, including a time later than now. Apply the future-date restriction by calendar date. |
| D284 | 0.2.0 posting interview | Apply income and expenses dated today to the account balance once, immediately on save, even when the recorded time is later today. Keep the entered time in history. This keeps the displayed balance consistent with all saved movements through today. |
| D285 | 0.2.0 posting interview | Save separately entered income and expenses without duplicate warnings, even if all fields match. A retry of the same submission still posts once. |
| D286 | 0.2.0 posting interview | Let users create a category directly from the expense form, including when the list is empty. Select the saved category automatically and preserve all other draft values so users can finish the purchase without retyping it. |
| D287 | 0.2.0 posting interview | Let users create an income source from the income form. Select it on save and preserve all other draft fields, as for expense categories (D286). Keep the source optional so users can record a receipt without creating a catalogue entry. |
| D288 | 0.2.0 posting interview | Save categories and income sources independently of the transaction draft. If users cancel the transaction, keep the saved entry in Settings for reuse. |
| D289 | 0.2.0 posting interview | When a name entered during inline category creation matches an active category or subcategory in the same budget (D247, D270), offer to select that entry directly. This saves a separate search and preserves the expense draft (D286). |
| D290 | 0.2.0 posting interview | When a category or income source search has no results and the user chooses to create an entry, copy the search text into the editable name field to save retyping. This refines D273 for creation from search. |
| D291 | 0.2.0 posting interview | Reuse the Settings category and subcategory switch during expense entry. When switching to a subcategory, preserve the current name, including edits to a prefilled search term, to avoid retyping. |
| D292 | 0.2.0 posting interview | Extend first-account creation from income (D218) to expense entry. Open account creation from the expense draft, select the saved account automatically and preserve every other expense field so the user can finish the purchase without retyping it. |
| D293 | 0.2.0 posting interview | When creating the first account from an income or expense draft, default the opening date to the transaction date. Allow an earlier opening date and preserve the draft date. This keeps backdated entries valid under D121. |
| D294 | 0.2.0 posting interview | Adapt the first account’s opening balance hint to the chosen date. For the transaction date ask for the amount before the transaction. For an earlier date ask for the balance on the opening date. This helps users avoid counting the first transaction twice. |
| D295 | 0.2.0 expense mockup review | Keep the approved mobile expense actions. Place Cancel and Save side by side, with Save and add another on a separate full-width row so the full label fits. |
| D296 | 0.2.0 income mockup review | Approve the laptop and phone income forms in both themes. Highlight the amount in green, keep the source optional and preview the account balance after receipt. Use Cancel and Save in one row (D135). |
| D297 | 0.2.0 stage 2.1 | Choose option B. Store the purchase debit in AccountMovement and its category and amount breakdown in ExpenseLine from 0.2.0. The extra table and consistency check let 0.3.0 support multiple lines without relocating existing category references. Use a separate Submission table for posting retries (D268). |
| D298 | 0.2.0 Home interview | Until the daily allowance is available, show “Всего на счетах” in the Home banner using today’s existing account total. Keep individual balances in Accounts and reserve the favorites area for envelopes. This clarifies D276 and avoids a temporary account grid. |
| D299 | 0.2.0 Home interview | Show income, spending and their difference for the selected month. The banner already shows today’s account total (D298), so the third row shows the monthly result without repeating that balance. |
| D300 | 0.2.0 Home interview | Show the five latest transactions from the selected month so recent activity matches the monthly summary. If fewer than five exist, show only those entries. |
| D301 | 0.2.0 Home interview | Keep recent transactions compact as in the approved Home design. Each row shows only an icon, a name and an amount. This clarifies D73 for both income and expenses. |
| D302 | 0.2.0 Home interview | Show “Доход” for receipts without a source in recent activity on Home. This short display label leaves the source empty and preserves the “Без источника” grouping in reports (D254). |
| D303 | 0.2.0 Home interview | Open a read-only transaction details dialog from recent activity so users can inspect a transaction without leaving Home. This changes D125 for Home only. Editable rows in Operations still open the prefilled form. |
| D304 | 0.2.0 Home interview | Keep the D303 dialog read-only until the History block. Then add “Редактировать” and “Удалить” so users can correct transactions from Home using the same rules as Operations. |
| D305 | 0.2.0 Home interview | Open “Все операции” for the month and year selected on Home so users can continue reviewing the same period without selecting it again. |
| D306 | 0.2.0 Home design review | Use the [approved layouts](UI_UX.md#initial-home-in-020) with the original 18-savings.png in both themes. Enlarge the mascot without increasing the banner height. Keep the three empty sections in place to preserve the dashboard layout until envelopes, savings and payments ship. |
| D307 | 0.2.0 transfer interview | Offer the same transfer dialog on Home, Accounts and Transactions so users can record a transfer without switching sections. Add the account-specific shortcut with account details. |
| D308 | 0.2.0 transfer interview | A transfer requires two distinct active accounts. Keep the transfer button visible but disabled on Home, Accounts and Transactions when fewer than two accounts are active. |
| D309 | 0.2.0 transfer interview | Starting from an account card or its details takes precedence over the default sender. General actions use the default account. With exactly two active accounts, preselect the other one as recipient. With more than two, require manual recipient selection. |
| D310 | 0.2.0 transfer interview | Keep “Есть комиссия” off by default so ordinary transfers need no fee fields. Turning it on reveals the fee amount and expense category. Add envelope funding in 0.3.0. |
| D311 | 0.2.0 transfer interview | A transfer fee has no expense category. Count it once as spending linked to the transfer. In 0.2.0, enabling the fee reveals only its amount. This supersedes the category and category-based envelope suggestions in D116, D117 and D310. |
| D312 | 0.2.0 transfer interview | Show one history entry per transfer. Display any fee directly below the transfer amount within that entry. Count the fee once in total spending without adding a separate expense row. |
| D313 | 0.2.0 transfer interview | Match general history on Home. Show a transfer only if it is among the five latest transactions of the selected month. Show the sending and receiving accounts in order, display the amount in blue without a sign and put any fee directly below it. D301 still applies to income and expenses. |
| D314 | 0.2.0 transfer interview | Reuse income and expense date and time rules for transfers. Default to the current budget date and time, preserve the editable time on date changes, reject future dates and apply transfers immediately even for a later time today. |
| D315 | 0.2.0 transfer design review | Use the eight [approved transfer previews](UI_UX.md#transfer-entry-q483q491) for laptop and phone in both themes. They supersede the earlier ordinary and fee forms for 0.2.0. |
| D316 | 0.2.0 transfer schema review | Link two principal movements and an optional fee through one [transfer record](DATABASE.md#transfer-storage-in-stage-31-d316). This keeps signed balance reconstruction intact and preserves mandatory categories for purchases. The trade-off is cross-row validation. Transfer submissions identify the transfer itself. |
| D317 | 0.2.0 reconciliation review | Defer the “После корректировки” section in D162–D163 to 0.3.0. The two balances and signed difference already show the effect on the account. Keep the optional comment and save action. |
| D318 | 0.2.0 reconciliation review | Open the existing expense, income or transfer form with the reconciled account preselected. Leave the amount blank because several transactions may explain one discrepancy. After each save, return to reconciliation with the observed balance intact and recalculate the difference. |
| D319 | 0.2.0 reconciliation review | Transactions saved during reconciliation are independent of the review. Canceling keeps those transactions, discards the pending adjustment and leaves the last reconciliation date unchanged. |
| D320 | 0.2.0 reconciliation design review | Use the eight [approved reconciliation previews](UI_UX.md#account-reconciliation-archive-and-details) for matches and discrepancies on laptop and phone in both themes. They supersede the D163 layouts for 0.2.0. |
| D321 | 0.2.0 reconciliation schema review | Keep one [reconciliation record](DATABASE.md#reconciliation-storage-in-stage-32-d321) per confirmed check, including matches. Link an optional signed adjustment in the existing journal. This preserves both balances and the check history without duplicating the difference or last check date on the account. |
| D322 | 0.2.0 account scope review | Omit the standalone account page from the MVP. Selecting a card opens Transactions filtered to that account. Move the balance chart to Analytics. This keeps search and history on one screen and supersedes earlier account page navigation and chart placement. |
| D323 | 0.2.0 account archive review | Allow permanent deletion of an account with no transactions so accidental accounts do not clutter the archive. Accounts with transactions can only be archived to preserve history, even when the balance is zero. |
| D324 | Stage 3.3.1 | An opening entry alone does not count as account use. Allow permanent deletion after warning about the opening amount, even when positive. Preserve accounts with any later movement or confirmed reconciliation. Enforce zero balance for archived accounts in PostgreSQL. |
