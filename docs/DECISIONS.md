# Decision log

Accepted decisions from the product interview. Question numbers refer to the original rounds.

| ID | Questions | Decision and rationale |
| --- | --- | --- |
| D01 | Q1–Q6, Q39 | Start with a personal web budget and manual entry. Start fresh so the old workbook serves only as a design reference. A free public service for individuals is the longer-term goal. |
| D02 | Q7–Q9, Q27–Q30 | Separate planning, envelope funding and monthly reporting. Expected income supports planning, while only received funds can be assigned. This keeps purchasing power distinct from spending variance. |
| D03 | Q10–Q16 | Support configurable periods and carryover, one currency per user and negative envelope balances so real purchases can always be recorded. Track recurring debt payments first. |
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
| D27 | Q108–Q110, Q112–Q114 | Start the new month automatically. Allow deferred review, individual carryover rules and selective copying of plans so daily entry can continue. |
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
| D47 | Q172, Q172.1 | Permit deletion only when unallocated funds and the receiving account each cover the full receipt. This allows duplicate removal without creating a deficit. |
| D45 | Q175, Q175.1 | Supersede the MVP carryover settings in D03 and D27. Keep all positive balances in place, including settled bill surpluses. Reallocate manually. |
| D46 | Q176–Q177 | Retain internal change history and preview consequential edits. A user-facing revision history can follow later. |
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
| D60 | Q208.1, Q215–Q218 | Exclude lavender. Choose colors before logo and layout studies. Let users select three to six favorites and review proportions on wide screens. |
| D61 | Q208.5–Q208.7 | Keep the mint sidebar of variant B and soften the main background to off-white to reduce glare. Echo envelope colors in soft gradients. Derive the dark theme from the approved light palette. |
| D62 | Q208.8 | Approve the [light palette](design/light-palette.png) with a cool off-white background. The dark palette, logo and layout remain open. |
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
| D83 | Q285–Q291 | Pair intermediate spacing with compact spending text to keep plan comparisons readable. Omit comparisons without a plan. Keep five fixed types and allow tags for flexibility. Retain empty groups for creation and offer bulk collapse. Show the most urgent warning first, with access to all warnings. |
| D84 | Q291.1–Q291.3 | Replace the all-warnings link in D83 with automatic rotation to reduce clutter while keeping priority order. Use a soft gradient, uniform envelope icons and three cards per row in vertically stacked groups on wide screens. |
| D85 | Q291.5–Q291.9 | Choose the sidebar to keep group totals visible while browsing. Combine savings and reserves only in the banner. Reuse Home spacing and gradient, keeping the banner height. Let users pause or navigate the eight-second warning rotation. |
| D86 | Q291.14–Q291.19 | Reserve space for status or progress to align cards across groups. Retain group backgrounds and increase list row spacing. Keep the sidebar accessible during scrolling and preserve the user's selection and filters across views. |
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
| D106 | Q421–Q430 | Use two account totals, top-level create, transfer and reconciliation actions, cards and table modes, type or bank grouping, and optional visual balance concealment. Identify the default account. Remove account favorites and card digits. Keep current balances on the overview, historical balances in details and existing Baksik artwork temporarily. |
| D107 | Q431–Q437 | Choose concept B cards and concept C table composition. Supersede D106's grouping options with fixed account-type grouping in both modes. Show group counts and balance totals, one global eye beside the page title, and badges for default and budget-excluded accounts. |
| D108 | Q438–Q444 | Approve both Accounts overview modes in light and dark themes. Default to cards, expand groups on each visit, omit empty type groups, show the archive count, and conceal every displayed monetary amount with the global eye control. |
| D109 | Q445–Q455 | Use two-column account forms and a live preview, unique active account names, optional reusable bank names, dated opening balances, manual palette and icon selection, and a single default account. Keep new savings accounts outside the budget by default. Offer allocation of eligible positive opening funds and keep balance reconciliation separate from editing. |
| D110 | Q457–Q463 | Approve both account forms and allow explicit budget inclusion of savings accounts with optional envelope links. Accept opening dates today or in the past, show inline duplicate-name feedback and disable creation for invalid required inputs. Require a default account whenever active accounts exist. |
| D111 | Q464–Q466, Q468–Q469 | Assign the first account as default and require replacement on deselection or archiving if another active account exists. On a transfer to an unlinked budget-excluded savings account, release unallocated funds first and allow selection of envelopes for the remainder. Reverse transfers create unallocated funds without income. Q467 remains open pending shared understanding of accounts, categories and envelopes. |
| D112 | Q467.1 | A savings account can serve as the physical storage for multiple savings envelopes. Optional links support comparison of their combined balance with the actual account balance and do not themselves create financial movements. The funding effects of actual transfers remain open. |
| D113 | Q470 | Moving already allocated savings into a budget-excluded savings account preserves the balances of the savings envelopes. Count those funds once as actual savings held outside the budget when reconciling envelope balances, while excluding them from ordinary unallocated funds and the daily allowance. The transfer entry workflow remains open. |
| D114 | Q471–Q473 | Offer an explicit choice between moving existing assigned savings and releasing other funds from the budget. Allow the savings transfer regardless of comparison links, and preserve the assignments on return to an eligible account. Offer direct optional assignment of existing funds in a new excluded savings account to savings envelopes. |
| D115 | Q474–Q481 | Treat pre-existing goal savings as opening balances. Record interest and category expenses on excluded accounts. Allow direct assigned-savings spending and explicit outside-budget spending, with mandatory category validation. Preserve assignments when enabling account inclusion, preview purpose changes when disabling it, retain inclusion choices during type changes, and preserve envelope balances between excluded savings accounts. The additional outside-envelope warning remains to be clarified. |
| D116 | Q482–Q491 | Require category validation and show separate outside-envelope spending feedback. Use a centered transfer form with source defaults, swap, dated amount and optional comment, commission category and funding source, projected balances, conditional budget-boundary options and explicit confirmation of actual overdrafts. |
| D117 | Q493–Q498 | Approve the ordinary, fee and savings transfer forms in both themes. Require an explicit initially unselected purpose where budget treatment differs, suggest the fee category's default envelope, and support mixed savings and other funds in one transfer event. |
