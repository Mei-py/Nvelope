# Nvelope development plan

Version 0.1.0 is complete. Blocks 1–4 merged in PRs #1–#5. See the [verification results](TESTING.md#version-010-verification). Version 0.2.0 is complete. The next milestone is 0.3.0, covering envelopes and funding. See [verification](TESTING.md#version-020-local-verification). The optional first-use walkthrough moves to 0.8.0 ([D275](DECISIONS.md)). An approved mockup describes a design. Verify working behavior separately.

## How to deliver a block

Work through each numbered block in dependency order. A block ends with working behavior, tests, updated English documentation and a demonstration to the owner. Report the checks performed, failures and remaining gaps. Wait for the owner's review before starting the next block (Q1061). Check laptop and mobile layouts as each page is built. Keep the [release boundaries](ROADMAP.md#personal-mvp-scope-review) visible during review.

Use [engineering rules](ENGINEERING.md) throughout. The [verification scenarios](TESTING.md) cover multiple releases. Select cases by release and add a regression test when a defect is fixed.

## 0.1.0 · Foundation, accounts and catalogues

1. **Project skeleton.** Create the Django project, local PostgreSQL service, Docker Compose configuration, environment example without credentials, migration path and health check. Set up pytest and Playwright smoke tests and GitHub Actions on push. Verify startup from a fresh checkout, database persistence across restarts and the test workflow. Record the commands actually run.
2. **Access.** Implement [sign-in](UI_UX.md#sign-in-and-first-use), sign-out, password changes, admin-managed users and reset, session choices and temporary throttling. Test two users, protected URLs, form submissions and fragments. Verify no finance models appear in admin. Block 3 replaced the temporary protected page (D230) with the shared interface.
3. **Shared interface.** Build the page shell, navigation, two themes, reusable fields, dialogs, feedback, shared palette and icon picker. Review actual-size typography and accessibility with the owner. Verify user preferences persist and financial data starts empty.
   - **Stage 3.9 (D239).** The [icon catalogue](../shared/icons.json) now stores 482 icons in 15 ordered groups. The [loader](../shared/icons.py) reads these groups directly. IDs, names, SVG paths and display order match the previous CSV catalogue.
   - **Stage 3.10 (D240).** The [palette](../shared/palette.json) stores all 80 colors in display order with nested light and dark shades. Keep IDs as two-digit strings so saved selections retain leading zeros.
4. **Accounts and categories.** Follow the [stage plan](#block-4-stages) for personal budgets, accounts, dated opening movements, expense categories, income sources and both catalogues.

**Home delivery.** The first Home screen follows income and expense entry in 0.2.0 (D276). The full dashboard and reports follow in 0.7.0.

### Block 4 stages

Stage 4.1 [technical design](BLOCK_4_DESIGN.md) is complete and approved (D257-D271). Stage 4.2 has separate owner reviews for budgets (4.2.1) and account storage (4.2.2). Use one branch from main and one PR. Start each stage only on the owner's instruction. Report changed files, checks, gaps, a short lesson and manual verification steps in Russian. Wait for review before continuing. Obtain explicit approval for commits, push and PR creation. Review Actions together. The owner merges.

Django modules: `budgets` (Budget), `accounts` (Account, AccountMovement) and `categories` (ExpenseCategory, IncomeSource). Keep access and shared controls in their existing modules. Follow [ownership](ARCHITECTURE.md#personal-budget-ownership), [financial rules](BUSINESS_LOGIC.md), [schema](DATABASE.md) and [verification scenarios](TESTING.md). Build tests and update English documentation at each stage.

| Stage | Work and review criteria |
| --- | --- |
| 4.1 | **Accepted.** Approved the five-table schema, provisioning policy, financial calendar, revision and retry controls, archiving, name normalization and budget-first locking. |
| 4.2.1 | **Accepted.** Personal Budget, protected ownership, backfill, financial calendar and initial revision. See [checks](TESTING.md#personal-budgets-d256). |
| 4.2.2 | **Accepted.** Account and AccountMovement storage, exact amounts, dated openings, budget-scoped indexes and constraints. See [migration and concurrency checks](TESTING.md#account-storage-422). |
| 4.3 | **Accepted.** Atomic account creation with dated opening, type defaults, default selection, revision checks and safe retries. See [service tests](TESTING.md#account-creation-service-43). |
| 4.4 | **Accepted.** Account summaries, private bank suggestions, edits, default replacement, signed inclusion previews, opening corrections and read-only diagnosis. See [checks](TESTING.md#account-edits-and-reporting-44). |
| 4.5 | **4.5.1 through 4.5.7 accepted.** See [desktop previews](UI_UX.md#accounts-overview), [account dialogs](UI_UX.md#account-creation) and [mobile previews](UI_UX.md#mobile-account-previews). |
| 4.6 | **Accepted.** Account overview. Keep future controls visible and disabled without tooltips (D246). |
| 4.6.1 | **Accepted.** The authenticated account view supplies the owner's overview. |
| 4.6.2 | **Accepted.** Render the desktop summary, groups, counts, totals, cards, archive count and empty state. |
| 4.6.3 | **Accepted.** Collapse groups and conceal all or individual amounts for the current overview visit. |
| 4.6.4 | **Accepted.** Responsive account overview in both themes, including long names and large balances. |
| 4.6.5 | **Accepted.** Checked independent totals, owner isolation, desktop and mobile navigation, and empty and populated layouts in both themes. |
| 4.7 | **Accepted.** Account creation and editing. Follow the [approved dialogs](UI_UX.md#account-creation). |
| 4.7.1 | **Accepted.** Creation fields, switches and draft validation. |
| 4.7.2 | **Accepted.** Manual icon and color selection, private bank suggestions and live card preview. |
| 4.7.3 | **Accepted.** Save accounts, confirm explicit default replacement during creation, refresh the overview and prevent duplicates on retry. |
| 4.7.4 | **Accepted.** Edit account details, confirm default replacement and preview changes to both inclusion settings. The current balance is read-only. |
| 4.7.5 | **Accepted.** Correct the initial amount and date with a signed preview of both totals. Preserve the existing opening movement. |
| 4.7.6 | **Accepted.** Preserve drafts, warn before refreshing and safely retry after failed validation or an unknown save result. Verify concurrent edits across two tabs. |
| 4.7.7 | **Accepted.** Adapt account dialogs and confirm keyboard interaction in both themes at phone and tablet widths. |
| 4.7.8 | **Accepted.** Full local regression suite, direct submissions, owner isolation, financial consistency, confirmations and visual checks. Manual account creation requires explicit type selection (D261). |
| 4.8 | **Accepted.** Budget-scoped expense and income catalogues (D247-D251, D254). |
| 4.8.1 | **Accepted.** Expense category and subcategory definitions, inherited style and type, and parent validation. |
| 4.8.2 | **Accepted.** Income source definition, name and shared style validation. |
| 4.8.3 | **Accepted.** Registered the catalogue app and applied the initial PostgreSQL migration with row constraints and partial unique indexes. |
| 4.8.4 | **Accepted.** Model validation, direct database checks, concurrent name inserts, migration upgrade and reversal. |
| 4.9 | **Accepted.** Expense and income catalogue services. Add checks for future dependencies when their modules ship. |
| 4.9.0.1 | **Accepted.** Create and edit expense categories and subcategories under the budget lock. |
| 4.9.0.2 | **Accepted.** Confirm category archives and restore only the original batch, resolving name conflicts atomically. |
| 4.9.0.3 | **Accepted.** Confirm single-category deletion and block active or archived child references. |
| 4.9.0.4 | **Accepted.** Create, edit, archive and restore income sources with normalized names, saved style, and signed archive and restoration previews. |
| 4.9.0.5 | **Accepted.** Catalogue transactions, conflicts, ownership and integrity, including concurrent account and catalogue writes. |
| 4.9.1 | **Deferred beyond the personal MVP (D272).** Users create expense categories from an empty list. No expense preset catalogue. |
| 4.9.2 | **Deferred beyond the personal MVP (D273).** Create sources with a manually selected name, icon and color. The existing source service already supports this. |
| 4.10 | **4.10.1 through 4.10.5 accepted.** Settings mockups cover both catalogues, empty states, forms, archive, restoration, conflicts and deletion in both themes and on mobile. |
| 4.10.1 | **Accepted.** Filled and empty desktop Settings mockups in both themes with the existing neutral Baksik in Profile (D274). |
| 4.10.2 | **Accepted.** Desktop category and subcategory creation and editing mockups in both themes. |
| 4.10.3 | **Accepted.** Desktop income source creation and editing mockups in both themes. |
| 4.10.4 | **Accepted.** Filled and empty inline archives, confirmations, restoration conflicts, field validation and recovery mockups in both themes. |
| 4.10.5 | **Accepted.** Mobile Settings overview, catalogue forms, archives, confirmations and errors in both themes. |
| 4.11 | **Accepted.** Integrated the two catalogues into Settings with hierarchy, styling, archive counts, confirmations, disabled future controls, responsive layouts and existing profile actions. |
| 4.11.1 | **Accepted.** Read-only filled and empty Settings overview with owner-scoped lists, branch expansion, archive counts and profile actions. |
| 4.11.2 | **Accepted.** Category and subcategory creation and editing forms in both themes. |
| 4.11.3 | **Accepted.** Income source creation and editing forms in both themes. |
| 4.11.4 | **Accepted.** Archive, restoration, eligible category deletion, signed confirmations, restoration conflict handling and error recovery. |
| 4.11.5 | **Accepted.** Final mobile integration and interaction checks in both themes. |
| 4.12 | **Accepted.** Local quality, regression, migration, persistence, balance and independent review checks completed. See [final verification](TESTING.md#block-4-final-verification). CI passed and the owner merged PR #5. |

**Release boundaries.** Users can create categories and income sources in Settings. Expense presets remain outside the personal MVP (D272). Version 0.2.0 adds actual receipts, expenses, transfers, reconciliation, account archive and movement history. Envelope links and allocation follow in 0.3.0. Account tables and manual ordering remain in 1.0.

**Open details.** D247 defines the scope of category uniqueness. Chart drill-down and historical reporting after spending type changes remain deferred.

## 0.2.0 · Cash movements

**Stage 2.1.** The owner selected [option B](DATABASE.md#cash-movements-in-020) for expense lines and submission tracking (D297).

**Stage 2.2.** Models and migrations are implemented and [locally verified](TESTING.md#cash-movement-storage-22).

**Stage 2.3.** Atomic posting, balance checks and updates, overdraft confirmation and retry handling are [locally verified](TESTING.md#cash-posting-23).

**Stage 3.** Expense entry is available under Operations. It includes a balance preview, repeated entry, first-account and category creation, explicit overdraft confirmation and a separate missing-income save. See [verification](TESTING.md#expense-entry-3) and [screenshots](UI_UX.md#quick-expense-entry). The owner verified expense entry locally.

**Stage 4.** Standalone income and missing income now share the [income dialog](UI_UX.md#income-entry). The owner can record income without a source, create an account or source inline and preview the resulting balance. [Local verification](TESTING.md#income-entry-4) is complete. Income and expenses merged in PR #7.

**Initial Home.** The owner accepted the [locally verified screen](TESTING.md#initial-home-in-020) with the larger mascot and unchanged banner height. The [review update](UI_UX.md#initial-home-in-020) adds a fourth empty section for warnings and a disabled allocation button (D342). Operations receives the selected month. Step 4 adds full history and corrections.

**Stage 3.1 · Transfer storage.** The owner approved the [transfer dialogs](UI_UX.md#transfer-entry-q483q491) and [schema](DATABASE.md#transfer-storage-in-stage-31-d316). Models and migrations are [verified locally](TESTING.md#transfer-storage-31).

**Stage 3.1 · Transfer posting.** The [service](../transactions/transfers.py) previews and posts transfers with optional fees, confirms overdrafts, updates both balances and handles retries under the budget lock. [Local posting checks](TESTING.md#transfer-posting-31) passed. The shared form opens from Home, Accounts and Operations. Home shows transfers and includes fees in monthly spending. [Transfer entry checks](TESTING.md#transfer-entry-31) passed locally. Merged in PR #9.

**Stage 3.2 · Reconciliation.** The owner approved the [dialog designs](UI_UX.md#account-reconciliation-archive-and-details) and [storage model](DATABASE.md#reconciliation-storage-in-stage-32-d321). Models and migrations passed [local storage checks](TESTING.md#reconciliation-storage-32). The [confirmation service](../transactions/reconciliation.py) passed [local posting checks](TESTING.md#reconciliation-service-322). The dialog and HTTP endpoints passed [local checks](TESTING.md#reconciliation-dialog-323). The owner verified the working dialog.

**Stage 3.3 · Account archive.** The owner verified [archiving, deletion and restoration](UI_UX.md#account-archive). PostgreSQL enforces a zero balance for archived accounts. The [services](ARCHITECTURE.md#accounts) require signed confirmation and preserve transaction history. See 4.1.4 for opening filtered history from an archive row.

**Stage 4.1.1 · History service.** The [read service](../transactions/history.py) groups entries by day and calculates daily and period totals by account and operation type. It shares fee handling with Home (D329). [Service tests](../tests/test_transaction_history.py) passed locally.

**Stage 4.1.2 · Search and pagination.** [Search, combined filters](../transactions/history_filters.py) and batches of 50 passed local service tests. See 4.1.4 for navigation links.

**Stage 4.1.3 · Transactions page.** The [history screen](UI_UX.md#history) supports month navigation, a custom date range, search, filters, daily groups and loading more rows. [Page checks](TESTING.md#transactions-list) cover both themes at desktop and phone widths. See 4.2 for editing and deletion.

**Stage 4.1.4 · History navigation.** Home keeps the selected month. Account cards open the current month, with separate edit and visibility controls. Archive links use the last visible month and the selected account appears in a removable chip (D333–D335).

**Stage 4.1.5 · History checks.** Local service and browser checks cover both themes, desktop and phone layouts, date ranges, combined filters, account navigation, paged totals and recovery after a failed refresh.

**Stage 4.2 · Corrections.** [Corrections](TESTING.md#transaction-corrections-in-020) cover income, ordinary expenses, transfers with fees and balance adjustments (D336–D339). The original reconciliation snapshot survives adjustment changes. The owner accepted the working block. PR #12 merged into main and passed GitHub Actions.

1. **Income and expenses.** Build atomic writes, ownership checks, duplicate submission protection and balance reconstruction. Record income and single-line expenses. Test missing income entry from an expense draft and explicit overdraft confirmation (D277), retries and concurrent edits. Resume income or expense entry after first-account creation (D218, D292). Preserve the expense draft and select the new account.
2. **Initial Home (D276, D298, D299, D300, D303).** Offer first-account creation, today’s account total, a monthly summary with income, spending and their difference, the five latest transactions in the selected month and quick income and expense entry. Open a read-only dialog from each recent transaction. Refresh the affected amounts and list after saving.
3. **Account operations.** Add transfers, fees, reconciliation, adjustments, account archiving and restoration. Verify the [archive and deletion rules](BUSINESS_LOGIC.md#archiving), including replacement of the default account. Test a transfer with a fee and a reconciliation difference. Verify that only the fee affects spending.
4. **History.** In 4.1 add date navigation, search, filters and daily totals. Open Transactions filtered to the selected account from its card (D322). In 4.2 add supported edits and deletions. Add “Редактировать” and “Удалить” to the Home transaction dialog in this block (D304). Preserve the selected month and year when opening history from “Все операции” on Home (D305). Verify totals over all matching rows and reversal of linked changes. Extend history with split lines in 0.3.0.

## 0.3.0 · Envelopes and funding

**Plan approved (D362).** Start from 0.2.0 including the interface fixes in PRs #14 and #15. Deliver envelope organization, distribution and purchases in the seven blocks below. The owner reviews each screen before implementation. Schema decisions and the open financial questions below need separate review.

**Release outcome.** An owner can create envelopes, assign received money, move it between purposes, pay for a purchase from several sources and trace every change. An account shows where the money is held. An envelope shows its purpose. Review the [user stories](USER_STORIES.md#envelopes--find-and-compare-balances), [MVP scope](ROADMAP.md#personal-mvp-scope-review) and [financial rules](BUSINESS_LOGIC.md#plans-funding-and-spending) together.

### Review cycle for each block

1. Start one branch from the updated `main`. Keep the block, its fixes and documentation in one PR. Include the pending [branch cleanup instructions](../AGENTS.md#git-workflow) in the first PR.
2. Agree on the user journey, data changes, migration safety and examples. Show desktop and phone mockups in both themes for each new or changed screen. Obtain owner approval before implementing the corresponding flow. Record accepted trade-offs in [Decisions](DECISIONS.md) and update affected requirements and stories together.
3. Build a working flow with tests. Use [Home](../templates/transactions/home.html) and the [shared controls and dialogs](UI_UX.md#shared-controls-d237) for layout and styling. Use earlier illustrations for content and interactions within release scope. Keep future controls visibly disabled (D246). Use fictional data only in previews and tests.
4. Run [local checks](ENGINEERING.md#local-checks), PostgreSQL tests and Playwright as each screen lands. Compare approved and working layouts, desktop before and after phone changes, and create and edit forms side by side. Check both themes at 320, 390, 1140 and 1366 px, around the 760 and 860 px breakpoints and in a short landscape window. Check computed styles, long text, kopecks, keyboard focus, scrolling, reachable actions and horizontal overflow. See [review after 0.2.0](TESTING.md#review-after-020).
5. Demonstrate the working block in Russian with an example, changes, checks and gaps. Review the PR and GitHub Actions with the owner. Merge only after approval. Verify the merge and source head, then [clean up the source branch](../AGENTS.md#git-workflow) before branching for the next block.

### 1. Envelope overview and editor

Branch `feat/0.3.0-envelopes`. Start with the [approved gallery](design/envelopes-030/index.html), [current overview rules](UI_UX.md#envelopes) and [editor rules](UI_UX.md#create-and-edit-envelopes).

| Stage | Work and review criteria |
| --- | --- |
| 1.1 | **Design approved (D363–D365).** See the [overview, summary and Baksik placement](UI_UX.md#envelope-overview-review-030-stage-11) and [envelope cards](UI_UX.md#envelope-card-review-030-stage-11) on desktop and phone in both themes. |
| 1.2 | **Design approved (D366–D369).** See [create and edit forms](UI_UX.md#envelope-editor-review-030-stage-12), [details](UI_UX.md#envelope-details-review-030-stage-12) and [confirmations and errors](UI_UX.md#envelope-confirmations-and-errors-030-stage-12) on desktop and phone in both themes. |
| 1.3 | **[Storage](ENVELOPE_DESIGN.md) verified locally and accepted (D370–D371).** The models and services cover budget ownership, unique active names, appearance, description, favorites, archive state and versioned names, types and goals. [Migration tests](../tests/test_envelope_migrations.py) cover empty and populated 0.2.0 databases, unchanged cash history and protected rollback. |
| 1.4 | **[Overview](../templates/envelopes/overview.html) [verified locally](TESTING.md#envelope-overview-stage-14) and accepted (D372).** Open Envelopes from the main navigation. Keep required, everyday, discretionary, savings and reserve groups in that order. Show counts and balances when collapsed. Support collapse and expand all for the current visit. Include zero balances, search, type, favorite and balance filters, and sorting by name or balance. Use three equal card columns on wide screens. Combine savings and reserves under “Отложено” in the summary and keep separate group totals. |
| 1.5 | **[Editor](../templates/envelopes/editor.html), [details](../templates/envelopes/details.html) and favorites implemented and [verified locally](TESTING.md#envelope-editor-and-favorites-stage-15). Accepted (D374).** Preselect only the originating group. Require name, type, icon and color. Reuse the 482 icons, 80 colors and the same card for live preview and saved appearance. Check either order of selection. Start at zero. Confirm type changes and preserve earlier history. Enforce the six-favorite limit and show the corner notification on a seventh selection (D368). Keep funding separate until block 5. |
| 1.6 | **[Acceptance scenario](TESTING.md#envelope-block-acceptance-stage-16) approved (D375). [PR #16](https://github.com/Mei-py/Nvelope/pull/16) merged as `6ac48ad`.** From an empty group create “Продукты”, edit it, favorite it and find it after filtering. Check the preview against the saved card and verify unchanged account balances. Test duplicate names, cancellation, a second owner and two tabs. |

### 2. Category defaults, details and archive

Branch `feat/0.3.0-envelope-links`. Review the [category picker](UI_UX.md#envelope-links-and-actions), Settings, detail and [archive dialogs](UI_UX.md#editing-and-archive-review).

**Approved sequence (D376).** The owner accepted the [category picker](design/envelopes-030/links.html) in 2.1 (D377), [Settings and reassignment](design/envelopes-030/defaults.html) in 2.2 (D378), [history and archive designs](design/envelopes-030/archive.html) in 2.3 (D379) and [storage](DATABASE.md#stage-24-category-defaults-and-archive) in 2.4 (D380).

**Implementation.** The owner accepted [category links](TESTING.md#category-defaults-030-stage-25) in 2.5 (D381), [movement history](TESTING.md#envelope-movement-history-030-stage-26) in 2.6 (D382) and [archive actions](TESTING.md#envelope-archive-030-stage-27) in 2.7 (D383). The owner accepted stage 2.8 and PR #17 merged into main. Before block 3, streamline test runs (D384). Funding records start in block 3. Category defaults begin suggesting actual expense funding in block 4.

1. Share one default per category between Envelopes and Settings. Support whole-parent selection, inheritance for new children, exclusions, partial selection and confirmed reassignment. Protect linked categories from deletion. Apply the same rules during inline category creation.
2. Add filtered movement history to details and archived rows. Start with an empty state. Link to the corresponding transaction editor as each kind of cash movement ships. Show the current name and preserve the original purpose of past movements.
3. Archive at zero, clear favorites and defaults, retain appearance and history. Search the archive and restore at zero, requesting a name only on conflict. Confirm permanent deletion only for an unused envelope. Connect positive-balance archiving in block 6.

**Check.** Link a parent, exclude one child, add a new child and decline a conflicting reassignment. Archive and restore after reusing the name. Verify the old links stay cleared. See [envelope tests](TESTING.md#envelope-creation-and-editing).

### 3. Available funds and existing cash operations

Branch `feat/0.3.0-funding-balances` starts from `256aab6`. The owner approved R.8 and [PR #19](https://github.com/Mei-py/Nvelope/pull/19) was squash-merged. Stage 3.4 design is complete (D415). Stage 3.5 includes the two revised interface states (D416). The breakdown of 3.6–3.8 remains a proposal.

**Accepted inputs.** Keep the negative-account rule from 3.1 and separate overdraft confirmation. The [account previews](design/envelopes-030/funding.html) from 3.2 and [cash operation previews](design/envelopes-030/cash.html) from 3.3 remain references for unchanged states. D399 supersedes the account switch and boundary transfer states, including the D387 warning. Use the [approved changes](UI_UX.md#stage-34-preview-review) for the affected states.

**Delivered in R.2–R.8.** Envelopes own optional categories. The [minimum journal](DATABASE.md#r4r6-transition-contract) supports current balances, free funds, standalone allocation records, purchase-linked additions and spending. The overview, monthly history, purchase coverage, corrections, historical search, receipt deletion checks and balance verifier already use these records. Keep tested cash movements and assignments intact.

**Stage 3.4 account scope accepted (D399).** All owned accounts contribute to one [personal budget](DATABASE.md#one-personal-budget-for-all-accounts). Remove “Использовать средства в бюджете”. Preserve the independent display preference. Plain transfers change no assignments. The [daily allowance](BUSINESS_LOGIC.md#daily-allowance) follows envelope purposes in 0.6.0. D411 records the schema decision.

**Stage 3.4 correction model and retention accepted (D400–D401).** Store [full before and after snapshots](DATABASE.md#transaction-revision-history) in the same PostgreSQL transaction as the change. Keep the history while the operation exists and for 30 days after deletion. Version 1.0 adds viewing and recovery.

**Historical purchase corrections accepted (D402).** Keep old classification-only purchases separate from funded purchases through every edit. Recalculate cash and free funds without creating envelope movements. Test a change of paying account as well as an amount correction and deletion. See [the worked example](BUSINESS_LOGIC.md#historical-purchases-after-the-transition).

**Free-funds history accepted (D403).** Start [free-funds history](BUSINESS_LOGIC.md#start-of-free-funds-history) when the upgraded budget switches to all owned accounts. Preserve earlier account balances, operations and recorded envelope entries. Leave earlier free funds unavailable.

**Overdraft warning accepted (D404).** Show the [affected account and projected balance](UI_UX.md#transaction-entry), offer missing income and require explicit confirmation of the overdraft. Offer optional reconciliation after posting. Keep the allocation restriction until the last ordinary overdraft clears. An unrelated receipt triggers no new prompt.

**Optional restoration after income corrections accepted (D405).** When the same receipt increases, offer to [restore earlier releases](BUSINESS_LOGIC.md#increasing-a-corrected-receipt). Preserve the releases and record confirmed top-ups separately. Track partial returns without counting income twice.

**Account deletion with a shortfall accepted (D406).** Keep D324 restrictions and [show the gap](BUSINESS_LOGIC.md#closing-an-account-or-correcting-a-setup-error) before confirmation. Allow deletion while preserving assignments. Show zero free, keep the shortfall visible and suspend new allocations until it clears.

**Deferred purchase coverage accepted (D407).** Preserve immediate funding. Allow the owner to [record the expense now](BUSINESS_LOGIC.md#purchases-during-a-shortfall) and cover a negative envelope later. Derive free money and the budget gap from positive assignments. Update purchase previews, corrections, distribution and verification before marking the flow delivered.

**Backdated purchase classification accepted (D408).** Use the [current envelope type at first save](BUSINESS_LOGIC.md#backdated-purchase-classification) and the actual purchase date for reporting. Preserve existing classifications. See the [version reference](ENVELOPE_DESIGN.md#version-history) in D411.

**Correction after separate coverage accepted (D409).** A [smaller expense](BUSINESS_LOGIC.md#reducing-a-purchase-after-separate-coverage) leaves the difference in the original purchase envelope. Preserve the later coverage. Keep the existing correction rules for immediate linked top-ups.

**Opening correction accepted (D410).** Apply D406 to an [eligible opening reduction](BUSINESS_LOGIC.md#opening-balance-corrections). Preserve assignments, show the shortfall and pause new allocations. Keep purchases available. D242 governs correction eligibility and D324 governs deletion.

**Financial structure accepted (D411).** Keep the [15 existing financial tables and add one revision table](DATABASE.md#stage-34-table-map). Use the [source links](DATABASE.md#shared-journal-source-links) and [purchase example](DATABASE.md#worked-example-from-opening-to-deletion) as implementation references. Structure approval does not authorize a change to the working database (D394).

**Upgrade and recovery accepted (D412).** Follow the [migration sequence](DATABASE.md#migration-sequence) and compare the [before and after figures](DATABASE.md#upgrade-example) during verification. The owner is the sole user through the personal MVP. Skip the first-sign-in upgrade message. Rehearse on isolated PostgreSQL in 3.5. D394 still applies to the working database.

**Checks covered by prior decisions.** Verify partial coverage and the remaining deficit (D101–D102, D407, D409), the [initial savings and upgrade examples](BUSINESS_LOGIC.md#existing-savings-at-setup-or-upgrade) (D50, D150, D399, D406, D410) and the [negative total before any assignment](BUSINESS_LOGIC.md#block-3-funding-calculation-proposal) (D386, D404, D406–D407). Retain these cases in the implementation tests.

| Stage | Work and acceptance |
| --- | --- |
| 3.4 | **Design approved (D415).** Financial rules (D399–D410), schema (D411), upgrade and recovery (D412) and [revised previews](UI_UX.md#stage-34-preview-review) (D413–D414) are agreed. No open owner decisions for this stage. No working database changes. |
| 3.5 | **Implemented and [verified locally](TESTING.md#stage-35-implementation).** The journal records atomic revisions and supports scheduled expiry (D400–D401). The calculation includes all accounts, enforces allocation restrictions, distinguishes the budget gap from overdrafts and allows deferred coverage. The warning beside Baksik and selected envelope comparison are included (D413–D414, D416). The working database and its scheduler are unchanged. |
| 3.6a | **Implemented and [verified locally](TESTING.md#stage-36a-account-previews).** Creation, opening corrections, archive, restoration and deletion show the projected budget. D406 and D410 confirmations preserve assignments. Headline visibility stays independent. The D413 warning reflects the remaining shortfall. |
| 3.6b | **Implemented and [verified locally](TESTING.md#stage-36b-income-previews).** Preview additions, reductions, moves between accounts and deletions. Preserve independent allocations. Use free funds first on a reduction. Confirm selected releases and offer eligible partial or full restoration on a later increase (D405). |
| 3.7a | **Implemented and verified locally.** [Transfers and fees](TESTING.md#stage-37a-transfers). Test transfers between all account types, including savings and returns. Preserve free funds on plain transfers. Count fees once. Test edits, cancellation and deletion in the existing dialogs. |
| 3.7b | **Implemented and verified locally.** [Reconciliation](TESTING.md#stage-37b-reconciliation). Require full coverage for a decrease. Test a 500 RUB decrease with 200 free and 300 explicitly released. Verify one cash adjustment and no duplicate expense. Recheck corrections and history across all operation types. |
| 3.8 | **[Local checks and independent reviews complete](TESTING.md#stage-38-block-review). Owner accepted the block including the D417 placement.** Verified both themes, desktop and phone layouts, keyboard use and short windows. Reviewed financial behavior, ownership and migration safety. Review PR checks before merge. Repeat the full Linux checks before pushing if the code changes. |

Use controlled allocations until block 5 provides general distribution. Repeat relevant scenarios through the UI then. Keep general envelope-to-envelope reallocation in block 6.

### 4. Single expenses and deficit coverage

Branch `feat/0.3.0-envelope-spending`. Stage 4.5 verified locally. The owner approved block 4 for pull request review. Block 3 already covers the selected envelope comparison (D414), explicit deferral and linked free-funds coverage (D407). Preserve one expense and one cash debit. Multiple funding sources do not split the purchase into categories.

**Block 4 stages**

1. **4.1 accepted.** Editable returns in reverse funding order (D418) and proportional suggestions within each priority (D419).
2. **4.2 implemented and tested locally.** Multi-source coverage during purchase entry, correction and deletion. See [coverage tests](TESTING.md#envelope-deficit-coverage).
3. **4.3 implemented and tested locally.** Settle a current deficit partially or fully from Baksik or envelope details without changing the original purchase (D101, D367, D407, D409).
4. **4.4 implemented and tested locally.** Select free funds or one envelope for a transfer fee during entry and correction (D311, D385, D399). Integrate outstanding deficits with distribution in block 5. Keep general reallocation in block 6.
5. **4.5 verified locally.** Full Linux checks passed after the free balance preview fix. See [test results](TESTING.md#envelope-deficit-coverage). Owner review complete.

### 5. Distribution of received funds

Branch `feat/0.3.0-allocation` starts from `4a75d18`. Stage 5.1 product decisions are complete (D420–D425). Stage 5.2 design is approved. [Recurring bill storage](DATABASE.md#recurring-bill-storage-stage-52) is accepted (D426). Partial payment handling is accepted (D427). D428 links each expense line to at most one bill. Cancellation is accepted (D429). Shared coverage is calculated (D430). The schema is approved (D431). The [upgrade sequence](DATABASE.md#approved-block-5-upgrade-sequence) is approved (D432). Stage 5.3 [screen review](UI_UX.md#block-5-screen-review) is complete. D433–D435 cover populated envelope details and bill dialogs. [Empty details, bill management and payment links](design/envelopes-030/link-gallery.html) were approved with Categories retained (D436). Stage 5.3b expense previews were approved (D437). The [funding previews](UI_UX.md#funding-suggestions) were approved (D438). Stage 5.4 is implemented on the feature branch. [Local checks and restore rehearsal](TESTING.md#block-5-implementation-checks) use disposable data. The owner approved the implementation for pull request review. Merge and a separately authorized working upgrade are pending.

1. Enable “Распределить” on Home and Envelopes, and “Создать и пополнить” with the new envelope selected. Offer distribution after a positive opening and for each receipt of at least 1,000 RUB. Include previously unallocated funds. Deferral keeps the receipt. Canceling initial funding keeps the envelope at zero.
2. Build grouped editable amounts, suggested top-ups, required-payment fill by due date, explicit zeros, clear and reset actions, a pinned remainder and projected balances. Use dated payment inputs (D420) and the [funding rules](BUSINESS_LOGIC.md#suggested-envelope-funding). Keep the draft only until confirmation or departure.
3. Block over-allocation. Review totals by group and revalidate under lock. Record assignments in envelope histories. Recheck blocks 3 and 4 with real allocations. Verify manual warning navigation, with deficits taking priority over unallocated funds.

**Check.** Record 999 RUB, then 1,000 RUB. Only the second prompts. Both are available. Confirm that explicit zeros survive autofill, stale confirmation cannot overspend and repeated submission cannot allocate twice. See [allocation review](TESTING.md#allocation-review).

### 6. Reallocation and archive with funds

Branch `feat/0.3.0-reallocation` starts from `9a1f259`. Review [single and multiple destinations](UI_UX.md#manual-envelope-reallocation), warnings and the archive confirmation.

**Stage 6.1 — product review complete.** Reuse D94–D95 for archiving, D99–D100 for grouped transfers and warnings, and D430 for payment coverage. Daily allowance remains outside 0.3.0. D440 covers negative destinations and D441 covers budget gaps. D442 resolves active bills individually.

**Stage 6.2 — product decisions complete.** [Reallocation storage](DATABASE.md#stage-62-reallocation-storage-d443) is approved (D443). Journal-based balance projections are approved (D444). Payment coverage is approved (D445). D446 shares the D425 period across both forms. D449 uses new reallocations for corrections. D450 defers assignment history beyond MVP. No schema changes are planned. During implementation verify atomic archive confirmation, budget revision conflicts (D267) and retry protection (D285) across the entire submission.

**Stage 6.3a — approved (D451).** [Interactive reallocation previews](design/envelopes-030/reallocation.html) cover one destination, a split and release to free funds.

**Stage 6.3b — approved (D452).** [Interactive examples](design/envelopes-030/reallocation.html) cover a negative destination, simultaneous shortfalls, release during a gap and payment warnings.

**Stage 6.3c — approved (D453).** [Archive and history previews](design/envelopes-030/reallocation.html) cover full balance transfer, independent bill choices, an unlinked bill and both views of the same split.

**Stage 6.4 — implemented locally.** [Reallocation](../envelopes/reallocation.py), archive and expandable history use existing tables. The Linux suite passed 1,077 server and 301 browser tests during implementation. After refinements to bill totals, form validation and discard handling, 54 focused checks passed on the updated code, including 31 block 6 checks. No working database changes.

**Stage 6.5 — local verification passed, owner accepted.** The full Linux run passed 1,081 server tests and 304 Chromium tests. A separate [focused run](TESTING.md#manual-envelope-reallocation) passed all 35 block checks, including three integration cases added after the full run started. Both used disposable PostgreSQL.

1. Start from the overview or details. Choose one positive source and several distinct active destinations or unallocated funds. Preview all balances, the remaining amount, applicable warnings and an optional shared comment. Save the group together.
2. Allow partial ordinary reallocation. For archiving, require the full positive balance to be reassigned in the same confirmation. Keep allocations and reallocations in envelope history only.

**Check.** Archive an envelope holding 2,500 RUB by sending 1,500 RUB and 1,000 RUB to two destinations. Reject incomplete coverage. Cancel without changing links. Confirm once and verify unchanged cash, income and spending. See [reallocation tests](TESTING.md#manual-envelope-reallocation).

### 6A. Favorite envelopes on Home (D439)

Branch `feat/0.3.0-home-favorites` starts from `1580136`. Use a separate PR before block 7.

1. **6A.1 — scope approved.** Replace the Home placeholder with the [approved favorites row](UI_UX.md#desktop-home). Reuse the six existing slots and current balances, including zero and negative balances. D368 governs the seventh-star warning. Keep manual ordering in 1.0.
   - D74–D77 define the full-width row, settings, empty slots, picker and details. D368 supersedes the older automatic replacement prompt. Apply direct star changes in settings and preserve the editor draft until save (D374).
   - D454. The Home plus targets that exact slot. Ordinary stars use the first free slot. Reject stale choices without replacing a favorite.
   - D454. Creation from a plus starts starred, allows opting out and writes nothing on cancel.
2. **6A.2 — screens approved (D455).** Compare the approved Home references with current envelope cards and dialogs. Review only changed states on desktop and phone, including empty slots, long labels and a full row. [Interactive mockups](design/envelopes-030/favorites.html) approved for desktop and phone. D456 supersedes the original color and icon treatment.
3. **6A.3 — implemented and verified.** Connect the searchable picker, creation, details, funding, reallocation and expense actions. Use the same favorite state on Home and Envelopes. Archiving releases a slot and restoring does not reclaim it.
4. **6A.4 — verification passed, owner approved.** Both themes, the 80-color palette, cross-page updates, archive and restore, and delayed requests were verified. The full isolated Linux run passed 1,091 server and 320 browser tests.

**Check.** Verify zero, five and six favorites, the seventh-star warning, removal, archiving, and balance updates after funding, reallocation and spending. Check both themes on desktop and phone.

### 7. Split purchases, history and corrections

Branch `feat/0.3.0-split-purchases`. Review [split entry](UI_UX.md#split-purchases-and-expense-defaults), the multi-deficit dialog, [linked history rows and line corrections](UI_UX.md#history).

1. Prepare Home, history, filters, editing, retry handling and `verify_balances` for several lines per purchase. Replace the [one-line constraint](DATABASE.md#cash-movements-in-020) with an index. Preserve existing line IDs and validate the combined amount against one debit. Test the upgrade and recovery path before enabling split writes.
2. Start with two editable lines. Keep one paying account, date, time and comment. Require a category and funding choice per line, allow repeated categories and show one projected balance per envelope. Validate shared sources across all deficits. Confirm before discarding filled lines. Support selecting multiple bills to populate editable lines (D428).
3. Link rows in Transactions. Count only matching lines in filtered spending, including across the 50-row page boundary. Keep one debit in account history. Edit one line, preview shared changes and explicitly choose line or whole-purchase deletion. Preserve siblings, unrelated reallocations and the last surviving line as an ordinary expense.

**Check.** Split 5,000 RUB into 3,000 for groceries, 1,200 for home and 800 from unallocated funds for pets. Verify three rows, one debit and correct filtered totals. Edit and delete a line, then repeat with whole-purchase deletion.

### Decisions needed before the affected stages

| When | Open question for the owner |
| --- | --- |
| Stage 5.1 | Resolved in D420–D425. Dated bills, expense links, equal-date funding, monthly repetition, amount edits and the autofill period are agreed. |
| Before block 7 | When two lines use one envelope, how much of their shared deficit coverage should be reversed on deleting just one line? Agree on a worked example before storing the relationship (D44, D131). |

### Release verification and boundaries

- Check [ownership](SECURITY.md#approved-mvp-requirements-q1044q1052) on every page, fragment, preview and write. Use exact kopecks, lock the budget first and validate references, balances and revision again at confirmation. Commit linked changes once. Test a second user, stale tabs, cancellation, forced rollback, lost responses and intentional identical purchases. Verify allocation integrity after each financial operation.
- Run the full suite on a fresh database and test an upgrade from populated 0.2.0. Reconcile accounts, envelope histories, Home and Transactions after corrections and month changes. Carry positive balances into the next month without posting new movements. In the [grocery example](BUSINESS_LOGIC.md#plans-funding-and-spending), allocating 15,000 RUB and spending 12,000 RUB leaves 3,000 RUB. The 8,000 RUB variance belongs to the separate 20,000 RUB plan comparison.
- Keep monthly planning in 0.4.0, the dedicated savings workflow in 0.5.0, the daily allowance and broader recurring activity beyond D423 in 0.6.0, and the full dashboard and reports in 0.7.0. Do not invent plan figures, due dates or allowance values. List views, manual ordering, tags, saved allocation drafts and adding lines to saved purchases remain in 1.0.
- Record actual results and outstanding gaps in [Testing](TESTING.md). Review the end-to-end workflow with the owner before marking 0.3.0 complete.

## 0.4.0 · Planning

1. Build calendar-month drafts for income, expenses, scheduled payments and savings. Preserve explicit zeros, copy into blanks and avoid duplicate occurrences.
2. Implement approval, the 48-hour correction window, plan versus actual and month transitions. Verify that approval moves no money and reallocation leaves the approved plan unchanged.

## 0.5.0 · Savings and reserves

1. Build goals, the emergency fund, deposits, releases and internal movements. Check progress with and without a monthly plan.
2. Connect savings envelopes to transfer and reconciliation history under D399. Verify that moving assigned savings between accounts preserves the goal and a purchase counts once.

## 0.6.0 · Allowance and scheduled activity

1. Implement calendar and payday horizons, eligibility, reservations, shortfalls and same-day recalculation. Verify rounding, leap days and overlapping months against the [financial rules](BUSINESS_LOGIC.md#daily-allowance).
2. Extend the monthly bills from D423 with broader recurrence, reminders, confirmation and rescheduling. Run due work with scheduled Django commands. Test duplicate runs, missed payments and partial receipts.

## 0.7.0 · Home and reports

1. Connect the full dashboard, quick actions, the existing favorites row, recent transactions, upcoming bills and prioritized warnings. Verify each shortcut, incomplete budgets and manual warning navigation.
2. Add the account balance chart (D322), monthly analytics and navigation back to filtered transactions or envelope history. Reconcile category totals, savings, plan variances and earlier corrections across views. Verify the approved light and dark layouts.

## 0.8.0 · Personal MVP verification and private release

1. Connect the [optional four-step walkthrough](UI_UX.md#sign-in-and-first-use) before the monthly verification. Reuse account, category and income source forms. Verify back navigation, skipping, early completion, both allowance modes and the transition from empty Home to the regular banner.
2. Run the [April walkthrough](TESTING.md#april-budget-walkthrough) through May with Playwright and verify accounting results in pytest. Include a second user, a stale submission, an edited prior transaction and an unresolved deficit. Check both themes and representative desktop, laptop and phone widths.
3. Fix failures and rerun affected checks. Record known limitations. Review the working monthly workflow with the owner before private deployment.
4. Prepare the [private deployment](DEPLOYMENT.md), verify HTTPS, scheduled jobs and encrypted off-server backups, rehearse restoration and rollback, then verify the deployed application from a phone and computer.

## Later releases

- **1.0.** Use the [deferred work list](ROADMAP.md#version-10). Plan workflow improvements, templates, refunds, history recovery and deeper reporting separately.
- **2.0 preparation.** Run a dedicated [load testing stage](TESTING.md#pre-launch-load-testing) after the personal MVP and before public access (D236). Review results, address bottlenecks and repeat affected scenarios.
- **2.0 launch.** Review capacity, registration, recovery and operational safeguards before opening the service to individual public users.
- **Further releases.** Scope native mobile, family budgets and advanced integrations separately. See [later releases](ROADMAP.md#later-releases).

## Decisions left to implementation

- During each block, design the tables, indexes, migrations and module boundaries for its use cases. Keep [future schema questions](DATABASE.md#open-questions-for-future-releases) separate from current needs.
- Review the provisional choice of Manrope on working screens (D231). Fredoka 700 is agreed for the wordmark. Treat Sign-in artwork as provisional. Prepare usable assets from the approved previews.
- Before server deployment, choose the VPS provider, domain, scheduling mechanism and backup destination. Document secrets handling, restoration and rollback without publishing credentials.

### Stage 3.4 scope review

The owner accepted R.1–R.8 (D391–D398). PR #19 completed this transition. Block 3 resumed with the [stage 3.4 design review](#3-available-funds-and-existing-cash-operations), completed in D415.

1. R.1 — unify envelope and expense purposes.
2. R.2 — approve card counts, child editing and spending details.
3. R.3 — approve purpose search and full purchase coverage.
4. R.4 — rehearse historical mapping on a copy only.
5. R.5 — connect envelope children, search and the minimum funding journal.
6. R.6 — integrate posting, correction, history and navigation.
7. R.7 — review behavior and acceptance with the owner.
8. R.8 — prepare the pull request after acceptance.
