# Verification scenarios

On each screen, verify that controls for unimplemented features remain visible and disabled in both themes. Hover and focus must show no tooltip. Clicking, tapping or pressing Enter or Space must trigger no action or request (D246).

Write tests alongside features at each [milestone](ROADMAP.md). At 0.1.0 verify that two users cannot access each other's financial records. At 0.8.0 verify the entire [personal MVP](PRD.md) workflow through the start of the next month, including carryover and reconciliation. Use pytest with PostgreSQL for server and financial tests. Cover every financial calculation, including rounding, boundary cases, overspending and rollover. Use Playwright for critical browser workflows. Run both suites in GitHub Actions on pull requests and main pushes. Before measuring geometry, wait for the relevant UI state, loaded styles and document fonts. Avoid fixed delays. See [local checks](ENGINEERING.md#local-checks).

## Version 0.1.0 verification

A clean local copy of main at `3f28836` (PR #5) passed all 440 tests with Python 3.13, PostgreSQL 17 and Playwright in Edge. The suite covers access, shared controls, account balances, catalogues and isolation between owners. GitHub Actions also passed the Ruff and smoke jobs on the merged commit.

Run the [local checks](ENGINEERING.md#local-checks) on a fresh database. For this run, use `python manage.py makemigrations --check --dry-run` to check model drift and `python -m pytest -q --browser-channel msedge` for the full suite. Dependency checks, Ruff lint and formatting, Django checks, fresh migrations and the pending migration check all passed. Verify the optional walkthrough in 0.8.0 (D275).

## Stage 3.5 implementation

**Local result.** The server suite passed 950 tests and the Chromium suite passed 236 tests. The suites ran separately in the isolated Linux project `nvelope-stage35` with PostgreSQL 17. Dependency checks, Ruff lint and formatting, Django checks, migration drift, fresh installation and the pending migration check passed. The [expiry command](../transactions/management/commands/purge_transaction_revisions.py) was tested directly. No host schedule was installed.

Use the [Linux checks](ENGINEERING.md#full-linux-checks-before-push) with an isolated Compose project and disposable PostgreSQL 17. Keep the working database closed to rehearsal commands. The following tests use synthetic records.

| Area | Verification |
| --- | --- |
| Upgrade and activation | [Migrations](../tests/test_journal_migrations.py), [historical schemas](../tests/test_journal_transition.py) and [activation](../tests/test_journal_activation.py) exercise the empty installation, populated 0.2.0 and PR #19 paths. Compare original fields and sequences, reviewed mappings, stable UUIDs and the one-time reporting boundary. Check unchanged data on repeat, stale reviews, foreign links and a failed write. |
| Financial rules | [Dated calculations](../tests/test_funding_35.py), [independent assignments](../tests/test_standalone_funding.py) and [corrections](../tests/test_transaction_corrections.py) cover signed cash, separate deficits, later coverage, same-day ordering, legacy purchases and concurrent submissions. [Verification](../tests/test_verify_envelope_balances.py) checks broken event links, amounts and ownership. |
| History | [Revision tests](../tests/test_revision_history.py) cover every root operation, earlier classifications, removed fees, failed inserts, unchanged saves, archived envelopes and the exact expiry boundary. Run the [cleanup command](DEPLOYMENT.md#transaction-revision-expiry) twice and check that original keys still prevent duplicate posting. |
| Interface | [Envelopes](../tests/test_envelope_overview_browser.py) covers both warning paths and removal after income. [Entry](../tests/test_expense_form.py) and [correction](../tests/test_correction_coverage_browser.py) cover the projection, signed choices, keyboard focus, a failed refresh, both themes and narrow viewports. |

The original block 3 tests use controlled writes. Block 5 now exercises real distributions. Manual reallocation belongs to block 6.

**Restore rehearsal.** A full PostgreSQL custom-format dump of the synthetic PR #19 fixture was restored into a separate empty test database. Source and restored data and sequence values matched. The pending migrations and [activation procedure](DEPLOYMENT.md#envelope-transition-030) advanced revision 6 to 7 once. A second activation returned the original boundary. Verification reported two accounts and no mismatches. The cleanup command found no expired revisions. This exercise used no working database records.

## Stage 3.6a account previews

**Local result.** On isolated PostgreSQL 17 the focused suites passed 308 server tests and 99 Chromium tests. The [funding scenarios](../tests/test_account_funding.py) include a concurrent commit during preview. The [browser checks](../tests/test_account_lifecycle_browser.py) cover cancellation, confirmation, keyboard focus, overflow and the warning after navigation at 1366 and 320 px in both themes. Ruff, Django checks, fresh migrations, model drift and JavaScript syntax checks passed.

Run inside the [Linux test container](ENGINEERING.md#full-linux-checks-before-push) on its writable source copy.

```sh
python -m pytest -q --tb=short -m 'not browser' tests/test_account*.py tests/test_funding_35.py tests/test_revision_history.py tests/test_standalone_funding.py tests/test_journal_activation.py tests/test_transaction_corrections.py
python -m pytest -q --tb=short -m browser -n 4 tests/test_account*.py tests/test_expense_form.py tests/test_envelope_overview_browser.py tests/test_shell.py --maxfail=8
```

Use the [account examples](design/envelopes-030/account-examples.js) and the [shortfall rules](BUSINESS_LOGIC.md#opening-balance-corrections). Start with a 10,000 RUB card and preview a new 15,000 deposit. With no assignments, cash and free funds both reach 25,000 even when the headline excludes the deposit. Archive and restore a zero-balance account and verify that neither action changes available money.

For the D406 and D410 cases below, compare preview, cancel, confirmation and reload. Check that the warning remains visible beside Baksik until the gap closes. An existing gap or ordinary overdraft must never authorize an automatic release. Recheck the revision and eligibility under the budget lock. A stale or changed request must leave both journals intact.

## Stage 3.6b income previews

**Local result.** The focused Linux suites passed 221 server tests and 97 Chromium tests on isolated PostgreSQL 17. The [receipt cases](../tests/test_receipt_funding.py) include partial restoration, several releases, expiry, cancellations, protected sources, keyboard navigation and both themes. Dependency checks, Ruff, JavaScript syntax, Django checks, fresh migrations and migration drift checks passed. Run these commands in the [test container](ENGINEERING.md#full-linux-checks-before-push) on the writable source copy.

```sh
python -m pytest -q --tb=short -m 'not browser' tests/test_receipt_funding.py tests/test_income_form.py tests/test_transaction_corrections.py tests/test_transaction_history.py tests/test_revision_history.py tests/test_account_funding.py tests/test_standalone_funding.py tests/test_verify_envelope_balances.py tests/test_funding_35.py tests/test_envelope_history.py tests/test_income_source_services.py tests/test_income_source_form_views.py tests/test_reconciliation_services.py tests/test_transfer_services.py
python -m pytest -q --tb=short -m browser -n 4 tests/test_receipt_funding.py tests/test_income_form.py tests/test_transaction_corrections.py tests/test_correction_coverage_browser.py tests/test_history_page.py tests/test_home.py tests/test_expense_form.py tests/test_account_lifecycle_browser.py tests/test_envelope_overview_browser.py --maxfail=8
```

Use the [income examples](design/envelopes-030/cash.html) with the [restoration rules](BUSINESS_LOGIC.md#increasing-a-corrected-receipt). Compare a new receipt, a reduction within free funds, a reduction that requires selected releases, an increase, an account move and deletion. Check both guard conditions for deletion. Confirm that the account journal contains one corrected receipt and that envelope history shows the selected releases and refills independently.

Check the remaining restoration limit after several edits, attempts to reuse a confirmation, choices from other budgets, archived envelopes and an overdrawn account. Verify a failed financial write also rolls back the revision. Recheck the [D405 scenarios](#block-3-funding-design-checks) in both themes and on narrow screens.

## Stage 3.7a transfers

Run `python -m pytest -q tests/test_transfer*.py tests/test_transaction_corrections.py` in the isolated Linux test project. Check all account types, transfers back from savings, one fee, overdraft confirmation, a budget gap, correction, cancellation, deletion and duplicate submission. Check mobile and desktop totals in both themes.

For service-only instructions, check ownership, combined debits, required envelope confirmation and reversal. A recipient with 100 RUB can pay a 100 RUB fee before receiving 1,000 RUB. Increasing that fee to 500 RUB must fail just as it would at creation. Lowering it to 50 RUB leaves 1,050 RUB. The current forms reject hidden instructions.

## Stage 3.7b reconciliation

Run `python -m pytest -q tests/test_reconciliation*.py tests/test_transaction_corrections.py tests/test_account_lifecycle.py` in the isolated Linux test project. Check the [500 RUB example](BUSINESS_LOGIC.md#voluntary-reconciliation), a shortfall of one kopeck, split releases, protected sources, stale previews, foreign IDs, rollback and identical retries. Verify no income or spending. On both themes at phone and desktop widths check the amount still needed and the expanded balances. Require a fresh overdraft confirmation if the observation changes.

Edit a −500 RUB adjustment with a 300 RUB release to −400 RUB. Choose 200 RUB after reversing the previous release. Delete the adjustment and check the original envelope balance, the voided check and the independent allocation. A comment-only edit retains the funding event. If removing a positive adjustment would consume assigned money, release it first, then retry.

## Stage 3.8 block review

The local Linux run passed 1,009 non-browser tests and 264 Chromium tests. Dependency checks, Ruff, Django checks, migrations and the model drift check passed. The review also checked the syntax of changed application scripts and whitespace in the tracked diff. After the D417 placement change, 90 focused browser tests passed. Check the offer inside the mascot area, verify the metric stays visible and test dismissal and keyboard navigation. Repeat the full Linux suite before push.

Run the [full Linux checks](ENGINEERING.md#full-linux-checks-before-push) on the final source tree with the isolated Compose project. Use synthetic data only. Keep the working database and its scheduler untouched.

- Finance and migration safety. In [verification tests](../tests/test_verify_envelope_balances.py), accept one transfer debit bounded by the principal, with an optional equal credit. Reject a lone credit, unequal amounts or multiple debits.
- Ownership. While PostgreSQL defers the composite foreign keys, check that a purchase referencing an unrelated subcategory or envelope version stays out of account and envelope history. Verify that the audit detects it and forcing constraint validation rejects it.
- D404. Confirm a purchase overdraft on a phone, follow the inline action to the correct account and verify the posted balance. Dismiss the offer after a transfer with a fee. From a transfer with swapped accounts, add a missing income and verify the preserved draft, refreshed balances and absence of an unnecessary warning.
- Keyboard and layout. At 320 and 1366 px wide and 480 px high in both themes, open the reserve picker, enter the release, expand the balances, reach both footer buttons and save using only the keyboard after entering the observation. Wait for fonts before checking horizontal overflow and footer visibility.

## Block 3 funding design checks

**Acceptance scenarios for D399–D415.** The owner approved the [financial schema](DATABASE.md#block-3-funding-journal), [upgrade sequence](DATABASE.md#upgrade-and-recovery) and [revised previews](UI_UX.md#stage-34-preview-review). The [stage 3.5 checks](#stage-35-implementation) cover the shared rules. Repeat the relevant cases during each subsequent integration stage.

- **US-09, transfers.** Start with 50,000 RUB on a card and 20,000 already assigned to Vacation. Transfer 20,000 to a deposit. Expect 30,000 on the card, 20,000 on deposit, 20,000 in Vacation and 30,000 free. No new assignment, income, spending or funding warning. Return the money, then repeat with a 100 fee paid from free funds. Expect 29,900 free and 100 spending. Delete the transfer and verify the original totals.
- **US-04, [daily allowance](BUSINESS_LOGIC.md#daily-allowance) in 0.6.0.** From 50,000 RUB across all accounts, reserve 20,000 for Vacation and 10,000 for rent. With 12,000 in Groceries and 8,000 unallocated, 20,000 supports everyday spending. With ten days including today and no other reservations or bills, expect 2,000 per day. Spend 500 on groceries. Expect 1,500 left today. Moving money between accounts or changing headline visibility leaves that amount unchanged.
- **US-04, reserve without a target.** Repeat with 8,000 RUB in Groceries, 2,000 in Cafés, 5,000 in a Health reserve and 5,000 unallocated after Vacation and rent. Expect 1,500 per day. Spend 500 from Groceries, then 1,000 from Health. Expect 1,000 left today and 4,000 in Health. A payment from the reserve must not charge the daily allowance again.
- **US-08, [upgrade example](DATABASE.md#upgrade-example).** Start with 10,000 RUB on a card, 10,000 already assigned to Vacation and 40,000 left on a formerly excluded deposit after a 1,500 purchase. Compare zero free before the switch with 40,000 free at activation. Keep 50,000 total cash, 10,000 in Vacation, zero in Groceries, 1,500 spending and zero income. Require zero new financial events or revisions from migration. Only on a separate confirmation add 20,000 to Vacation as opening savings. Expect 20,000 free and no monthly contribution. Correct that purchase to 1,200. Expect 20,300 free, unchanged assignments and one edit revision with the actual prior amount.
- **Migration repeatability.** Run the [three starting paths](DATABASE.md#migration-sequence) separately on disposable databases. Compare each owner's original rows and sequence positions. Allow only the reviewed catalogue additions and required technical fields, including revision advances for mapping and activation. Check empty, already mapped, incomplete and conflicting catalogues. Retry after schema preparation, after mapping and after activation. Expect no duplicate rows, extra revision increments or shifted reporting boundaries. Reject stale drafts and replay only an exact saved request with a live result.
- **US-08, [existing savings](BUSINESS_LOGIC.md#existing-savings-at-setup-or-upgrade).** Compare the upgraded example with a fresh 40,000 opening and 30,000 explicitly assigned alongside the 10,000 card. Both leave 20,000 free. In the fresh example reduce the opening to 25,000 and expect 5,000 free.
- **US-08, [opening reduction with a shortfall](BUSINESS_LOGIC.md#opening-balance-corrections) (D410).** From the same initial state reduce the opening from 40,000 to 15,000 instead. Preview 25,000 cash, 30,000 in Vacation, zero free and a 5,000 gap. Check cancellation, then confirm without an envelope picker or an overdraft prompt. Keep the account and opening IDs. Verify unchanged envelope entries, no extra financial movement and a persistent warning after refresh. Block new allocations, allow D407 expenses and reject a stale correction after a subsequent account movement. In an independent run correct the opening back to 20,000. Expect zero gap and zero free.
- **Upgrade before any assignment.** Preserve an account at −100 RUB. Expect zero free and a 100 gap. Compare with a second account holding 5,100. Expect 5,000 free, zero gap and a separate allocation block for the overdrawn account (D404).
- **US-10, [deletion with a shortfall](BUSINESS_LOGIC.md#closing-an-account-or-correcting-a-setup-error) (D406).** Preview deletion of the original unused deposit. Expect 10,000 remaining, 30,000 assigned and a 20,000 projected gap. Preview and cancellation change nothing. Confirm without choosing an envelope. Expect no new transactions or envelope entries, zero free, an allocation block and a 20,000 warning that survives refresh. Receive 5,000 and expect 15,000 still missing. Receive another 16,000 and expect the warning to clear and 1,000 free. Repeat with sufficient other cash and expect no gap.
- **US-10, retained account history (D324).** In separate runs after opening the deletion preview, confirm a matching reconciliation, record a 40,000 transfer, or spend 20,000 from Vacation and transfer the other 20,000. Reject the old deletion confirmation in each case. For both zero-balance closures check the resulting assignments, 20,000 free and intact history after archiving.
- **US-03, [purchases during a shortfall](BUSINESS_LOGIC.md#purchases-during-a-shortfall) (D407).** Start each run after D406 with 10,000 RUB in cash, 30,000 in Vacation and zero in Groceries. A 1,500 purchase from Vacation leaves 8,500 in cash, 28,500 in Vacation and the same 20,000 budget gap. In a separate run choose “Записать и покрыть позже” for a 1,500 purchase from Groceries. Verify 8,500 in cash, 30,000 in Vacation, −1,500 in Groceries and a 21,500 budget gap. Reopen after saving and compare with the preview. Verify zero free and reject new allocations.
- **US-03, later coverage.** Explicitly move 1,500 RUB from Vacation to cover Groceries. Expect 28,500 in Vacation, zero in Groceries and a 20,000 budget gap. Keep the allocation block and budget warning. Check one account debit, one purchase and 1,500 in spending across both actions. Verify the coverage itself changes only envelope balances and their history. Retry both submissions separately and verify each posts once.
- **US-03, partial coverage (D101–D102, D407).** In a separate run cover 1,000 of the 1,500 deficit from Vacation. Expect −500 in Groceries, 29,000 in Vacation, 8,500 in cash and a 20,500 budget gap. Show 500 still to cover. Expect one purchase and one account debit.
- **US-18, [reduction after separate coverage](BUSINESS_LOGIC.md#reducing-a-purchase-after-separate-coverage) (D409).** Start from the full 1,500 move from Vacation to Groceries. Correct the purchase from 1,500 to 1,000. Expect 9,000 cash, 500 in Groceries, 28,500 in Vacation, a 20,000 gap, zero free and a single 1,000 expense. Check the original reallocation entries are unchanged. Retry and check no second credit. Separately start with 2,000 free and zero in Groceries. Confirm a 1,500 linked top-up with the purchase and reduce it to 1,000. Under D393 expect a 1,000 linked top-up, zero in Groceries and 1,000 free.
- **US-18, [table relationships](DATABASE.md#worked-example-from-opening-to-deletion).** Rehearse both coverage paths. Compare account movements, expense line, version reference and event sources across an amount edit. Confirm the original type survives event replacement. On deletion keep the independent reallocation and remove purchase-specific events. Check the same transaction UUID in three revisions, no purchase in current totals and no extra debit or free funds from a duplicate submission.
- **US-08, [overdraft warning](UI_UX.md#transaction-entry) (D404).** Start with 50 RUB on a card, 500 in cash and 150 in Groceries. A fully funded 150 purchase on the card should warn about −100 on that card despite a positive total. Add 150 of missing card income and expect the restored draft to project 50 without an overdraft. In a separate run confirm −100, then check the account against a bank balance of −100. Expect a match with no adjustment. A later receipt in cash leaves the card unchanged and triggers no repeat warning or repayment prompt. Verify a larger overdraft requires confirmation again. With two negative accounts, verify the allocation block lifts only after both clear.
- **US-08, [Envelopes warning](UI_UX.md#stage-34-preview-review) (D413).** On an ordinary overdraft, verify one warning beside Baksik with the affected account, signed balance and account link. Repeat with a 20,000 budget gap and zero free. Check the link to Accounts, the intact summary, no strip above groups and normal layout after resolution. Verify both themes, narrow widths and keyboard focus.
- **US-03, [purchase summary](UI_UX.md#quick-expense-entry) (D414).** Enter 1,500 against 500 in Groceries. Verify one comparison of 500 with −1,000 on deferral, −800 with 200 applied, and zero with 1,000 applied. Change the payment account and verify the envelope remains the subject of the comparison. Change the envelope and amount, then clear the selection. Check for stale or duplicate amounts. Keep the D404 warning distinct. Verify the sufficient and new-envelope paths in both themes on desktop and phone.
- **US-18, [optional restoration](BUSINESS_LOGIC.md#increasing-a-corrected-receipt) (D405).** Rehearse the 50,000 to 40,000 RUB correction with 6,000 free and 4,000 released from Vacation. Correct back to 50,000 and test both choices. Expect one receipt, no spending and 10,000 free if declined or 6,000 free if accepted. In another run correct to 42,000 first and accept 2,000. At 50,000 only 2,000 remains to offer. Check retries and comment edits never duplicate a release or top-up.
- **US-18, restoration boundaries.** Test multiple reductions and envelopes, an unrelated receipt, insufficient free funds, an archived envelope and D404. Reject stale or cross-budget choices. A failed save must roll back both journals and the revision. For the proposed source links, verify that eligible receipt deletion and expiry of the snapshots preserve actual releases and refills.
- **US-08, [free-funds history](BUSINESS_LOGIC.md#start-of-free-funds-history) (D403).** Switch at midday with 20,000 RUB in cash fully assigned. Check the same day immediately before the switch (unavailable), at the switch (zero free) and after a receipt of 500 (500 free). Verify earlier account balances, income, spending, transfers and envelope entries remain available. Repeat the upgrade and check that the start is unchanged and no financial entries were added. Correct a pre-upgrade classification-only expense down by 300. Expect 300 free at the switch and 800 after the receipt, with earlier free funds still unavailable.
- **US-18, proposed corrections.** Assign 1,000 RUB independently, then spend it from a savings account. Deleting the purchase should restore the 1,000 assignment. Repeat with a purchase funded entirely by a linked top-up. Deleting that purchase should restore 1,000 free and leave the envelope empty. Preserve independent allocations in both cases.
- **US-18, historical corrections (D402).** Rehearse the [31,500 RUB example](BUSINESS_LOGIC.md#historical-purchases-after-the-transition). Expect 10,000 free after the explicit assignment, 10,300 after the edit and 11,500 after deletion. Verify no change in Vacation or Groceries. Repeat with a legacy category and an envelope used only for reporting. Change the paying account, date, label and comment separately. Keep the original treatment and check the first revision against the actual earlier row. Retry a deletion after expiry. Expect no duplicate credit.
- **Upgrade boundaries.** Enter a new backdated purchase under D407. Verify both immediate funding and explicit deferral even when the effective date precedes the upgrade. Check an existing funded purchase retains its links and a missing consumption event fails verification. Compare signed remainders for positive, zero and negative formerly excluded balances. Preserve old request results, physical IDs, sequence positions after the first successful run and one stable UUID per operation across a repeated upgrade. Test that an old unsigned or stale form cannot post under the new rules.
- **First sign-in after upgrade (D412).** Open the usual destination without an upgrade notice, acknowledgement or automatic assignment. Compare the summary with the verified totals. Repeat with an active overdraft and with a funding gap. The corresponding warning must remain visible.
- **US-03, [backdated classification](BUSINESS_LOGIC.md#backdated-purchase-classification) (D408).** Record one Health purchase on June 5 as Everyday. Change the type to Reserve on June 7. On June 10 record a different June 5 purchase for 1,500 RUB. Expect Reserve, one 1,500 debit and one expense dated June 5. Preserve the earlier Everyday classification. Repeat with several type changes on the purchase date and with entered or prefilled times before and after each change. Always use the type at first save without a historical type prompt. Verify a later rename updates both display names and a later type change or deferred settlement never reclassifies either purchase.
- **US-18, internal history (D400).** Start with 3,000 RUB on a card and 500 in Groceries. Post 1,500 with a 1,000 linked top-up. Edit to 1,200 with a 700 top-up. Expect two revisions, one current purchase, 1,200 spending and 1,800 on the card. Delete the purchase. Expect a third revision, no purchase in current totals, 3,000 on the card and the original 500 assignment. Confirm a comment-only edit in a separate run. Check a transfer and fee appear in one revision.
- **Revision integrity.** Verify that a failed history insert rolls back every related write. Preview, cancellation, stale confirmation, an unchanged save and an exact retry add no revision. Deny a second owner access. Check that the first edit of an older operation captures its original values without fabricating a creation event.
- **Retention (D401).** Keep an active operation's full history beyond 30 days. Check the instant before and at expiry measured from deletion, including an old backdated purchase. Run cleanup twice. Verify removal of the whole expired chain without affecting balances, retry protection, other operations or other owners. After a backup restore, reapply expiry before exposing history. In 1.0 verify that restoring a transaction before expiry prevents cleanup.
- **Validation.** Check zero and a shortfall of 0.01 RUB, a negative aggregate before any assignment, one overdrawn account with a positive aggregate, a 500 reconciliation decrease with 200 free and 300 explicitly released, and the [grocery example](BUSINESS_LOGIC.md#plans-funding-and-spending). Test a prior month, same-time events, midnight, later times today, stale confirmations, concurrent withdrawals, exact retries, changed choices, a second owner and forced rollback.
- **Upgrade checks.** Compare original rows before and after the migration on disposable PostgreSQL. Preserve historical `outside_budget` snapshots and classification-only purchases without replaying them. Verify old account creation and transaction retries recover the same IDs without new postings. Reject changed payloads. Run `python manage.py verify_balances` and check movement totals, assignment totals and event sources independently. Inject a wrong owner, missing fee link and invalid event shape. Verify diagnostics without private data and test guarded downgrade.

## Envelope archive (0.3.0, stage 2.7)

Run `python -m pytest -q tests/test_envelope_lifecycle.py tests/test_envelope_lifecycle_browser.py` after [local setup](ENGINEERING.md#local-checks).

1. Archive a starred envelope at zero. Verify archive counts, appearance, history and the cleared star. Check links on active and archived categories, including a child with a different parent default. Its fallback must stay disabled.
2. Search by name and inspect the read-only history. Restore with and without a name collision. Check that restoration leaves stars and links unset. Only a rename adds a version.
3. Cancel deletion, then confirm removal of an unused envelope. Check that a linked or used envelope cannot be deleted. Simulate a nonzero balance before confirmation and a failed revision write. Verify no partial changes. Race archive and deletion in separate sessions and check that only one action commits.
4. Compare the archive table, phone cards, action spacing and keyboard behavior with the account archive in both themes. Include a short window, long names and an empty archive.

## Envelope movement history (0.3.0, stage 2.6)

Run `python -m pytest -q tests/test_envelope_history.py tests/test_envelope_editor_browser.py -k history` after [local setup](ENGINEERING.md#local-checks).

Open an envelope from a past month. Check the dialog starts there. Move across a year boundary without changing the overview. Apply a movement type and parent category, then try one child. Compare the summary before and after filtering. Check reset, cancellation and reopening another envelope. Test both themes at desktop and phone widths.

Use an injected month in tests only. Include a nonzero opening balance, allocations, reallocations and expenses in different subcategories. The parent matches its children. The opening balance appears only without filters. A category default alone never turns an account transaction into an envelope movement.

## Category defaults (0.3.0, stage 2.5)

After [local setup](ENGINEERING.md#local-checks), use Chromium or append `--browser-channel chrome` for local Chrome.

```sh
python -m pytest -q tests/test_envelope_links.py tests/test_envelope_selection.py tests/test_envelope_migrations.py
python -m pytest -q -m browser -k "link_categories or reassign_one_child or choose_default"
```

In the envelope editor select a whole category, exclude one child and save. In Settings change the parent default. Verify the preview lists the inheriting child and preserves the exception. Cancel to inspect the draft, confirm and reopen. Return the excluded child to inheritance. Check both themes at 1440 and 390 px. From an expense, create a category with a default and verify the original amount remains in the expense draft.

## Review after 0.2.0

**Expense shortcuts (D359–D360).** The follow-up run passed 181 targeted checks in two batches. Run `python -m pytest -q --browser-channel chrome tests/test_expense_form.py tests/test_income_form.py tests/test_account_interactions.py tests/test_account_create_form.py` for the core cases. Include the phone editor with an opening correction available and an account with subsequent movements. After choosing an icon, move straight to a color and press Space. The palette keeps keyboard focus even when the icon dialog's close event arrives later.

**Phone layout and panel consistency (D357–D358).** Run `python -m pytest -q -m browser --browser-channel chrome` with PostgreSQL. Set `HISTORY_SCREENSHOTS` to a local directory to capture the history and its filters.

The local run passed 711 non-browser checks and 158 Chrome checks in separate batches, including pinned previews, entry shortcuts and transfer balances. A mixed-version check reproduced the missing icon backgrounds and inline spending types with the old category stylesheet. Reload with the versioned assets and verify that the icons have their gradients and each spending type sits below its name.

- Compare the panel backgrounds, title fonts, borders, corners, shadows and padding against Home in both themes. Check the first card and the desktop columns around the 860 px and 1140 px breakpoints. Check both edges of the Home artwork at narrow and wide aspect ratios.
- At 320 and 390 px check the account name, arrow and separate balance display for each movement and reconciliation. Tap the arrow and the name. Check amounts with kopecks, category preview alignment, the icon group selector and both footer rows. Repeat on a short landscape screen with scrolling.
- Compare zero to four desktop expense shortcuts, zero to five phone expense shortcuts and zero to three income sources. Check the 12 px account inset, the position of “Все” and equal shortcut widths within each row. In the mobile account editor check that the pinned balance appears once and both actions stay on one line. On transfer, align both rows with their column labels and check that 108 000,25 ₽ fits at 320 px.
- In the account and catalogue editors, scroll to the palette and change the last color. Repeat with the icon first and with the color first. Verify the pinned card updates without scrolling back. Check the field above the palette, the footer and the focused field for occlusion, including in landscape.
- At 390 × 912 and 390 × 844, open account settings in an empty draft. Check that the last switch fits above the footer without scrolling. On a shorter phone check that scrolling reaches it. Expand and collapse additional settings in expense, income, transfer and transaction edit forms. If the panel fits in the viewport, a gap above the dialog must not force the form to scroll.
- Compare account, category and income source creation and editing side by side at desktop width. Check the 930 px dialog, equal columns, aligned name and icon fields, full palette and bottom-aligned preview. Switch between category and subcategory at the 760 px breakpoint. Open source creation from an income draft and compare it with Settings. Check that the payout schedule stays disabled and that archive is only offered when editing.
- Expand the history filters. Check matching widths and alignment of type and account, amount limits, full-width category and reset controls. Select a transfer, reset and check the totals again. Keep the desktop filter row intact.

**Shared controls and category footer (D355–D356).** The local PostgreSQL and Chrome run passed 859 tests with `python -m pytest -q --browser-channel chrome`. A follow-up run passed 64 browser cases after adjusting the navigation at 1140 px and scrolling for short viewports. These cases overlap the full run.

- Compare Home, Accounts, Transactions and Settings in both themes. Check header alignment and horizontal overflow at 320, 390, 1140 and 1366 px. Compare [common dimensions](UI_UX.md#shared-controls-d237), including field labels, controls, dialog spacing and action groups.
- Open a category with a child. Verify that archive and disabled deletion appear together in the footer, with the reason visible. Compare the button styles with Home. Keep both rows visible while scrolling on a portrait phone. At 427 × 240 px, scroll the whole form to reach the name and all actions. Check an eligible child, an income source and a new category separately. Verify that archive and deletion still require confirmation and that cancellation returns focus.
- Run `python -m pytest -q --browser-channel chrome tests/test_catalogue_action_interactions.py tests/test_transfer_browser.py tests/test_shell.py` against a disposable test database for the footer, cross-page action and navigation checks.

- Open a saved sign-in URL with an active session. Check the Home fallback for self-references, including a relative URL and encoded path segments. Keep a safe Accounts destination. Reject an external destination. After signing out, reopen the bookmark and check the sign-in form.
- Compare Profile at 320, 390, 1140, 1440 and 1630 px with short and long logins in both themes. Check equal action widths, readable labels and a clear gap between the text and illustration.

## Account form review (D350–D352)

- Toggle between appearance and settings during creation and editing. Check that the dialog, preview and toggle stay in place, the switches have a 44 px row height and the panel fits without horizontal scrolling. Tab through the visible controls. With reduced motion enabled, verify that the panel switches immediately.

- Create and edit an account. Check that the empty type prompt is absent from the opened list. Verify that “Доп. настройки” starts collapsed, retains draft values when toggled and opens for an invalid comment. Save a change of default account with the section collapsed and check the confirmation.
- Focus the empty name and open “Доп. настройки” with one pointer click. Verify that the bank is inside the section, survives collapse and is excluded for cash. Check all 80 colors on desktop.
- Repeat on a narrow screen using the keyboard. Check that expanding settings keeps the action buttons visible.

## Entry layout review (D349)

- In income, expense, both transfer account fields and balance reconciliation, click the account arrow twice. The second click closes the list and keeps the selected account. Repeat on a narrow screen. Open the list from the balance and check that choosing another account closes it and updates the preview.
- On narrow and wide screens, open each Operations filter and each account, category or income source selector in the expense, income and transfer editors. Click the arrow again and verify the list closes with the original value.
- Verify equal amount and account widths for income and expenses. Open “Все”, search, select an item and repeat with Escape and an outside click. Check that the dialog and footer retain their bounds. On short screens check the bottom sheet. Scroll long lists independently.
- With three active accounts, verify that “Выберите счёт” appears only in the empty recipient field and never as an option in either open list.
- Verify paired transfer accounts, equal amount and fee widths and the total debit below the preview. Check both themes and narrow screens.

## Version 0.2.0 local verification

The transaction history branch ran the [local checks](ENGINEERING.md#local-checks) with Python 3.13, PostgreSQL 17 and Playwright in Edge. The final split runs passed 704 non-browser tests and 124 browser cases. The expanded expense editor check then passed all four combinations of light and dark themes at 390 and 1366 px, bringing coverage to 126 distinct browser cases. After owner feedback, 13 focused account checks and 27 reconciliation and history checks passed. These focused runs overlap earlier checks.

The owner completed local acceptance. Items 01–35 passed, including month navigation after aligning the test dates (08), opening history from Home (09) and keeping separately recorded income after canceling an expense (34). Item 36 was skipped manually. The [pagination test](../tests/test_history_page.py) checks loading the 51st transaction, editing it, retaining the scroll position and recalculating the day total. Items 02 and 22 led to the approved account layout and reconciliation hint (D340–D341). The owner accepted 0.2.0. [PR #12](https://github.com/Mei-py/Nvelope/pull/12) merged into main at `a9a7756`. Both Ruff and smoke passed in the [main workflow](https://github.com/Mei-py/Nvelope/actions/runs/52282639515), including server and browser tests.

```powershell
python -m pytest -q -m "not browser"
python -m pytest -q -m browser --browser-channel msedge
python -m pytest -q tests/test_history_page.py -k edit_and_delete_expense --browser-channel msedge
```

Ruff lint and formatting, dependency checks, Django system checks, migration drift and pending migration checks passed. The rebuilt local web service and PostgreSQL passed health checks. The account verification command reported zero mismatches after migration 0006.

## Personal budgets (D256)

Verified Europe/Moscow on Windows and Docker, including an upgrade from a restored pre-budget backup with zero missing budgets.

After [local setup](ENGINEERING.md#local-checks), run `python -m pytest -q tests/test_budgets.py tests/test_budget_migrations.py` for the focused suite. Inspect the schema with `python manage.py sqlmigrate budgets 0001`. Run `python -m pytest -q --browser-channel msedge` for the full local suite.

[Budget tests](../tests/test_budgets.py) exercise rollback with autocommit enabled before each supported entry point. Separate PostgreSQL connections compete for one owner. Calendar tests cover local midnight, month and year boundaries and daylight saving time. The [migration test](../tests/test_budget_migrations.py) reverses and reapplies the backfill on disposable data.

- Test a clean install and an upgrade with existing users. Verify one empty budget per user, preserved credentials, sessions and themes, and no duplicates when the backfill logic runs again.
- Exercise Django admin user creation, `createsuperuser` and `create_user()`. Check automatic provisioning, duplicate rejection and protection against cascading user deletion. Verify no financial models in admin.

## Account storage (4.2.2)

Verified an upgrade from a restored pre-account backup with empty account and movement tables and zero missing budgets.

Run `python -m pytest -q tests/test_accounts.py tests/test_account_migrations.py tests/test_budget_migrations.py` after [local setup](ENGINEERING.md#local-checks). Inspect the generated SQL with `python manage.py sqlmigrate accounts 0001`.

- [Storage checks](../tests/test_accounts.py) cover exact amounts, text limits, active names, styles, archive rules, protected references and database constraints. Independent connections race on active names, default flags, creation keys and opening movements. Each pair must yield one commit and one unique violation.
- [Upgrade checks](../tests/test_account_migrations.py) reverse and reapply the empty schema in a disposable database. They verify user credentials, session, theme, budget timezone and revision. Never reverse the initial schema on a populated financial database.

## Account creation service (4.3)

Run `python -m pytest -q tests/test_account_creation.py` after [local setup](ENGINEERING.md#local-checks). The [tests](../tests/test_account_creation.py) use fictional data and real commits on a disposable PostgreSQL database. They check openings and defaults, ownership, local midnight, stale versions, retries after edits or archiving and rollback at three write boundaries. Concurrent callers race identical submissions, conflicting payloads, distinct first accounts and explicit default replacements. The lock test checks pg_blocking_pids while an independent budget commits.

## Account edits and reporting (4.4)

Run `python -m pytest -q tests/test_account_edits.py tests/test_account_reporting.py` after [local setup](ENGINEERING.md#local-checks). The [edit tests](../tests/test_account_edits.py) cover ownership, default replacement, stale and altered confirmations, calendar rollover, rollback and competing writes. The [reporting tests](../tests/test_account_reporting.py) cover independent inclusion switches, group sums, ordering, private suggestions and one-statement diagnostics during concurrent updates.

Run `docker compose exec web python manage.py verify_balances`. A clean run returns zero and prints checked and mismatch counts. Missing openings, movements before opening, future dates or balance discrepancies cause a nonzero exit. The command never repairs rows. A separate command failure also exits nonzero.

## Cash movement storage (2.2)

With the [local settings](ENGINEERING.md#local-checks) loaded, inspect the SQL with `python manage.py sqlmigrate accounts 0002` and `python manage.py sqlmigrate transactions 0001`. Run `python manage.py migrate --plan`, `python manage.py migrate --noinput`, `python manage.py migrate --check` and `python manage.py verify_balances`.

Run `python -m pytest -q tests/test_cash_models.py tests/test_account_reporting.py tests/test_account_opening_view.py tests/test_catalogue_migrations.py` against disposable PostgreSQL. Check signed movements, source ownership, active parent scope, category protection, line amounts, duplicate submission keys and guarded rollback. The [migration test](../tests/test_cash_models.py) checks opening data across downgrade and upgrade. The local upgrade preserved five accounts and five opening movements with zero balance mismatches. Separate runs of `python -m pytest -q -m "not browser"` and `python -m pytest -q -m browser --browser-channel msedge` passed 405 server tests and 58 browser tests.

## Reconciliation storage (3.2)

Run `python -m pytest -q tests/test_reconciliation_models.py tests/test_reconciliation_migrations.py tests/test_transfer_migrations.py` on disposable PostgreSQL.

- Post a missing 500 RUB grocery purchase against 45,000 RUB. Confirm a match at 44,500 RUB and verify the purchase is the only debit.
- Check both adjustment signs at kopeck precision, unchanged income and spending, account ownership, archived accounts, timestamps and unique links. Confirm that `verify_balances` detects broken adjustment links even when journal totals still agree.
- Exercise downgrade and upgrade with existing transfers. Reject rollback that would lose a confirmation, adjustment or retry key. Test partial upgrades separately.
- For a local upgrade, compare financial table checksums before and after migration. Run `python manage.py migrate --check` and `python manage.py verify_balances`. The local upgrade preserved the existing records, created an empty reconciliation table and reported no balance mismatches.

## Reconciliation service (3.2.2)

Run `python -m pytest -q tests/test_reconciliation_services.py tests/test_posting.py` against disposable PostgreSQL.

- Preview 44,500 RUB against 45,000 RUB. Save a 500 RUB grocery purchase in another session. Reject the old adjustment, refresh the preview and confirm a match at 44,500 RUB without another debit.
- Repeat with a 300 RUB purchase. Adjust only the remaining 200 RUB. Verify that spending includes only the purchase and the confirmed check points to the adjustment.
- Retry after a lost response and after a later posting. Verify an identical retry returns the original check. Reject changed input or a different action under the same key. Race two confirmations and race a confirmation against income.
- Check signed amounts, a corrupt journal, stale previews, ownership and rollback after an interrupted write. Confirm a match never creates an adjustment, even if the account changes before saving.

## Reconciliation dialog (3.2.3)

Run `python -m pytest -q tests/test_reconciliation_views.py tests/test_reconciliation_browser.py tests/test_account_interactions.py --browser-channel msedge` with the [local settings](ENGINEERING.md#local-checks).

- Exercise the [account review scenarios](#reconciliation-archive-and-account-history), including the account editor shortcut, a non-default account and all three missing transaction types. Check that unsaved account edits survive an attempted shortcut.
- Lose the response to a successful adjustment and retry. In another tab, record income that eliminates a difference. Verify that the stale adjustment requires a fresh decision and leaves the income intact.
- Compare both states with the [approved previews](UI_UX.md#account-reconciliation-archive-and-details) in both themes. Check that the action list starts collapsed and the comment and buttons fit at 320 px.

## Transfer storage (3.1)

Review the [schema](DATABASE.md#transfer-storage-in-stage-31-d316) with `python manage.py sqlmigrate accounts 0003`, `python manage.py sqlmigrate transactions 0002` and `python manage.py migrate --plan`. Run `python -m pytest -q tests/test_transfer_models.py tests/test_transfer_migrations.py tests/test_account_reporting.py` on disposable PostgreSQL.

Verify transfer and fee signs, timestamps, account ownership, unique links, mandatory principal legs and optional uncategorized fees. Test a valid replacement pair with only one link selected for saving. Require rejection and unchanged links. Verify that missing links and mismatched timestamps fail `verify_balances` even with matching journal totals.

On the test database only, reverse to accounts.0002 and transactions.0001, reapply and check existing records. Reversal must fail when it could discard a transfer, a transfer movement or a transfer retry key. For the forward upgrade, compare existing data before and after `python manage.py migrate --noinput`. Run `python manage.py migrate --check` and `python manage.py verify_balances`.

The local upgrade preserved the existing budget, account, movement, expense line and submission checksums. Balance verification found no discrepancies.

## Transfer posting (3.1)

Run `python -m pytest -q tests/test_transfer_services.py tests/test_posting.py` against disposable PostgreSQL. Compare both preview balances and total debit with posted amounts. Check that the preview does not write. Use 45,000 RUB and 8,000 RUB as opening balances. For 10,000 RUB without a fee, expect 35,000 RUB and 18,000 RUB. With a 100 RUB fee, expect 34,900 RUB and 18,000 RUB. Verify that only the second case has a fee movement and neither creates an expense line.

Exercise a fee that by itself triggers an overdraft, stale confirmations, account and date boundaries, invalid amounts and missing journal data. Fail a write and verify that neither account changes. Retry with the same key and compare with two intentional transfers. Race a transfer against an income using the same key and revision. Expect one result and one revision increment. Independent budgets may reuse a key.

For a backdated transfer, use both current balances after a later income and expense. Simulate another posting between reading the accounts and their journal totals. The preview should report a stale revision.

## Transfer entry (3.1)

Run `python -m pytest tests/test_transfer_views.py tests/test_transfer_browser.py tests/test_home.py --browser-channel msedge` with the local test database configuration.

Use the [transfer scenarios](#transfer-entry) below. Also test owner isolation, stale data, a lost response and retry, keyboard focus, oversized pasted amounts and narrow screens. Compare both fee states and themes with the [approved designs](UI_UX.md#transfer-entry-q483q491).

Local verification passed all 41 focused tests. Visual checks covered widths of 320, 390, 768 and 1366 pixels.

## Cash posting (2.3)

Run `python -m pytest -q tests/test_posting.py tests/test_cash_models.py tests/test_account_reporting.py` on disposable PostgreSQL. Cover backdated purchases, later times today, optional sources, a separate income while an expense is pending, overdraft confirmation, used categories, invalid history and rollback after the final insert. Race two purchases at the same revision. With one shared key both callers recover the same movement. With distinct keys only one succeeds and the other must refresh. Check that changing the payload under a used key fails.

Local stage 2.3 runs passed 448 server tests and 58 Edge browser tests. Browser coverage concerns existing screens. Cash entry forms are pending.

## Expense entry (3)

Run `python -m pytest -q tests/test_expense_form.py --browser-channel msedge` with the local settings loaded. The [suite](../tests/test_expense_form.py) covers ownership, CSRF, category ordering, decimal projections, revision conflicts, repeated entry, a lost response after commit, mobile overdraft confirmation, switching accounts, inline account and category creation, subcategory search and missing income with a new source. Verify that an unavailable reference leaves the income draft editable and that cancelling a purchase keeps saved income. Compare the [four screenshots](UI_UX.md#quick-expense-entry) at 1366 × 768 and 390 × 844.

## Initial Home in 0.2.0

- Open and collapse “Фильтры” and “Доп. настройки” in the transfer and movement editor. Sample the start, middle and end of expansion and collapse. Check that the top fields stay put and the form body has no vertical overflow when its expanded content fits. Reverse a transition, try keyboard navigation, verify reduced motion and retain typed values. Check that each empty filter shows “Все” only when closed and can be cleared independently. Compare mouse hover and keyboard focus on the period control.

- Compare summary heights and mascot sizes on Home, Accounts and Transactions at the same viewport width. Check side-by-side cards above 860 px and stacked cards at smaller widths. Check long amounts, both themes, account visibility, history filtering, failed refresh and retry. Keep the action buttons accessible throughout.

- With two active accounts, compare Expense, Income and Transfer on Home and Transactions. Check Transfer on Accounts too. Verify matching colors, borders, corners, shadows and icons on desktop and mobile in both themes.

Run `python -m pytest -q tests/test_home.py tests/test_shell.py --browser-channel msedge`. Verify first-account creation, both entry dialogs, the refreshed total and confirmation, read-only details and month navigation during a theme save. Check the [four empty sections](UI_UX.md#initial-home-in-020) in both themes. Confirm warnings sit above payments. Check that transfer becomes available with a second active account and allocation stays disabled.

With an opening balance of 500 RUB, add 200 RUB of income and spend 125 RUB. Expect a current total of 575 RUB and a monthly difference of 75 RUB. Switch to an empty month. The total stays at 575 RUB while all summary rows become zero and recent activity clears. Check that the Operations URL carries the selected month. The history list is a later block.

Local verification covered 487 non-browser tests and 72 Edge tests in separate runs. Both Docker services were healthy and `verify_balances` reported zero mismatches.

## Income entry (4)

Run `python -m pytest -q tests/test_income_form.py tests/test_expense_form.py --browser-channel msedge`. Verify source ranking, optional sources, balance projections, ownership, CSRF, lost responses, a delayed editor request and cancellation after inline creation. Recheck missing income from an expense, including manual time entry. Compare both themes at 1366 × 768 and 390 × 844 and check scrolling at 320 × 640.

The full local runs passed 478 server tests and 67 browser tests. Final review added a concurrent archive scenario. The subsequent combined form run passed 40 tests, including ten browser scenarios. If a selected income source becomes unavailable while a draft is open, require a replacement or an explicit choice of “Без источника” before posting.

## Catalogue models and migrations (4.8)

Run `python -m pytest -q tests/test_catalogue_models.py tests/test_catalogue_migrations.py` against disposable PostgreSQL. Verify shared style validation, root and child inheritance, same-budget parent validation, SQL CHECK and foreign key enforcement, active name uniqueness across category levels, Cyrillic case handling with distinct Е and Ё, the reserved income source name and concurrent duplicate inserts. Verify a populated upgrade and empty catalogue reversal preserve the existing user, session, preferences, budget, account and opening movement. The [category service tests](#category-services-49014902) cover multi-row archival and restoration under the budget lock.

### Cross-catalogue isolation

Use two budgets with identical names for accounts, categories and sources. Verify independent totals and defaults. Substitute foreign identifiers in pages, fragments, suggestions, previews, writes, archive actions and parent selection. Verify no disclosure or mutation.

## Category services (4.9.0.1–4.9.0.2)

Run `python -m pytest -q tests/test_category_services.py` against disposable PostgreSQL. Verify creation and editing of two levels, branch inheritance, canonical names, foreign parent and target denial, stale revisions and no-op edits. Archive one child before archiving its parent, then restore the parent and confirm that the earlier child remains archived. Reject missing or altered confirmations, active-name and proposed-name conflicts, and replacement IDs outside the affected group. Verify rollback and preservation of existing account balances and opening movements.

Run `python -m pytest -q tests/test_category_deletion.py`. Confirm deletion of one unused active or archived row. Block deletion with any active or archived child, including a child inserted after preview. Reject tokens from other actions or targets, stale revisions and foreign ownership. Verify rollback if the revision write fails and confirm existing accounts and movements are preserved.

## Income source services and catalogue transactions (4.9.0.4–4.9.0.5)

Run `python -m pytest -q tests/test_income_source_services.py tests/test_catalogue_concurrency.py`. Check normalized active names, the reserved name, valid style IDs, ownership, archive and restoration with a replacement name. Confirm saved style and account data are preserved. Roll back each logical write on a failed revision update. Race account, category and source creation with a shared revision and require one committed result. Verify an independent budget can write while the first is locked. Race branch restoration against a source edit and require a complete restoration or complete rejection.

## Block 4 final verification

The full `pytest -q --browser-channel msedge` run passed 439 tests against PostgreSQL. Initial Chromium CI exposed a queued close-event race in discard confirmations. After the fix, 14 focused browser tests passed in both Chromium and Edge, including the new [discard regression](../tests/test_shell.py). `pip check`, `ruff check .`, `ruff format --check .`, `manage.py check`, `manage.py makemigrations --check --dry-run` and `manage.py migrate --check` passed.

A comparison of ordered budget, account, movement, expense category and income source records before and after a local PostgreSQL container restart produced identical digests. Both containers were healthy afterward, and `docker compose exec -T web python manage.py verify_balances` reported `checked=4 mismatches=0`. Independent finance, security, design and code reviews completed, including 14 desktop and phone screenshots. The owner accepted block 4. See the [pull request](https://github.com/Mei-py/Nvelope/pull/5) for hosted CI results.

## Skeleton verification

| Local verification | Result after the port change |
| --- | --- |
| PostgreSQL / Django | 17 / 5.2.20 |
| Host binding | `127.0.0.1:25438` |
| Applied migrations | 20 |
| pytest with Microsoft Edge | 58 passed |

Run `docker compose config --quiet` and `docker compose up --build --wait --wait-timeout 120`. Check [local startup](DEPLOYMENT.md#local-startup) and verify the binding with `docker compose port db 5432`. Local PostgreSQL occupied 5432 and Windows excluded the former port 55438. CI sets its own port.

In a disposable project, verify that a marker row and applied migrations survive `docker compose down` followed by `docker compose up --wait --wait-timeout 120`. Expect HTTP 200 from `/health/`. Run `python -m pytest -q --browser-channel msedge` locally. Review hosted Chromium results separately in the pull request.

## Access verification

Test sign-in, password visibility, password changes and sign-out at 1366 by 768 and 390 by 844. Check concurrent sign-ins with mixed and invalid credentials. Verify fresh test database creation and upgrades over block 1. Check financial isolation when the first financial models ship.

## Shared shell verification

Use the [local checks](ENGINEERING.md#local-checks) and the [verified baseline](#skeleton-verification). The shared control fixtures use test forms without application routes. Repeat picker checks in their first product forms.

- [Shell](../tests/test_shell.py). Check all eight protected routes, desktop navigation, month changes, themes and notifications at 320, 390 and 1366 CSS pixels. At both phone widths, open the mobile menu immediately after resizing. Escape restores focus and selecting Settings closes the menu.
- Preferences. Change theme outside Home, navigate, reload, sign out and sign back in from an independent phone context. Check persistence and isolation between users. Simulate HTTP 500 and verify rollback and retry. Test CSRF, ownership, invalid choices and duplicate rows. Verify `access.0002_userpreferences` with `python manage.py migrate --check`.
- [Controls](../tests/test_controls.py). Check both themes, keyboard input, disabled actions, field errors and narrow layout. A password validation error must preserve dark mode. Review sign-in, profile and password screens separately.
- Dialogs. On Home and Settings, check the password dialog with Escape, backdrop and close button, draft retention, validation, failed submission, retry and automatic success dismissal. Test deletion confirmation without a financial write. Dismissing a success notice must leave the warning visible.
- [Palette](../tests/test_palette.py). Compare all 80 IDs, their order, names and six shades each with the [specification](design/envelope-palette.md). Check invalid input, keyboard, pointer and narrow-screen theme changes. Restore every saved ID and accept `01` with its leading zero.
- [Icons](../tests/test_icon_picker.py). Compare 482 IDs, names, paths and 15 groups with the [review snapshot](design/icon-picker-review.html). Check invalid input, both themes, keyboard navigation, group jumps, confirmation, cancellation, reopening and discarding a parent edit. Restore `nature-cottage` and validate a change to `home-house`.
- Catalogue migration. Both flattened JSON catalogues matched the original CSV rows in order, including all 480 shade values.

### Dialog and deployment checks

The [palette dialog test](../tests/test_palette.py) submits an empty color field to a simulated HTTP 422 endpoint. Check that one error describes all 80 radio buttons, focus moves to the first option and closing the dialog removes the error and its associations. The [password retry test](../tests/test_shell.py) checks that the accessible button name follows the visible action during saving and after a simulated HTTP 500.

The isolated Compose image loaded both JSON catalogues (15 groups, 482 icons and 80 colors). The running local service returned HTTP 200 on `/health/`. Edge loaded Manrope on the sign-in page without horizontal overflow at 320, 390 and 1366 CSS pixels.

## Security and recovery

- Verify an administrator can reset a test password, the old password stops working and no financial views appear in Django admin.
- For both application and admin sign-in, verify that four failures still allow a valid login. In separate tests, verify that five failures within 15 minutes trigger a 15-minute restriction, that older failures expire and that access resumes after the restriction ends.
- Use two synthetic users. Verify direct URLs, fragment requests, reports and submitted references cannot disclose or modify the other user’s records.
- Check normal and failed requests for sensitive data in logs. Verify deployed access requires HTTPS and credentials stay out of version control.
- Check the daily encrypted backup schedule, separate storage and 30-day retention. Restore a backup into an isolated database and compare balances and history with the source snapshot.

## Sign-in and first use

- Verify the password visibility toggle, browser-session expiry by default and a 30-day lifetime when remembered. Verify explicit sign-out ends either session.
- Skip setup immediately. Check calendar mode, an empty budget, Baksik's guidance and the four Home entry points. Verify no sample records or envelopes exist.
- Complete setup with a 10,000 RUB opening balance and manually created categories. Verify exactly one default account, 10,000 RUB available before allocation and zero actual income. Verify only categories explicitly created by the user exist and no envelopes are created automatically. Repeat with the category step skipped and verify the list remains empty (D272). Test optional income setup and both allowance modes.

## Settings

**Stage 4.11.1 verification.** The [overview tests](../tests/test_settings_overview.py) exercise independent empty states, owner-scoped active catalogues and archive counts, escaped names, child icon and parent color inheritance, native branch expansion, live theme changes and long names at 320, 390 and 1440 px.

**Stage 4.11.2 verification.** The [endpoint tests](../tests/test_category_form_views.py) and [browser tests](../tests/test_category_form_interactions.py) cover owner-scoped drafts, CSRF, explicit selections, normalized names, duplicates across levels, parent restrictions, inherited styles, stale revisions, no-op edits, uncertain committed responses and duplicate-safe replay. Browser tests exercise creation, editing, discard, both themes and narrow viewports.

**Stage 4.11.3 verification.** The [source endpoint tests](../tests/test_income_source_form_views.py) and [browser tests](../tests/test_income_source_form_interactions.py) verify owner-scoped draft and save requests, CSRF, explicit style selection, normalized and reserved names, active uniqueness, archived-name reuse, preservation of style on rename, no-op edits and revision conflicts or uncertain responses. Browser tests cover independent category and source dialogs, both themes, narrow viewports and palette scroll reset when reopening a blank form.

**Stages 4.11.4–4.11.5 verification.** The [action endpoint tests](../tests/test_catalogue_action_views.py) and [browser tests](../tests/test_catalogue_action_interactions.py) cover owner scoping, CSRF, signed previews, stale confirmations, repeated requests, selective branch restoration, multiple name conflicts, category deletion, source restoration, dirty editor cancellation, dropped responses, both themes and mobile widths of 320 and 390 px.

- Verify that the personal MVP starts with an empty expense category list and supports manual creation. Check unique names across both levels, valid icon and color IDs, two-level nesting and inherited parent colors and spending types. Expense presets are deferred (D272).
- Verify that a new income source in Settings starts with a blank name and unselected icon and color. Require all three fields, show the neutral preview, and keep the saved style on rename and restoration (D273). Creating a source must create no schedule or estimate. Repeat for inline creation without a search. Check the editable name exception for creation from search (D290).
- Reject blank source names and case or spacing variants of active duplicates and “Без источника”. Test concurrent creation, rename, archived name reuse and restoration conflicts. Allow distinct Е and Ё, other owners and matching expense category names. Verify inline entry offers the existing source when available (D254).


- Reject duplicate active category names within one budget across roots, siblings, different parents and levels. Check creation, renaming and restoration with Cyrillic case variants, extra spaces, blank input and distinct Е and Ё. Preserve display case. Allow the same name in another budget or catalogue (D247, D270).
- Change one subcategory icon and verify the parent and sibling icons stay unchanged. Change the parent color and verify all children reflect it in both themes with their icons intact. A direct submission cannot override a child color (D248).
- For each spending type, verify that all subcategories use the parent type. Verify that changing the parent type updates the whole branch and that a direct submission cannot override a child type (D249).
- Archive one child alone and verify its parent and siblings stay active. Check the parent archive preview excludes that child from its count and names. Confirm, then reject separate child restoration while the parent is archived. Restore the branch and verify the previously archived child stays archived (D250). Verify one fresh UUIDv4 per action, preservation of earlier batches, atomic rollback and clearing of both archive fields on restoration. Reject either field populated alone (D269).
- Verify confirmed deletion and cancellation for unused active and archived categories and subcategories. Reject deletion with active or archived children, transaction history, approved or draft plan references, envelope links or scheduled payments as those modules ship. Add a dependency after preview and verify confirmation deletes nothing. Check cross-owner denial and no cascading deletes (D251).
- Exercise parent and child name conflicts, cancellation, renaming and rollback on failure. Verify no partial changes. As scheduling and financial history ship, check scheduled references across the branch and unchanged balances, spending, transactions and approved plans.

- In both desktop themes check the two-column layout and the eraser illustration in Profile (D354). Scroll long lists and verify both top cards scroll away. Check the mode and today’s available amount in both modes. Verify Budget hides payout dates in calendar mode without hiding source schedules. Expand indented subcategories, check each edit pencil and verify archive counts and inline expansion under the correct list.

- Verify four groups, fixed Russian and RUB, and no duplicate theme control or budget reset in MVP Settings. Set a display name and verify the Home greeting changes while the login stays valid. Start in light mode, choose dark on Home and sign in on another device with the same profile. Check another user's theme stays independent.
- Preview a change to the allowance mode or payout dates. Cancel and verify the original calculation persists. Confirm and verify the selected effective date applies.
- Expand a category, check the icon, name and default envelope, then locate the archive below the list. Try archiving an income source with future payouts. Test cancellation and reassignment separately. Check historical receipts keep their source and the archived source disappears from new entry shortcuts.

## Monthly analytics

- Scroll a long report in both themes. Verify both summary panels stay pinned, expenses use the main text color, income is green and a negative difference is red. Check horizontal dividers, percentage-only shares and three bold, lightly shaded total rows without icons or bars. Hover over linked actuals and verify an underline appears without changing text color.

- From a prior month's contribution and usage cells, verify the correct envelope and month open. Move 5,000 RUB from a goal to a reserve. Expect “Перераспределено” with −5,000 and +5,000 RUB and a zero total. Move it back in the same month and verify the column remains visible with zero net values. Switch to a month with only a withdrawal to groceries and verify the column is hidden.

- Record 150,000 RUB income, 95,000 RUB spending and 40,000 RUB net savings growth. Verify a 55,000 RUB difference and a 26.7% savings rate. Check source and category shares, descending expense order, subcategory expansion and individual and combined savings results.
- In a planned month show a category with 7,000 RUB spent and no plan and another with 4,000 RUB planned and no spending. Hide a category with neither. Switch to a month without a plan and verify actuals and shares remain visible while plan comparisons disappear.
- Open a category amount containing a split purchase and verify the filtered rows sum to the selected amount. Open a source amount and verify only that month's matching receipts appear. From a scrolled report for a prior month, repeat both paths and verify returning restores the same report month and scroll position.

## Savings overview

- Check both creation choices under “Добавить”. Select a past month and verify later activity does not affect its closing balances or results. With a 20,000 RUB plan and 25,000 RUB net growth, show 125% with a full bar. With negative growth show a signed red amount and an empty bar. Without a plan check that the bar disappears and all three monthly figures remain.

- Scroll a long list in both themes and verify both summary cards remain visible. Check that the emergency fund card appears only when designated. Check compact reserves without targets and progress bars for targeted reserves. In May, show 80,000 RUB saved toward 120,000 RUB by August 31 with a 10,000 RUB monthly recommendation. Check the separate monthly result against the user’s plan.

- After contributing 20,000 RUB against a 20,000 RUB plan and using 5,000 RUB, open allocation again. Verify a 5,000 RUB suggestion. Declining it leaves balances intact.
- Plan and contribute 10,000 RUB each to Vacation and Car. Move 5,000 RUB from Vacation to Car. Expect 5,000 RUB (50%) and 15,000 RUB (150%) of net growth, respectively. Combined growth stays 20,000 RUB (100%). Verify suggestions of 5,000 and zero RUB and no combined withdrawal.

- Plan 20,000 RUB, contribute 20,000 RUB and release 5,000 RUB to groceries. Verify 15,000 RUB net growth, 75% fulfillment and a 5,000 RUB shortfall. Spending stays zero until the purchase. Pay from groceries and verify spending increases once and savings usage stays at 5,000 RUB.
- Record 100,000 RUB of opening savings, move 10,000 RUB between goals and reconcile a −2,000 RUB difference. Verify both goal histories, 98,000 RUB combined savings, zero monthly contributions and withdrawals and zero net growth.
- With 60,000 RUB in a 100,000 RUB emergency fund, preview a 5,000 RUB withdrawal by direct purchase and separately by reallocation. Require confirmation showing 55,000 RUB and 55%. Cancel and verify no movements. Confirm the direct purchase and check one withdrawal and one expense.

- Create a goal from Savings and verify a single envelope in both views. Create a reserve without a target or deadline. Designate one reserve with a fixed target as the emergency fund. Check that it appears first and only once, and that at most one reserve holds that designation.
- With 200,000 RUB in goals, 100,000 RUB in the emergency fund and 50,000 RUB in other reserves, expect 350,000 RUB total and 150,000 RUB in reserves. Move existing assigned savings to a savings account. Verify totals and contributions stay unchanged. Fund a chosen goal from unallocated money and another envelope and verify the destination is preselected in both flows.

## Planning drafts and recommendations

- Copy into a draft with a blank, a manual amount and an explicit zero. Verify only the blank fills. Start the month, enter income and an expense and allocate funds. Verify the plan remains a draft.
- Change a recurring payment from 500 to 700 RUB effective March 1. Check February and approved plans retain their amounts, March and later drafts update the payment and explicit category targets persist. Verify payouts of 40,000 and 60,000 RUB total 100,000 RUB once.
- With a 120,000 RUB target, 30,000 RUB saved and January through June inclusive, expect a 15,000 RUB monthly recommendation. Check a deadline later this month gives 90,000 RUB and a reached goal gives zero. Preserve a manual contribution plan.
- Start with 30,000 RUB carried over, including 8,000 RUB unallocated. Plan 100,000 RUB income, 90,000 RUB spending and 20,000 RUB contributions. Verify a −10,000 RUB planned remainder and 8,000 RUB available to allocate before new activity.

## Monthly planning

- Start a blank month. Verify all active categories appear with empty amounts where no plans or payments exist. Add a 3,000 RUB pass to a 10,000 RUB transport target. Verify the plan stays at 10,000 RUB. In another draft add a 7,000 RUB bill to a 5,000 RUB target. Verify the target stays at 5,000 RUB and actual spending remains zero until confirmation, then shows a 2,000 RUB overrun.
- Record groceries directly under the parent. Verify the purchase counts once and no “Без детализации” row appears. Expand a salary source with two dated payments and check an undated estimate for a separate source. Check all active savings and reserve rows, including a recommendation for a dated goal.

- Enter 150,000 RUB expected income, 100,000 RUB expenses and 40,000 RUB planned contributions. Verify 50,000 RUB potential savings and 10,000 RUB planned remainder. Reopen the draft and verify all values persist without a cash movement, allocation or approval.
- Open a future draft and check expanded spending groups, outlined plan amounts including subtotals, and the previous month named on the copy button. Check the savings columns and verify actual contributions appear once the month starts. Collapse a spending group and select its subtotal. Verify its categories appear with amounts intact. Edit one category and check that sibling amounts stay unchanged while the group and section totals update. Check that the banner has room for Baksik and no calculation toggle.
- In both themes, scroll through a long plan and verify the banner with Baksik stays visible without covering the focused row. With income of 120,000 RUB, expenses of 80,000 RUB and planned contributions of 30,000 RUB, check “Остаток по плану” of 10,000 RUB and “Можно отложить” of 40,000 RUB. Raise contributions to 45,000 RUB and verify a red “Дефицит по плану” amount of 5,000 RUB. Return to 40,000 RUB and check the neutral zero remainder.
- Set planned income to 70,000 RUB, expenses to 80,000 RUB and contributions to 5,000 RUB. Verify “Можно отложить” shows zero and the deficit is 15,000 RUB. Approve and check “Утверждён”. Record a receipt and expense in the current month. Verify actuals and variances update while the approved banner stays unchanged. Check editable outlines immediately before the 48-hour deadline and plain locked amounts at the deadline.
- Check the deadline beside the approved status and the savings recommendation column before expiry. Verify both disappear at 48 hours. Check that the approved page has no expense shortcut and expense entry remains available on Home and Transactions. Verify green excess income and neutral shortfalls during the month. With groceries 1,000 RUB over and transport 2,000 RUB under plan, show the grocery remainder in red and the group remainder of 1,000 RUB in neutral text.
- Plan groceries as 8,000, 7,000 and 10,000 RUB by subcategory. Expect 25,000 RUB counted once in the category, group and monthly totals. Include a recurring 800 RUB internet bill and a one-time payment. Reopen the draft and confirm each occurrence appears once. Verify actual spending changes only on payment confirmation.
- Approve a zero-income plan with 5,000 RUB planned spending after a 5,000 RUB shortfall warning. Verify approval leaves existing cash and allocations intact. In a separate month plan 5,000 RUB for transport and spend 5,500 RUB. Expect a red −500 RUB remainder in the expense table.

## Allocation review

### Block 5 implementation checks

Use [isolated Linux checks](ENGINEERING.md#full-linux-checks-before-push). For a focused run on disposable PostgreSQL use `python -m pytest -q tests/test_payment_schedules.py tests/test_bill_management.py tests/test_bill_expenses.py tests/test_distribution.py tests/test_distribution_prompts.py tests/test_allocation_warnings.py`. Use `--browser-channel msedge` when testing with Edge on Windows. Set `ALLOCATION_SCREENSHOTS` to an output directory to capture the synthetic examples.

- Verify the schedule, occurrence and preference migrations, guarded reversal, ownership, month ends, recurrence changes, retained overrides, partial and excess payments and expense corrections. GET cannot create occurrences. Compare the expense match before and after viewing future months.
- Check the receipt threshold, positive opening and retry, warning priority, manual zeros, explicit deficit settlement, optional links, equal-date shares, projected balances, signed review, stale submissions, repeat confirmation and both themes at phone and desktop widths.
- **Restore rehearsal.** A synthetic pre-block-5 schema with a 12,000 RUB account, 4,500 RUB allocation and 800 RUB purchase was dumped in PostgreSQL custom format. A separate empty database restored with `pg_restore -e` passed `verify_balances` before and after migration. The account, two movements, two envelope entries, two funding events, one expense line and two transaction revisions matched. No schedule was inferred. The old expense had a null link. This rehearsal used no working records.

The focused block 5 suite covers 39 cases, including 11 browser scenarios. Run the full Linux suite on the final tree before pushing.


**Partial payments (D427).** Pay 4,000, 2,000 and 1,000 RUB against a 7,000 RUB bill. Delete the middle expense and verify 5,000 paid and 2,000 outstanding. Separately close for 4,000 or pay 7,500. Neither case alters the next bill or creates a second debit.

**Autofill period (D425).** On January 25 the default includes February 23 and excludes February 24. Include an overdue unpaid bill and skip paid bills. Check both month-end choices across December and leap February. Reopen a custom period and verify that the type persists without the date. Manual funding remains available outside the window.

- In the MVP, record 999 RUB and then 1,000 RUB. Only the latter triggers the prompt. Defer and verify both receipts remain available.
- On April 1 in calendar mode, start with 3,000 RUB unallocated, 1,000 RUB in utilities, 5,000 RUB in groceries and 2,000 RUB in transport. Receive 100,000 RUB. With 40,000 RUB still due for required payments this month and no other activity, verify 103,000 RUB is available for allocation. Draft 40,000 RUB to required payments, 23,000 RUB to everyday spending, 7,000 RUB to discretionary spending and 33,000 RUB to savings. Expect zero unallocated after confirmation. The whole-ruble daily preview stays at 2,333 RUB after required funding and falls to 1,233 RUB after savings.
- Repeat with a 30,000 RUB receipt and the mortgage due first. Fill 33,000 RUB toward the mortgage and show remaining gaps of 2,000 RUB for the mortgage, 4,000 RUB for utilities and 1,000 RUB for internet. No funds move before confirmation.
- From the full 103,000 RUB draft, increase the savings entry from 33,000 to 40,000 RUB. Verify a negative 7,000 RUB remainder, berry warning and disabled review. Reduce the entry to restore review. Actual balances, cash and monthly plan remain unchanged throughout the draft.
- Enter a manual amount and an explicit zero for required payments and autofill that group. Verify both kinds of manual entry survive. Explicit overwrite updates them. Clearing an entry makes it eligible for the next fill. Cancel a reset-all confirmation and verify entries survive.
- Leave an incomplete allocation and reopen it in the MVP. Verify empty inputs, intact unallocated funds and autofill only for required payments. Revalidate availability at confirmation. Verify a pinned summary matches the live totals when scrolling and the final review groups the amounts correctly.
- In version 1.0 change the prompt threshold, check receipts just below and at it, and autofill another group. Leave a draft, change available funds and return. Verify refreshed projections and the choice to resume or restart.

## Manual envelope reallocation

Run the focused checks against disposable PostgreSQL with `docker compose -p nvelope-checks -f compose.tests.yaml run --rm tests python -m pytest -q tests/test_reallocation.py tests/test_reallocation_integration.py tests/test_reallocation_history.py tests/test_reallocation_browser.py`. For optional browser captures set `REALLOCATION_SCREENSHOTS` to a writable test output directory. The captures use fictional balances.

Stage 6.5 acceptance exercises include a 2,500 RUB archive split into 1,500 and 1,000. Dropping the reviewed proposal must leave category links, money and revision untouched. Confirming a new proposal clears the link and archives the source. The abandoned token cannot subsequently post.

Use two independent database connections to submit the same confirmation concurrently. Expect two successes and one movement. Competing confirmations for different releases from the same revision must produce one success and one HTTP 409. Verify that distribution and reallocation share the period type, custom dates require fresh input, and restoring an archived envelope does not reclaim transferred balances or linked schedules.

For shared due dates, move a schedule to another envelope and verify that each projected amount is compared by occurrence ID. A pre-existing unfunded bill remains in the displayed total even when its shortfall is unchanged. Check that injecting a failure after the split and schedule changes rolls back both, including the submission record. Retry with the original confirmation.

D440. With 10,000 RUB cash, Vacation 5,000, Health 3,000 and Groceries −1,500, move 3,000 from Vacation to Groceries. Verify 1,500 covered, 1,500 remaining in Groceries, Vacation 2,000 and free funds rising from 2,000 to 3,500. Verify unchanged cash and spending. Repeat independently with 500 and 1,500 for partial and exact coverage.

D441. With 10,000 RUB cash and balances of 8,000 and 5,000, moving 2,000 between envelopes preserves the 3,000 gap and mascot warning. From the same starting state, independently release 2,000, 3,000 or 4,000. Verify projected and saved (gap, free) pairs of (1,000, 0), (0, 0) and (0, 1,000). Block new allocations while the gap persists.

D442. Archive an envelope with three active bills. Assign two to different eligible envelopes and leave one unlinked. Verify cancellation preserves all links and balances. Confirm once and verify schedules and past spending survive, including when a replacement receives no funds.

D450. Pay 2,000 RUB of a 7,000 RUB bill from Utilities and reassign the series to Home. Verify the original expense, unchanged occurrence identity, 5,000 outstanding under Home and current schedule link. Repeat via archive and verify rollback on a failed reassignment.

D449. Move 1,000 RUB from Groceries to Health to correct a split. Verify both events and comments remain visible, the original is unchanged, and insufficient current funds prevent the move. Retry the same submission and verify one posting. Reject a stale revision without losing draft input (D267).

D445. With 10,000 RUB and bills of 7,000, 800 and 1,200 due on successive dates within the review period, moving 1,000 requires no acknowledgement. Moving 4,000 instead requires confirmation of gaps of 1,000, 800 and 1,200. Returning 2,000 leaves only a 1,000 gap on the last bill and requires no acknowledgement.

D446. On January 28, 2027 the default period ends February 26 inclusive. Select next month end in distribution and verify reallocation includes February 28. Change the type in reallocation and reopen distribution. Verify shared type, fresh custom date entry and overdue bill inclusion.

- Start with 8,000 RUB in groceries, 1,000 RUB in health and 40,000 RUB in a savings goal. Move 3,000 RUB to health and 2,000 RUB to savings. Verify projected and confirmed balances of 3,000, 4,000 and 42,000 RUB respectively. With 10 days in the allowance horizon, moving 2,000 RUB outside the eligible pool reduces today's allowance by 200 RUB. Verify that actual spending and the approved plan are unchanged.
- Select several destinations and use the whole remaining amount for the final one. Attempt to exceed the source balance and verify berry validation and disabled confirmation. Cancel and verify no movements. Interrupt a combined confirmation and verify atomicity.
- Move 3,000 RUB from an envelope reserved for a fully funded 35,000 RUB mortgage payment due in five days. Verify the projected shortfall and due date before confirmation, and keep the shortfall warning until replenished. Verify reduced goal progress when withdrawing savings, and retain an optional comment with the grouped movement.
- Verify the shortfall acknowledgement starts unchecked and confirmation remains disabled until selected. Compare field order and placement in both themes and verify the total and buttons stay visible while scrolling many destination rows.

## Envelope deficit coverage

**Block 4 acceptance case (D418).** Start with 1,000 RUB in Groceries. Cover a 3,000 RUB purchase with 500 free, 1,000 from Entertainment and 500 from Clothing in that order. Reduce the purchase to 2,000. Expect 500 returned to Clothing and 500 to Entertainment by default. Change the split to 1,000 to Entertainment only. Reject an excessive contribution or an incorrect total. Verify one corrected debit and unchanged independent allocations.

**Stage 4.2 local verification.** Selected Linux suites passed (191 server tests and 104 browser tests). For focused checks run `pytest tests/test_multisource.py` and `pytest tests/test_multisource_browser.py -m browser`. For D419, cover 2,000 RUB with 500 free and equal-priority balances of 1,500 and 1,000. Expect suggestions of 900 and 600 respectively. Verify that editing the proposal preserves one cash debit.

**Deferred settlement (D101, D367, D407, D409).** Spend 1,500 RUB from an empty envelope. Open the warning, cover 1,000 and verify the remaining 500 in details. Finish there and check that the warning clears. Reduce the purchase to 1,000 and expect 500 in the same envelope. Confirm that settlement never debits the account and that correction preserves both independent contributions. Check stale submissions, another owner’s envelope and a repeated save.

Stage 4.3 local verification passed with 80 server tests and 73 Chromium tests across the selected suites. Focused runs use `pytest tests/test_settlement.py` and `pytest -m browser tests/test_settlement_browser.py`.

Stage 4.4 local verification passed with 146 server tests and 29 Chromium tests. Run `pytest -m "not browser" tests/test_transfer*.py tests/test_transaction_corrections.py tests/test_verify_envelope_balances.py` and `pytest -m browser tests/test_transfer_browser.py tests/test_correction_coverage_browser.py`.

**Stage 4.5.** The full Linux [checks](ENGINEERING.md#local-checks) passed on a fresh PostgreSQL database using Compose project `nvelope-stage45` (1,034 server and 280 Chromium tests). Review caught a second deduction in the free balance preview. Compare the projected free amount with the saved position for partial purchase funding, correction and subsequent settlement with free funds alone or combined with envelope contributions (D407). Checked compact transfer labels at 320 px in both themes. The owner approved the reviewed screens.

**PR #19 baseline (D393).** The verified flow requires full coverage for purchases funded through envelopes. The following [D407 checks](BUSINESS_LOGIC.md#purchases-during-a-shortfall) are planned for the extended flow.

- With 2,000 RUB free, create Groceries inline with a 1,500 purchase. Verify automatic funding, 500 free, zero in Groceries and one debit. Repeat with an existing empty envelope and explicitly confirm the top-up. Verify the same totals. Cancelling leaves the draft unposted.
- Record a 3,000 RUB expense from Entertainment with an opening envelope balance of 1,000 RUB and 6,000 RUB unallocated. Verify the prompt shows a 2,000 RUB deficit. Fill and edit the suggested amounts. Confirm 2,000 RUB from unallocated funds and verify Entertainment is zero and unallocated funds are 4,000 RUB. Expense and account debit are recorded once.
- Repeat on debit, cash, savings and other accounts with 3,000 RUB on the paying account, 1,000 in Entertainment, 2,000 in Vacation and nothing free. A 1,500 purchase from Entertainment should preview −500 there. Require explicit deferral before posting the deficit. Keep Vacation unchanged. Check cancellation, a missing choice on direct submission, a stale confirmation and a foreign envelope all leave the journals unchanged.
- Starting with that −500 balance and 1,500 RUB on the account, defer another 200 purchase from Entertainment. Show the previous deficit separately from the new 200 and the projected −700. Never require clearing the earlier 500 to record this purchase. Check two debits, 1,700 in spending, 1,300 cash, zero free and a 700 budget gap. Reject using the negative envelope as a funding source or allocating even 0.01 RUB from free funds.
- Verify that deferral cannot confirm an overdraft (D404). With 50 RUB on the card, 500 in cash, 550 assigned to Vacation and zero in Groceries, defer a 150 grocery purchase on the card. Require independent confirmation of the projected −100 card balance. Cancel and verify no posting. Confirm in a separate run. Expect −150 in Groceries and one 150 purchase. Keep the overdraft and budget gap distinct.
- Attempt to defer the uncovered part of a reconciliation decrease or a receipt deletion. Reject both. The purchase choice must never waive full coverage for those operations.
- Split one expense across two underfunded envelopes and verify separate blocks within a shared modal. If both blocks request funds from the same source, reject the total beyond its current balance. A failed save rolls back all linked movements and the expense.
- When additional sources are available, inspect savings, reserve and required envelopes with their applicable warnings. Close the modal during expense creation and verify the expense remains an editable draft with all entered values and no posted movements.

## Upcoming payment funding

- With a mortgage due in five days for 35,000 RUB and 32,000 RUB attributed from its linked envelope, show a 3,000 RUB gap. If that gap is already deducted from today's allowance, confirm a 3,000 RUB contribution from unallocated funds. Verify the gap is zero, the allowance is unchanged and the payment is still awaiting confirmation.
- Instead contribute 2,000 RUB and verify the remaining gap of 1,000 RUB and persistent warning. Add an expected income date and amount before the due date and verify these appear as context without increasing the amount available or reducing the current gap.
- Add several dated expected receipts before the payment date and verify their compact chronological list. Remove the estimates and verify the information area is omitted. Pass the due date by two days and verify the red overdue label with the elapsed day count.
- Link two unpaid occurrences for 10,000 and 15,000 RUB due on successive days to one envelope with 12,000 RUB. Verify that 10,000 RUB is attributed to the first and 2,000 RUB to the second, leaving a 13,000 RUB gap. A shared envelope balance is attributed only once. An unlinked payment offers an optional link and shows its amount to reserve.

## Daily allowance edge cases

- With 5,000 RUB available and 5,000 RUB of unfunded required payments in the horizon, expect zero available today. Raise payments to 5,800 RUB and expect zero plus an 800 RUB shortfall warning.
- With no envelopes, create one inline for a fully funded purchase and check the linked top-up and single debit. For a 3,000 RUB purchase with 2,000 in an existing envelope and 1,000 unallocated, require confirmation of the 1,000 top-up. After saving, expect one debit, zero in the envelope and zero unallocated. Repeat with 0.01 less free and verify that no automatic overdraft or deferral occurs.
- Archive the last zero-balance account. Check planning and history, then verify posting requires creating or restoring an account.

- Attempt a 3,000 RUB purchase with 1,000 RUB in savings. Reallocate the missing 2,000 from another allowance-excluded envelope before posting. Check that the covered purchase leaves today's allowance unchanged. Repeat with free funds and verify the top-up reduces the daily pool only once.
- With a 35,000 RUB required payment due and 32,000 already reserved, verify that the allowance protects the remaining 3,000. Fund the shortfall from unallocated money and confirm the payment. Neither step should deduct those funds a second time.
- With two completed recorded days, verify insufficient forecast data. Add a third completed day, including a zero-spending day, and verify the average uses all three. Later use a rolling seven-day window and omit an incomplete current day from the average, while today's actual spending updates the remaining balance.
- On the expected payout date, delay the receipt past midnight. Verify the calculation uses actual funds through that day, then advances the horizon to the next known eligible payout. In the absence of another eligible payout use month end.

## Accounts overview

- With 165,000 RUB on a card and 40,000 RUB in savings, remove savings from the headline total. Expect 165,000 displayed and 205,000 in the budget. Toggle visual concealment and verify that neither calculated total nor any assignment changes.
- Verify each active account appears on exactly one card in its type group and group counts and totals agree with the cards. Verify the default marker and the absence of “Вне бюджета”, favorite controls and card-number digits.
- Verify that changing the transaction period leaves the current overview balance unchanged (D279).
- In 1.0, switch between cards and table and revisit Accounts. Verify the selected mode persists and both views show identical groups, accounts, counts and totals.
- Open an account by mouse or keyboard. Verify saved values and the read-only balance. Change the type and check that headline inclusion stays unchanged. Replace the default and change headline inclusion together. Cancel the preview, verify the draft, then confirm. Check the headline amount, unchanged budget and movements, and sole default. For a zero balance the confirmation must describe the switch direction even when the totals match.
- Reject direct balance and opening changes, foreign or archived targets and replacements, mismatched edit tokens, altered confirmations and stale revisions. Reopen creation after discarding an edit and check that no edited values remain.
- In the creation dialog select an icon and color manually. Verify the preview reflects the confirmed icon, selected color, name, bank, type, formatted amount and badges. Cancel the draft and reopen it to check the reset. Verify that only the owner's active and archived bank names appear in suggestions and the bank field disappears for cash. Reject unknown or missing icon and color IDs.
- Open the creation dialog from both entry points. Check the first default is locked and the account type is initially empty (D261). Verify that “Использовать средства в бюджете” is absent from both creation and editing for all four account types. Cash hides the bank. Discard a cash draft and reopen. Check that the type selection is cleared and the bank field returns. Verify duplicate-name feedback is owner-scoped and repeated validation leaves balances, movements and the budget revision unchanged.
- Check three debit cards holding 100.10 RUB, −20.05 RUB and 10.50 RUB. Include only the first and third in the headline. Expect 110.60 in the headline and 90.55 in both budget and group totals. Verify that the overdraft blocks new allocations despite the positive aggregate. Supplying another owner's budget ID must leave all amounts unchanged.
- Navigate from Accounts to Home and back using both the desktop header and mobile bottom bar. Verify the active link, expanded cards, visible balances and disabled future actions without tooltips.
- Visit Accounts for the first time and verify cards are selected. Collapse a group, revisit and verify all populated groups are expanded. With only debit accounts check three equal columns at 1024 and 1625 px and only debit at 390 px in both themes. Run `python -m pytest -q tests/test_account_interactions.py --browser-channel msedge` with optional `ACCOUNT_SCREENSHOTS` for captures. Verify the archive link and count, including zero. Activate global concealment and verify headline, group and individual amounts are hidden without changing their calculated values.
- Hide one balance, then hide all amounts. Expand a collapsed group and switch themes. Verify that no amount appears. Restore global visibility and check that the individually hidden balance stays masked. Reload and verify that all balances are visible. Repeat the global toggle on the empty overview, including both zero totals.

## Monetary amounts (D258)

Accept `1 234,50`, `1234.5`, zero where allowed and `9999999999.99`. Reject `10000000000.00`, `1.230`, mixed separators, malformed groups, exponents, NaN and infinities. Verify a balance overflow by one kopeck leaves no partial writes. Keep intermediate precision until domain rounding applies.

## Style identifiers (D262)

Check catalogue uniqueness, stable keys across revisions and reordering, valid formats, length bounds, leading zeros, both themes and saved references. Test database format checks, server rejection of unknown keys and raw SVG, HTML or HEX, inherited colors, and fallback rendering without writes or financial data in diagnostics. Verify reference migration before retiring keys.

## Dates and times (D263 and D266)

Check the Europe/Moscow default on creation and upgrade, reject invalid IANA names and test Windows and Docker. Exercise local midnight across day, month and year boundaries, seasonal clock transitions and different budgets at the same UTC instant. Travel must leave the budget zone unchanged. Explicit zone changes must preserve saved financial dates.

Verify that a backdated opening remains on its financial date across time zones and month boundaries. Check immutable creation times, updates including bulk writes, NULL archive times for active rows, microsecond precision, stable ordering on ties and localized display.

## Fixed types (D261)

Check Russian labels and stored codes. Reject missing manual choices and unknown codes in forms and direct database writes. Test required root spending types, NULL child types and the opening-only movement constraint.

## Account creation retries (D268)

In Playwright, let the creation POST commit and drop the response. Move focus through unchanged fields and retry. Verify one card and one opening amount in both totals. For a second account, cancel default replacement, verify the draft remains intact, then confirm. The [HTTP tests](../tests/test_account_save.py) also cover forged tokens, cross-owner reuse, equivalent decimal formatting and rollback.

Race identical submissions on independent PostgreSQL connections. Expect one account, one opening and one revision increment. Simulate a lost response and retry with stale revision and equivalent amount formatting. Check conflicting payloads, fresh keys, scope across budgets, rollback and retry, pending button state, draft preservation and no financial payloads in logs.

## Financial write locks (D271)

Use independent PostgreSQL connections and explicit synchronization. Hold a budget lock and confirm a second writer in the same budget waits, even for a different object. Verify an ordinary read and a write in another budget can complete. After commit, check revision and retry handling against the new state. After a forced failure, verify lock release, unchanged balances and revision, and no partial writes. Exercise multiple accounts in opposite input orders with the same ascending lock order.

## Budget revision (D267)

Test two tabs and independent connections. Verify initial zero, one increment per linked change and none for previews, reads, theme changes, cancellation, rollback or committed retries. Test stale drafts, refresh warnings, tampered confirmations, financial reconfirmation and a changed budget day with an unchanged revision.

The [form recovery tests](../tests/test_account_form_recovery.py) exercise two browser tabs for creation, editing and correction. Drop validation and save responses before and after commit. Retry unchanged requests, cancel the refresh warning, then confirm it. Check the draft, current totals and revision. At 320, 390 and 768 px with a short viewport, exercise both themes, large money values, long names, the icon picker and nested confirmations with keyboard input. Verify the form body scrolls without overlapping the heading or footer.

## Missing values (D260)

Check omitted and cleared bank names and comments round-trip as empty strings. Reject NULL for ordinary text, balances and switches. Verify zero openings, absent archive metadata, root parent references and inherited child properties. Verify missing-value labels never become stored defaults. When planning ships, check that copying fills unset amounts and preserves explicit zeros.

## Block 4 text fields (D259)

Check the limit and one character beyond it for each 100, 150 and 1,000 character field in the browser, direct submissions and PostgreSQL. Verify trimmed names, preserved case, blank and multiline name rejection, omitted banks, multiline comments, inline errors with retained values, full-name access and escaping of HTML-like input.

## Account creation and editing

- For D255, see [service and diagnostic checks](#account-edits-and-reporting-44). Repeat creation and correction scenarios through the browser.

- Verify the four fixed account types. Create two accounts of type “Другой” and verify they appear in one group. Reject an unknown type on direct submission.
- Create accounts across two types with opening dates in reverse creation order. Verify newest-first creation order within each group, with the default pinned first in its own group. Switch the default across groups and verify the former default returns to its creation position. Rename an account and verify the order stays unchanged.
- For each account type, reject an opening balance of -0.01 RUB even on direct submission. Verify no account or movement is saved and the default stays unchanged. Accept zero and 0.01 RUB. Correct a 50,000 RUB opening to 55,000 RUB and change its date. Verify the same single movement, updated totals and zero income and spending. Check cancellation, negative amounts and future dates. Reject a stale confirmation if another movement was posted after preview, even if backdated.
- Exercise the [opening correction endpoint and dialog](../tests/test_account_opening_view.py). Review and cancel a preview, then confirm a changed date and amount. Verify the original movement ID and creation timestamp, one revision increment, accurate headline and budget amounts with either headline setting, and rejection of stale or tampered tokens and inaccessible accounts.
- Save `  Main  Card  ` as `Main Card`. Reject blank names and same-owner active duplicates such as `MAIN card` across types, including concurrent submissions. Allow case-only self-renames, different owners, archived name reuse and distinct Е and Ё spellings.
- Create an ordinary account with a 10,000 RUB opening balance dated before today, manual icon and color, and headline inclusion enabled. Verify the dated opening event increases budget funds by 10,000 RUB and does not increase income. Defer allocation and verify the opening event remains recorded.
- Create a savings account with an opening balance of 40,000 RUB and headline inclusion off. Verify budget funds increase by 40,000, the headline stays unchanged and no envelope is created or funded automatically.
- Reject a duplicate active account name, offer previous bank names in the optional bank field, and omit the bank field for cash accounts. Change the default account and verify the previous designation clears. Edit account details and confirm the current balance remains read-only in the preview with a separate reconciliation action.
- Tamper with a new account request by sending the old `include_in_budget` flag. Verify that no account can be excluded from the budget. Test a future opening date and missing required icon or color, and verify creation remains disabled. Verify the duplicate-name error appears below the field and the default account remains defined whenever active accounts exist.
- Create the first account and verify it becomes the default. Deselect or archive the default when another active account exists and verify a replacement is required. With no active accounts, verify the next created account becomes default.
- Transfer 10,000 RUB from a funded card to savings with only 6,000 RUB unallocated. Expect no shortfall warning, 6,000 still unallocated and unchanged envelope balances, income and spending (D399).
- In 1.0, link two existing savings envelopes with balances of 20,000 and 10,000 RUB to a savings account holding 30,000 RUB. Verify their sum matches the account. Change the observed account balance to 32,000 RUB in a separate reconciliation and verify a difference of 2,000 RUB, without any automatic adjustment of the linked envelope balances from the comparison itself.
- Start with 100,000 RUB on a debit card, 20,000 assigned to Vacation and 10,000 to Laptop. Transfer 30,000 to a savings account. Expect 70,000 on the card, 30,000 on deposit, 100,000 in the budget and 70,000 free. Return 10,000 to the card. Only the two account balances change. Verify unchanged envelope balances, monthly contributions and daily allowance throughout.
- Start with a savings account holding 100,000 RUB in opening funds. Explicitly assign 40,000 to Vacation and 30,000 to Laptop. Expect 100,000 total, 70,000 assigned and 30,000 free. Reject an additional assignment of 30,000.01.
- Treat the pre-existing assigned opening funds as starting goal balances and verify current-month contribution actuals remain unchanged. Record 2,000 RUB interest on the savings account. Expect income and free funds to rise by 2,000 each. Goal balances stay unchanged.
- Record a 20,000 RUB flight expense paid from the savings account using the funded Vacation envelope. Verify both balances decrease once, spending rises once and the allowance stays unchanged. Repeat with another paying account. Verify that the [coverage choices](#envelope-deficit-coverage) are independent of account type.
- Change the account type and headline setting. Check that budget funds, allocations and the allowance stay unchanged. Transfer money between two savings accounts without a fee. Verify no goal or contribution changes.

## Reconciliation, archive and account history

- Start April 9 with 42,000 RUB. Receive 8,000 RUB and transfer 3,000 RUB to another account. Verify a single +5,000 RUB net amount for this account, a 47,000 RUB closing balance and zero budget spending. On April 10 spend 500 and 1,500 RUB. Verify the day header shows −2,000 RUB and the account closes at 45,000 RUB. Check daily totals in both themes with the single-account filter.

- Select a non-default account card on April 3. Verify Transactions opens for April with only that account selected. Change the period and check that the filter remains active. Clear the filter to see all accounts. Verify a 3,000 RUB transfer appears in blue as −3,000 RUB for the sender and +3,000 RUB for the recipient.

- In the MVP check the initial “Баланс верный” action and absence of an inline transaction list. Enter 44,500 RUB against 45,000 RUB. In 0.2.0 verify a −500 RUB difference, optional comment and save action with no “После корректировки” section (D317). Open each option under “Добавить операцию” and verify the reconciled account is selected and the amount is blank (D318).
- Save a missing 300 RUB expense. Check that both positive and negative differences show the adjustment explanation and that a match hides it (D341). Verify the dialog returns to reconciliation with 44,500 RUB still entered and a −200 RUB difference. Save another 200 RUB expense. Verify the difference clears and “Баланс верный” confirms the match without an adjustment.
- Repeat from 45,000 RUB and cancel after saving only the 300 RUB expense. Verify the balance stays at 44,700 RUB, the expense remains recorded once, no −200 RUB adjustment exists and the last check date is unchanged. For a first review, verify “Ещё не сверялся” still appears. Repeat cancellation with saved income and a transfer, checking both transfer accounts (D319).
- From 0.3.0 repeat with 200 RUB unallocated. Choose adjustment instead of transaction entry. Verify the coverage picker requires 300 RUB from selected envelopes before confirmation.

- Check one account, switch to all and select a subset. Confirm a match without typing. Verify the last check date, no zero movement and untouched unselected accounts. Record a missing 500 RUB expense against a recorded 15,350 RUB and observed 14,850 RUB. Verify the observed input persists and the difference becomes zero.
- Review a 2,000 RUB increase and a separate decrease of 3,000 RUB with 1,000 RUB unallocated in independent checks. Verify the increase offers allocation and the decrease requires 2,000 RUB from selected envelopes. Verify comments, cancellation and atomic confirmation across accounts. Check income, spending and the approved plan stay unchanged.
- Reconcile the only account, a savings account, from 50,000 RUB to 40,000 with 45,000 assigned. Use 5,000 free and require the remaining 5,000 from selected envelopes. Repeat with 10,000 on a second card. The combined 15,000 free covers the adjustment without any assignment change.
- Test manual settlement, overdraft settlement and individual scheduled replacements. Test the embedded transfer and bulk replacement in version 1.0.
- Run the [account lifecycle tests](../tests/test_account_lifecycle.py). Reject confirmation reuse across actions, owners, replacement accounts, names and revisions. Race removal against income and verify exactly one succeeds. Simulate a failed revision update and verify that account, opening and default changes roll back together.
- Archive a non-default account at zero. Verify PostgreSQL rejects both +0.01 and −0.01 RUB on archive and on later updates to an archived account.
- In the deletion flow, test an opening of 5,000 RUB with no later activity. Confirm the warning includes the amount. Cancellation preserves both records and confirmation removes both. A confirmed match without adjustment blocks deletion (D324).
- Permanently delete a new zero-balance account with no transactions. On another account, record equal income and spending. Verify that deletion is blocked at zero and archiving preserves both entries (D323).
- Run the [archive view tests](../tests/test_account_lifecycle_views.py) and [browser checks](../tests/test_account_lifecycle_browser.py). Check that unsaved account edits survive an attempted removal. With only archived accounts, restore one from each transaction form and verify that the draft amount survives and the account becomes selectable. Cancel the draft and verify Home shows the restored account total without recording a transaction.
- Verify newest-first archive order, no balance column or archive search field in the MVP and the empty archive message. Open a row and inspect read-only Transactions filtered to that account. Test restoration confirmation and cancellation in the archive. Require a replacement name only on conflict. Restore with no other active account and check zero balance, settings and default status.
- In Analytics, check all five balance chart ranges. On April 3 the default range spans March 28 through April 3. Verify explicit balance lookup by date.
- Include 10,000 and −2,000 RUB in the headline total and expect 8,000 RUB. Reject a posting before opening and offer a warned date correction.

## Income entry

- Schedule two payouts for one source. Verify only the nearest open payout appears. Match date and amount, decline the preselection and verify the payout stays open. Link and unlink the saved receipt without changing cash. Move one overdue payout from Home and verify its original date and all subsequent dates are preserved. Check the date and time under “Доп. настройки” and the checkbox below the source tiles. Clear the source or choose one without open payouts and verify the whole link row disappears.
- Against 80,000 RUB expected, record 60,000 RUB. Verify the choice to schedule the remaining 20,000 RUB or close the occurrence. In the first case receive the remainder, then successfully delete that receipt. Expect 20,000 RUB outstanding and 60,000 RUB received. Verify a blocked deletion preserves the match. Edit a full receipt down to 60,000 RUB and repeat the partial-payment check.
- Start a new linked partial receipt. Verify neither choice is selected and no date appears. Require a choice, reveal the date only when waiting and check that switching to closure removes the date requirement. Uncheck the link and verify all discrepancy controls disappear. Save independently and check that the payout remains open and cash increases once.
- Receive 85,000 RUB early against 80,000 RUB. Check closure, a 5,000 RUB excess, the original plan and the updated payday horizon and allowance. Record an independent bonus and verify it increases actual income once in the existing comparison without a separate unplanned-income label. Verify the excess message needs no confirmation and disappears immediately if the link is cleared before saving.

- Open from Home and from an account. Check amount focus, account defaults, optional comment, editable time and a single save action. Check the newest three sources without history and frequency ranking over 90 days with recency as the tie-breaker. Create a source with a name, icon and color without scheduling a payout. Save another receipt without a source and verify “Без источника” in reports.
- Preview a 50,000 RUB receipt with 15,000 RUB on the account and 2,000 RUB unallocated. Expect 65,000 RUB and 52,000 RUB. Repeat on a savings account hidden from the headline and verify the same results, one income and the same allocation prompt.
- Choose a future date and create an expectation. Verify zero impact on cash. Open “Получено” from the plan and verify the source, expected amount and today's date. Change the actual amount and confirm once. Separately test declining a suggested match and verify the expectation stays open.

## Quick expense entry

- With no purchases, show the four newest user-created categories on desktop and up to five on phones. With two frequent categories, fill the remaining slots from recent active categories without duplicates. With sufficient purchase history, rank categories over 90 days and break a tie by latest use. Change category after manually selecting funding and verify the choice survives. Try a future date and verify scheduling is offered without a debit.
- Start a split without a total. Enter 2,000.25 RUB and 999.75 RUB for groceries from different envelopes and 500 RUB for household goods. Expect a live 3,500 RUB total, three linked rows and one debit. Filter by groceries and verify two rows totaling 3,000 RUB and a single grocery subtotal in analytics. Verify the form has no receipt input or remainder shortcut. Before posting, test canceling and confirming the return to simple entry and verify retained fields.
- Add enough lines to overflow the split form. Scroll to the last item and edit it. Verify only the items scroll, the total updates in place and the footer buttons remain visible.
- Fund two different categories from one envelope with 8,000 RUB. Enter 1,500 and 500 RUB. Verify two editable lines and a single envelope preview from 8,000 to 6,000 RUB.

- Open from Home and from a different account. Check initial focus, the correct account and balance, grouped digits and kopecks, and today’s date and current time. Expand “Доп. настройки” below the category shortcuts to enter a comment. Collapse the panel and verify all three values survive saving. Open “Все”, select a sixth category and verify it replaces only the last shortcut. Resize between 760 and 761 px and check that the selection stays visible.
- In both themes, check four labeled tiles and “Все” in one desktop row, a mint outline and tint on the selection and branching arrows for splitting. Compare “Сейчас” and “Будет” in “После покупки”. Check normal text for positive balances and red for a negative projected account balance.
- Save using a parent category alone. Check an envelope with one linked category and another with several. Verify selection and ordering, allow overrides and require a funding choice when neither a default nor an originating envelope applies.
- With 25,000 RUB in the account, 8,000 RUB in an eligible grocery envelope and 2,300 RUB available today, preview a 1,500 RUB purchase today. Expect 23,500 RUB, 6,500 RUB and 800 RUB. Change amount, account and envelope and verify projections refresh without posting. Cancel and check original balances.
- Expand a split and check the calculated total. Save and add another expense. Verify the account and date carry over and the purchase details clear. At 14:25, save a purchase dated today at 09:10 and check the next form shows 14:25. Repeat with yesterday at 09:10 and check the next form shows yesterday at 09:10. Verify the time is editable in both cases (D282). On a failed save preserve the input. On ordinary success verify one posting, refreshed totals, closed modal and “Расход добавлен”.

## Transactions list

- Verify both laptop banners from 1024 px in light and dark themes. Check centered labels and 40–42 px amounts with ordinary data, including an account total of 1,076,100 RUB. Confirm that long amounts fit and neither mascot covers the actions or figures.

- With income of 30,000 RUB and spending of 16,500 RUB, expect +13,500 RUB in the day header. Add a transfer without a fee and verify that the general net stays the same. Filter to the sender and recipient separately, check the signed movement on each side and verify neutral zero for an unchanged day.

- Compare the [revised layouts](UI_UX.md#history) in both themes. Check that the receipt mascot clears every figure and control. Verify negative daily net amounts align with expenses, positive amounts with income and zero between them. Check centered transfers and the fee underneath on laptops, signed debit and credit placement for one account and a single amount column on phones.

For 4.1.4 run `python -m pytest -q tests/test_history_page.py tests/test_account_lifecycle_browser.py tests/test_home.py --browser-channel msedge` with Edge installed. Verify Home preserves the year and month, archived accounts open at their last visible transaction (including incoming transfers) or archive month, and removing the account chip preserves dates, search and other filters.

Run `python -m pytest -q tests/test_history_page.py` with the configured Playwright browser. Set `HISTORY_SCREENSHOTS` to an optional output directory for desktop and phone captures of both themes with filters collapsed and expanded.

- Verify a read-only page request, authentication and CSRF on the separate filter endpoint. Confirm that invalid date or amount ranges show an error. Switch month, choose a single day and check its totals. Save a matching income while filtered and verify the list refreshes in place.

- In [history service tests](../tests/test_transaction_history.py), check exactly 50 matches, 51 across a day boundary and 52 with a continued day. Repeat a cursor with identical timestamps and check order, full totals and no duplicates. Reject a changed selection, a different budget, a modified cursor and a stale revision.
- Check both amount bounds at 3,000 RUB on a transfer of 3,000 RUB with a 50 RUB fee. Match the principal on either account and count the fee only on the paying side. Reject negative bounds and reversed ranges.

- Search for “тАкС” (D328). Include separate matches in a comment, a category (“Такси”), a subcategory (“Аэротакси”) and an income source (“Таксопарк”). Include name matches with blank comments. Exclude a transaction whose only match is its account name. Clear the query and verify the account filter can find that transaction.

- On one day, record 100 RUB directly under Transport, 500 RUB under Transport → Taxi, 200 RUB under Transport → Metro and 300 RUB under Groceries. For that day, verify Transport returns three rows and 800 RUB in both daily and period spending. Taxi alone returns one row and 500 RUB in both totals (D327).

- Give an expense category and an income source the same name. With all types selected, verify one selector offers two distinct groups and each choice matches only its own records. Check the expense-only and income-only lists. Switch to transfers and adjustments and verify the selector disappears, results update and no hidden filter is counted (D326).

- Record 8,000 RUB income, expenses of 1,500, 500 and 500 RUB and a 3,000 RUB transfer with a 50 RUB fee. Check spending of 2,550 RUB and a difference of +5,450 RUB. Filter to expenses and expect three rows, spending of 2,500 RUB and a difference of −2,500 RUB (D329).
- Open an account with 50,000 RUB and spend 500 RUB on the same day. In both general and single-account history, verify only the expense appears, income is zero and spending is 500 RUB. The account balance remains 49,500 RUB (D325).

- Select a prior month and two filters. Verify active borders, a count of two and immediate row, daily and period updates. Collapse the panel and check the count. Scroll, edit a comment and verify the filters and position survive both save and cancel. Visit Home and return through navigation to verify the current month with cleared filters. Follow a link from Analytics and verify its requested month and filter.

- Record a split purchase of 1,500 and 500 RUB, a separate 500 RUB fare, 8,000 RUB income and a 3,000 RUB transfer. Verify the bracket connects only the purchase lines. Check the unsigned blue transfer and account direction in general history and signed amounts when filtered to one account. Expect a 5,500 RUB difference. Expand filters below search, select expenses and the paying account, and verify three rows, 2,500 RUB spending, zero income and a −2,500 RUB difference. Reset the filters and verify the original totals.

- Change a 2,000 RUB line in a 3,500 RUB purchase to 1,800 RUB. Verify both before-and-after amounts, a projected total of 3,300 RUB and updated balances. Change accounts and check the warning, reversal of the full original debit and a single 3,300 RUB debit on the new account. Verify a changed timestamp and purchase comment appear on every linked row.
- From the revised line verify deletion choices of 1,800 and 3,300 RUB. Cancel each and verify no changes. In separate runs confirm each scope. Check the surviving total of 1,500 RUB or full reversal respectively. Reduce a split to one line and verify ordinary presentation with data preserved. Verify brief edit and deletion feedback without undo. Check that adding a missed line to a saved purchase is available in 1.0 only.

- Check the split editor link icon, line count and category dropdown. Change the paying account and then restore it. Verify the shared account warning appears and clears. Check one comparison table and omit the purchase total for ordinary expenses. Open deletion and verify both amounts, no default selection and confirmation in the same dialog.
- Edit a saved 1,500 RUB line to 1,200 RUB without saving. Open deletion and verify the saved amount and disabled action. Select each scope and check the red action and updated account, envelope and daily previews. Cancel and verify the editor still shows 1,200 RUB. For an ordinary expense verify direct confirmation with the saved amount and preview.
- Select the 999.75 RUB line from the split example. Verify only that line opens in the MVP. Preview removal and expect 2,500.25 RUB total. Cancel and check unchanged balances. Save the removal and verify the single debit and affected envelope update once. Decline whole-purchase deletion and check both remaining lines. In version 1.0 verify full editing highlights the selected line.
- Select a simple expense, an income entry and a transfer with a fee in turn. Verify each opens directly in its prefilled entry form. Cancel edits and decline deletion without changing balances. Save a correction and verify the row and totals refresh without a duplicate. Confirm an allowed deletion and verify the applicable reversal rules.

- Open the current month, navigate across a year boundary and choose custom dates. Check newest-first day groups, row fields, signs, colors and the three entry actions. Verify both accounts on transfers.
- Load 101 matching entries with one day spanning the first two batches. Expect 50, 100 and 101 visible rows, stable scroll position, one header per day and complete daily and period totals throughout.
- Combine type, account, category, envelope and amount filters with text search. Check matching split amounts. Find the purchase in Transactions and its funding movements in the envelope history.
- Record 10,000 RUB income, a 2,000 RUB expense, a 3,000 RUB transfer with a 50 RUB fee and a positive 100 RUB adjustment. Expect 10,000 RUB income, 2,050 RUB spending and a 7,950 RUB difference.

## Archived references and completed months

- Use an active account with an expense linked to an archived envelope and category. Change the comment and verify the envelope stays archived and the month stays confirmed. Retain the category and check that only active replacements are offered. Require envelope restoration for amount changes and deletion.
- Move a 1,000 RUB expense from January 31 to February 1 after confirming both months. Check both months appear in the warning. Cancel and verify no changes. Confirm and verify January spending falls by 1,000 RUB, February spending rises by 1,000 RUB and both reviews reopen. Check subsequent opening balances and today's allowance against the revised history. Preserve approved plans, correction deadlines and manual reallocations.
- Increase a past expense by 800 RUB with 500 RUB left in its envelope and no later movements. Save and defer the 300 RUB deficit. Verify the current month remains usable, partial coverage still blocks reconfirmation and full coverage allows review again.

## Transaction corrections in 0.2.0

Run `python -m pytest -q tests/test_transaction_corrections.py tests/test_history_page.py tests/test_home.py tests/test_reconciliation_migrations.py --browser-channel msedge`. Use a disposable PostgreSQL test database. Set `HISTORY_SCREENSHOTS` for optional captures of the account cards, editor, confirmation and history.

- Change an expense from 1,500 to 1,200 RUB and check that the paying balance increases by 300 RUB. Cancel deletion, then confirm and verify that the saved 1,200 RUB is returned. Check account filters, the second loaded page and scroll position. Force a failed refresh, hide stale results and retry.
- Move a transfer to new accounts, add or remove a fee and confirm both sides. Spend part of an incoming transfer and require explicit consent for a reversal that makes the receiving balance negative.
- Reduce or move a partially spent receipt. Confirm the projected overdraft explicitly. Verify that an uncovered receipt cannot be deleted even with consent. Replaying a creation request after deletion must not recreate it.
- Edit an adjustment from −100 to +50 RUB on a recorded 1,000 RUB balance. Expect 1,050 RUB, the original 1,000 and 900 RUB check values, a void timestamp and unchanged income and spending. Delete it and verify 1,000 RUB and a detached snapshot. Run `python manage.py verify_balances` after both steps. Verify migration reversal rejects voided checks.
- Check expired previews, changed values, archived accounts, foreign references and direct requests for a fee or incoming transfer leg. Verify a late clock time posted before a reconciliation still triggers the warning. Check past-month edits, cross-month moves and comment-only changes.

## Income and transfer corrections

- With 6,000 RUB in one savings account and 5,000 assigned, delete a 1,000 interest receipt. Expect 5,000 still assigned and actual income down 1,000. Repeat with 5,600 assigned. Block deletion. Reduce the receipt by 700 using 400 free and 300 from selected savings. Verify 5,300 remains in the account and assigned.
- Correct a 2,000 RUB receipt from a debit card to a savings account and back. Check the original credit reverses, the corrected account receives it once, total cash and free funds stay unchanged and income stays at 2,000 RUB. Cancel a change and check all balances.
- Change both transfer endpoints, amount, fee, date, time and comment. Verify previews and postings for old and new accounts. Delete a 2,000 RUB transfer with a 50 RUB envelope-funded fee. Expect the sender to gain 2,050 RUB, the recipient to lose 2,000 RUB, the envelope to regain 50 RUB and spending to fall by 50 RUB.
- Archive a zero-balance account involved in a transfer. Verify history stays readable and editing and deletion are blocked from either side until restoration.

## Transfer entry

- Open the shared dialog from Home, Accounts and Transactions. Disable the action below two active accounts. With two, preselect both. With more, select the default sender and leave the recipient blank. Reject identical accounts. Swap accounts and check both projections.
- Start at the current budget date and time. Preserve time on a date change. Reject future dates. A later time today takes effect immediately on save (D314). Require confirmation before an overdraft. Cancel without changing balances.
- Use the [posting example](#transfer-posting-31) with and without a fee. Check that the fee is visible and disabled at zero. Enable it, enter a fee and switch it off again. Verify the total and saved debit exclude the disabled fee. An empty expense catalogue stays empty. Verify the preview and saved balances agree.
- On Home, show one recent transfer with the sender and recipient in order, the unsigned 10,000 RUB amount in blue and any fee below it (D313). Add five newer transactions in the month. The transfer leaves the list while the fee still counts in spending.
- In the fee example, include only the sender in the headline. Verify 34,900 RUB in the headline, 52,900 RUB across all accounts and 100 RUB in spending.

### When filtered history ships

History must show a single transfer with any fee directly below the principal (D312).

### Future savings and envelope scenarios

- Transfer 10,000 RUB from a card to savings. Require no choice of purpose. Verify a single transfer event, unchanged assignments and no new contribution.
- Repeat with an explicit instruction to move 6,000 RUB from a funded required envelope to Vacation (D385). Verify the principal moves once between accounts, each envelope changes by exactly 6,000 and free funds stay unchanged. Reject a source amount greater than its available balance.
- Attempt a new purchase on a savings account without an envelope. Verify validation blocks the save. Confirm a fully covered purchase with an envelope alone, then one with an optional category. Repeat with an empty envelope and explicit deferral.

## Envelope creation and editing

**Stage 1.3 storage (D370).** Run `python -m pytest -q tests/test_envelope_models.py tests/test_envelope_migrations.py tests/test_envelope_services.py` against PostgreSQL. The [storage checks](ENVELOPE_DESIGN.md#verification-plan) cover migration and rollback, ownership, concurrent edits and historical versions. The upgrade fixture preserves the opening 800 RUB, receipt of 250.01 RUB, purchase of 125.02 RUB, closing balance of 924.99 RUB and revision 3. Check the funded examples after the allocation ledger ships and daily allowance changes from 0.6.0.

All 64 storage checks passed locally. The [service tests](../tests/test_envelope_services.py) also open an account between preview and confirmation. A stale change fails even if the caller supplies the latest revision with the old signature. A fresh preview allows the change while preserving the original 4,000.01 RUB opening movement and account balance.

### Envelope overview (stage 1.4)

Use the [local PostgreSQL setup](ENGINEERING.md#local-checks) and Chrome. To save the [eight comparison views](UI_UX.md#envelope-overview-review-030-stage-11) from the live test server, set `ENVELOPE_SCREENSHOTS` to `docs/_build/envelopes-030/live` for the browser run.

```sh
python -m pytest -q -m "not browser"
python -m pytest -q --browser-channel chrome tests/test_envelope_overview_browser.py
python -m pytest -q -m browser --browser-channel chrome tests/test_home.py tests/test_shell.py tests/test_account_page.py tests/test_account_interactions.py tests/test_history_page.py tests/test_transaction_history.py
```

All 787 non-browser tests and 61 selected browser cases passed locally. The [12 overview server checks](../tests/test_envelope_overview.py) cover access, budget isolation, escaping, queries, totals and month selection. The [eight overview browser cases](../tests/test_envelope_overview_browser.py) cover empty and populated budgets, combined filters, reset, sorting, keyboard focus, folding and long names. Signed kopeck examples exist only in the sorting test.

Compare both themes with Home at 320, 390, 667, 760, 761, 860, 861, 1139, 1140, 1366 and 1440 CSS pixels. Check that the first card clears the bottom bar at 390 × 844, the selected group stays accessible at 667 × 320 and no viewport scrolls horizontally. Use the 13 fictional envelopes from the test fixture for visual review. Leave personal budgets untouched.

### Envelope editor and favorites (stage 1.5)

Run with the same PostgreSQL and Chrome setup. Set `ENVELOPE_SCREENSHOTS` to `docs/_build/envelopes-030/stage15` for the browser command to capture both themes at 1440 × 960 and 390 × 844.

```sh
python -m pytest -q -m "not browser"
python -m pytest -q --browser-channel chrome -m browser tests/test_envelope_editor_browser.py tests/test_envelope_overview_browser.py tests/test_shell.py
```

All 808 non-browser tests and 47 selected Chrome cases passed locally. The [21 new HTTP cases](../tests/test_envelope_editor.py) check owner isolation, CSRF, unknown fields, signed type changes, retries, version history and the six-star limit. An account with 90,210.99 RUB and its movements remain unchanged after creation, starring and editing.

The [22 new browser cases](../tests/test_envelope_editor_browser.py) compare the editor with Accounts, check both orders of icon and color selection against the saved card and verify the phone preview. They cover a rejected request, duplicate names, discard, a canceled and confirmed type change, two tabs competing for the last favorite slot and long names and amounts. Check both themes across the 620, 760, 860 and 1140 px boundaries and in a 667 × 320 window.

- Compare the Home tile, picker and Envelopes card across the palette in both themes (D456). Check flap, front and shadow, both pictogram strokes, and star outline and fill after selection and reload. Test a slow details request, a new subcategory before first account creation and a new source followed by income cancellation.
- From Home with slots two, four and six empty, choose four and search for an active envelope. Check that two and six remain empty. Repeat with creation, cancellation and an unchecked star. Verify that changing the month leaves balances unchanged and that a stale request cannot replace a favorite (D454–D455).
- With six favorites, try to add a seventh from the overview, details and editor. Verify that no replacement dialog opens, the six saved favorites stay unchanged and the attempted selection stays off. Check the corner notification in both themes, keyboard focus, draft preservation and clearance above phone navigation. Remove one star and retry successfully. Repeat with two tabs competing for the last slot (D368).

### Envelope block acceptance (stage 1.6)

Run `python -m pytest -q --browser-channel chrome tests/test_envelope_editor_browser.py -k grocery` against the disposable PostgreSQL test database. All four combinations of 1440 × 960 and 390 × 844 with light and dark themes passed locally.

The [browser scenario](../tests/test_envelope_editor_browser.py) creates “Продукты” from the empty everyday group, compares its appearance with the preview, changes the color and description, stars the card and finds it with favorites and a partial name. Details show the saved description and zero balance. The [HTTP tests](../tests/test_envelope_editor.py) independently verify unchanged account rows and cash movements.

### Upcoming funding and archive checks

- Compare the type-change preview with today's available amount after confirmation. Canceling must leave the amount unchanged.
- Archive a 2,500 RUB envelope by assigning 1,500 RUB to groceries and 1,000 RUB to savings. Reject an incomplete split. Check cancellation preserves links and balances. After confirmation verify zero source balance, both destinations credited exactly once and unchanged cash, income and expenses.
- Check the empty envelope archive entry, search and filtered history. Verify the MVP transaction action and the separate details dialog in version 1.0. Restore a free name without a rename prompt. Cancel deletion of an unused envelope and verify it remains active.

- Rename an envelope and check that old transactions display its current name while their original amounts and classifications remain unchanged.
- Convert an everyday envelope holding 15,000 RUB to savings with a 100,000 RUB target. Verify 15% in text and bar length, unchanged cash and no new movement. Check the revised allowance. Reverse the type and verify goal history survives.
- Block conversion with a deficit. Test reassignment, unlinking and cancellation for incompatible scheduled payments. Preserve the schedules in every case.
- Verify archive clears category and favorite links. Restore with a name conflict and check that the new unique name, zero balance, retained tags and prior history coexist without restoring old links. Hide deletion for envelopes with movements or approved plan references.

- Select a whole parent, add a child and verify inheritance. Exclude one child and verify that it stays excluded after saving. Decline a conflicting reassignment and verify the original default.
- Select monthly payments of 1,800, 700 and 2,500 RUB plus a one-time payment. Expect a monthly total of 5,000 RUB and a separate one-time entry. Confirm that a split at posting does not create multiple defaults.
- Create a payment from an envelope draft. Verify retained inputs and preselection. Cancel the envelope and test both keeping the new payment unlinked and discarding it. Existing payments must remain intact.

- Check that all 80 approved colors remain available with their approved theme variants. Verify there is no custom color entry or automatic selection. Verify disabled actions explain missing fields. Save two distinct names with the same icon and color. Compare preview and overview icon dimensions, gradient and pictogram in each theme. Compare the available colors in all four pickers and verify consistent icon strokes and outlines on light and dark shades. Verify ten columns and eight rows on desktop with no permanent swatch labels. Check names on hover and focus and confirm the preview matches the selected color.
- Check that the MVP icon picker has 15 labeled groups, all reachable by scrolling with no search field. Compare all four entry points for the same set. Check the theme foreground in the picker and the white stroke with dark outline on colored envelopes. Check that each icon control has an accessible name without a visible caption or number.
- Verify 482 icons in eight desktop columns. Check fixed title, navigation and actions, group jumps and continuous scrolling. Verify one entry control without recent shortcuts. Check the mint highlight, outline and checkmark, then confirm or cancel and reopen to verify the confirmed icon is visible and selected.
- Cancel initial funding. Verify the envelope still exists at zero. Link multiple existing and new scheduled payments to each eligible type. Check that no allocation or expense is posted.

- Start from a group. Verify only the type is preselected. Require both visual choices and preview changes in both themes. Reject duplicate active names within the budget.
- Create with funding and stop before confirming allocation. Verify zero balance and unchanged cash, available funds and monthly plan.
- Decline a category reassignment and verify the previous default remains. Confirm a reassignment and override the suggestion on a single expense line.
- Change an envelope type after recording spending. Verify earlier reports and movements remain unchanged and later activity follows the new rules.

## Modal dismissal

Test the close button, backdrop click and Escape separately. Each closes an unchanged dialog immediately. With pending edits, canceling the confirmation keeps the values intact. Confirming discard closes the dialog without saving.

## Financial regression scenarios

Check these examples against the [business rules](BUSINESS_LOGIC.md).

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
| Defer a 2,000 RUB purchase with an empty envelope, 5,000 RUB cash and 5,000 RUB assigned elsewhere | Expect 3,000 cash, −2,000 in the selected envelope, zero free and a 2,000 budget gap (D407). Cancellation before confirmation preserves the original balances. |
| Use 2,000 RUB reserved for a bill after confirmation | Warn until replenished. Suggest restoring the missing 2,000 RUB on the next sufficient receipt. |
| Spend 3,000 RUB with 1,000 RUB in entertainment and 5,000 RUB unallocated | Immediately offer to cover 2,000 RUB. After confirmation from unallocated money, entertainment holds zero, unallocated funds hold 3,000 RUB and spending totals 3,000 RUB. |
| Defer April review with a May plan already prepared | May transactions are available and the existing plan is preserved. |
| Copy a plan with a scheduled monthly bill | Include the occurrence once and exclude actuals and unchecked one-time expenses. |
| Pay an April 30 bill on May 2 | Keep its funds reserved until payment. Mark April's occurrence paid late, count one May expense and keep the May occurrence separate. |
| Confirm a backdated purchase after review | Recalculate affected historical balances and retain manual reallocations. |
| Pay for groceries from two accounts | Both purchases reduce the shared grocery envelope once each. |
| Open a savings account with 85,000 RUB | 85,000 RUB becomes allocatable. Period income stays unchanged. |
| Spend 1,000 RUB from an ordinary account holding 500 RUB | Require confirmation before recording the negative balance. |
| Enter a 1,000 RUB expense against 800 RUB (D277) | Show −200 RUB. Confirm directly to post once at −200 RUB. In a separate run, add 300 RUB income to the same account. Return to the intact expense draft with 1,100 RUB current and 100 RUB projected. Save once and verify 100 RUB. Repeat with 100 RUB income and require explicit confirmation of −100 RUB. |
| Cancel the 1,000 RUB expense after adding 300 RUB income to an account holding 800 RUB (D278) | Reload the account. Verify a balance of 1,100 RUB, one receipt of 300 RUB and no purchase or debit. |
| Enter a 1,000 RUB purchase dated yesterday with 800 RUB yesterday and 5,000 RUB received today (D279) | Preview 5,800 RUB now and 4,800 RUB after saving. Save without an overdraft prompt. Show 4,800 RUB on the account even when filtering history to yesterday. Verify −200 RUB only in analytics or when explicitly requesting yesterday’s balance. |
| Start a purchase yesterday at 18:00 on a non-default account and select “Добавить доход” (D280) | Verify the same account and yesterday’s date. Require a time before saving. Enter 15:30 and verify the receipt is recorded at 15:30 and the expense draft still shows 18:00. |
| Open standalone income and expense forms at 14:25 (D281) | Verify today at 14:25 in each form. Change the date to yesterday and verify 14:25. Enter 09:10 manually and change the date back to today. Verify 09:10. |
| At 14:00, enter income and an expense dated today at 18:00 (D283) | Accept both entries without a future-date warning. Verify both retain 18:00 after saving. Repeat with tomorrow’s date and verify neither posts as an actual movement. |
| At 14:00, save a 500 RUB expense dated today at 18:00 against 2,000 RUB (D284) | Verify 1,500 RUB immediately and after reload. At 18:00 and 18:01 verify 1,500 RUB and one expense at 18:00. Repeat independently with 500 RUB income and expect 2,500 RUB throughout. |
| Submit two independently entered 500 RUB purchases with all fields identical (D285) | Save both without a duplicate warning. Verify two expenses and a 1,000 RUB debit in total. Retry the second submission after a lost response and verify the same two expenses and total. Repeat for income and verify a 1,000 RUB credit in total. |
| Start an expense with an empty category list (D286) | Enter an amount, a non-default account, a past date, a manually edited time and a comment. Select “Создать категорию” and save a category. Verify automatic selection, all other draft fields intact and no debit until the expense is saved. Repeat with existing categories and a manual funding choice when available. |
| Create an income source from an income draft (D287) | Enter an amount, a non-default account, a past date, a manual time and a comment. Save a source with a name, icon and color. Verify the new source is selected and all other fields are intact. Save the receipt and verify one credit linked to that source. |
| Save income without a source (D287) | Repeat with an empty and a populated source list. Verify one credit per save, no source link, no new catalogue entry and one contribution per receipt to “Без источника”. |
| Save a new category from an expense draft, then cancel the expense. Repeat with a new source from an income draft (D288) | Reload Settings and verify each saved entry appears once. Select each in a fresh form. Verify no transaction was posted and the account balance stayed the same. |
| With an active “Продукты” category, enter “  продукты  ” while creating a category from an expense (D289) | Offer “Выбрать «Продукты»”. Select it and verify the original entry is selected, other draft fields survive and no duplicate is created. Repeat for an active subcategory. Exclude archived entries and entries from other budgets from suggestions. |
| Search for “Ветеринар” in expenses and “Подработка” in income with no matches (D290) | Choose creation in each form. Verify the name matches the search text and styling starts unselected. Edit each name, complete the required fields and save. Verify the edited name is selected in the original draft with other inputs preserved. |
| Create a category from an expense and switch to “Подкатегория” (D291) | Verify the same switch as in Settings. Try a typed name, a name copied from search and a name edited after search. Verify the current value survives the switch and parent selection. Save under an active parent and verify the subcategory is selected in the intact expense draft. |
| Start an expense without an account (D292) | Enter 350 RUB, a category, date, manual time and comment. Create the first account with an opening balance of 1,000 RUB on the same date. Verify the selected account and intact draft, with 1,000 RUB current and 650 RUB projected. Save the expense and verify one debit and a 650 RUB balance. |
| Create the first account from an income or expense draft dated May 10 when today is May 12 (D293) | Test both forms independently. Verify the opening date defaults to May 10. Accept May 10 or May 1 and keep the draft dated May 10. Reject May 11 even though it is in the past. |
| Open first-account creation from income and expense dated May 10 (D294) | On May 10 verify the hint asks for the balance before the transaction. Switch the opening date to May 1 and verify the hint asks for the balance on the opening date. Switch back to May 10 and verify the original hint returns. |
| Reconcile 15,350 RUB against 14,850 RUB | Record a separate −500 RUB adjustment if confirmed. |
| Transfer 10,000 RUB between two included accounts | Income, expenses, envelope balances and total funds stay unchanged. |
| Add a 100 RUB fee to that transfer | Source falls by 10,100 RUB, destination rises by 10,000 RUB. Expense and envelope debit are each 100 RUB. |
| Change only the 100 RUB fee source (stage 4.4) | Restore 100 to the original envelope and debit the new one once. Both accounts and spending stay unchanged. Switch to free funds and check that both envelopes are restored. Confirm a required withdrawal explicitly. Reject a foreign envelope or an insufficient balance. |
| Delete the transfer with its fee | Restore both account balances and the fee envelope. Remove the fee from expenses. |
| Link goals worth 200,000 RUB to a savings account holding 180,000 RUB | Show a 20,000 RUB gap. Count the account once in the total if included. |
| Record a mortgage commitment | The outstanding mortgage principal leaves the displayed account total unchanged. |
| Allocate 5,000 RUB from unallocated money to everyday spending | Total cash and the eligible daily pool stay unchanged. |
| Spend 2,000 RUB from an envelope holding 500 RUB and explicitly defer coverage | Balance becomes −1,500 RUB. Offer to cover the deficit. |
| Receive 143,000 RUB with 85,000 RUB planned expenses | Receipt-based savings capacity is 58,000 RUB before contributions and overruns. |
| Spend 2,000 RUB against a daily allowance of 1,500 RUB | Show −500 RUB today. Recalculate tomorrow from remaining funds and days. |
| Spend above the daily allowance on three days in seven | Show a trend warning under default settings. |
| Cover an upcoming bill from savings | Exclude locked savings. Move money only after confirmation. |
| Fund a goal and then purchase from it | Only the purchase contributes to spending. |
| Split 5,000 RUB into 3,000 for groceries, 1,200 for home and 800 from unallocated funds for pets | Three linked rows and one 5,000 RUB debit. Category totals sum to 5,000 RUB. Each funding source falls by its share. |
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
| Confirm combined savings and reserves above the reconciled total across all accounts | Show the difference and require correction before applying any reset. |
| Reconcile one account during active use | Use the standard balance adjustment label without resetting other allocations. |
| Skip missed occurrences and keep one unpaid bill | Preserve the unpaid bill and future schedule. Skipping adds no cash movements. |
| Resume mid-month after missing two months | Mark the gap as missing, exclude it from averages and label the partial month incomplete. |
| Delete a 5,000 RUB receipt with exactly 5,000 RUB unallocated and 5,000 RUB in its account | Both balances reach zero. Actual income falls by 5,000 RUB. |
| Attempt the same deletion with either balance alone below 5,000 RUB | Block deletion in both cases. Preserve all balances and allow amount correction. |

## Shared dialogs and feedback

- Check centering, content width, pinned header and footer in long forms, cancel on the left, primary action on the right and a red delete confirmation.
- Submit invalid data. Check red borders and messages below the affected fields. Delay a valid save and try submitting twice. Expect a loading indicator and one request. Simulate failure and verify the form retains entries for retry.
- Save successfully while a payment shortfall remains. Verify the green bottom-right message disappears after three seconds and the amber warning stays until the shortfall is covered. Check the [dark Home warning](design/home-dark-amber.png).

## April budget walkthrough

Q1021–Q1035 confirmed these expected results for a fictional calendar-mode budget. See [funding rules](BUSINESS_LOGIC.md#plans-funding-and-spending) and [daily allowance](BUSINESS_LOGIC.md#daily-allowance).

1. On April 1, create one account with zero opening balance. Approve a plan for 100,000 RUB salary, 40,000 rent due in April, 20,000 groceries, 10,000 transport, 10,000 entertainment and 20,000 savings. Expect zero planned remainder and no funds to allocate.
2. Confirm the salary and defer the offered distribution. Expect 100,000 RUB in the account, 100,000 unallocated and 2,000 available today. Protect the outstanding rent. The savings plan alone does not reserve funds.
3. Allocate the full receipt according to plan. Expect 100,000 RUB in the account, zero unallocated, 40,000 reserved for rent, 20,000 saved, 40,000 eligible for spending and 1,333 shown on Home.
4. Pay rent from the funded envelope on April 1. Expect 60,000 RUB in the account, zero in the rent envelope and 1,333 still shown on Home. Verify the rent counts once as actual spending.
5. Spend 1,000 RUB on groceries on April 1. Expect 19,000 in the envelope and 333 available today. With no further activity, expect 1,344 on April 2. See [daily allowance](BUSINESS_LOGIC.md#daily-allowance).
6. Reallocate 1,000 RUB from entertainment to groceries before the last grocery purchase (D389, D393). Bring April spending to 21,000 RUB on groceries (including the first purchase), 8,000 on transport and 6,000 on entertainment. Expect zero in groceries, 2,000 in transport and 3,000 in entertainment. The approved grocery plan stays at 20,000 and the variance stays at −1,000.
7. Verify April income of 100,000 RUB, spending of 75,000 including rent, a difference of 25,000 and a closing account balance of 25,000. Savings growth is 20,000 (20% of income). The remaining 5,000 stays in spending envelopes.
8. Start May without reviewing April. Expect the same balances in transport, entertainment and savings. Verify no new transaction appears. With no May plan, offer a blank plan or a copy. Copy April and verify the original planned amounts, including 20,000 for groceries and 10,000 for entertainment. See [month transition](BUSINESS_LOGIC.md#month-transition).

## Server calculations

Use PostgreSQL to verify exact monetary results, including 0.10 RUB plus 0.20 RUB equaling 0.30 RUB. Preview an expense, spend from the same envelope in another session, then submit the first form. Verify that the server uses the current balance and offers coverage for any new shortfall.

## Pre-launch load testing

Schedule this separate stage before the version 2.0 public launch, outside the personal MVP (D236). Use synthetic users in an isolated environment representative of the planned deployment. Record the server configuration and agree on target workloads and acceptance criteria before running tests.

Increase load gradually. Measure response time percentiles, throughput, error rates, CPU, memory and PostgreSQL connection usage. After each run verify user isolation, record counts and financial balances. Document bottlenecks and repeat the same workload after changes.

**Proposal for review:** use Locust to simulate 10, 50, 100, 500 and 1,000 concurrent users. Include a burst where 100 distinct users each create one envelope with the same name. Verify each successful request creates exactly one envelope for its owner. These levels are exploratory, not capacity commitments.

## R.4–R.6 rehearsal

Use an isolated PostgreSQL copy. Run `python manage.py migrate` there and inventory each budget with `python manage.py map_expense_categories --budget ID`. Review the report before passing `--apply REVIEWED_DIGEST` on the copy. Compare full account, movement and expense line rows before and after. Repeat the inventory and run `python manage.py verify_balances`. Never apply the rehearsal to the working database.

Exercise a 1,500 purchase with 500 assigned, then add 200 independently. Correct to 1,200 and delete. The envelope should finish at 700. Check both themes on desktop and phone.

### R.7 regression checks

Run `python -m pytest tests/test_transaction_corrections.py tests/test_envelope_subcategories.py` against disposable PostgreSQL. Verify that an excluded purchase blocks reversal before its eligibility snapshot is removed. Reapply the latest graph and verify balances. After mapping, verify the original submission key still returns the same movement, new legacy-only submissions fail, and both original and renamed labels find the purchase. Reject cross-budget mappings even on repeated runs.
