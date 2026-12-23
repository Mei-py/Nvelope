# Architecture

## Implemented architecture

[Local Compose](../compose.yaml) runs Django and PostgreSQL 17. See the [Python dependencies](../requirements.txt) for pinned versions. The application provides database readiness checks, authentication, protected navigation and per-user themes. Financial sections still use placeholders.

## API scope

The MVP uses Django views that return pages and HTML fragments for the web client. Defer a separate REST API until a mobile client or external integration needs it (Q1041).

The password dialog submits the same CSRF-protected form to `/password/change/` as the standalone page. With `X-Requested-With: XMLHttpRequest`, the view returns JSON with a success message (200) or Django field errors (422). This header selects the response format only. Both flows require an authenticated user and the current password. Ordinary form submissions still render HTML or redirect.

Before publishing a future API contract, decide how clients authenticate, how ownership is enforced, how money and dates are serialized, and how repeated submissions are handled.

The first contract review should trace [US-03](USER_STORIES.md#us-03--record-a-purchase) from purchase submission through the updated account, envelope and spending report. Record validation errors and retry behavior alongside the successful response.

## Planned architecture (Q1036-Q1043)

Run scheduled work through Django management commands invoked by a scheduler. The [private deployment plan](DEPLOYMENT.md) uses Docker Compose, Gunicorn and Caddy on a Linux VPS.

Keep Django's built-in `User` model for the MVP (D228).

Build one Python and Django application with modules for accounts, transactions, envelopes, planning, savings and reporting.

Render pages and HTML fragments with Django templates. Use HTMX and JavaScript for interactions and shared components styled with custom CSS based on the approved mockups.

Calculate all financial results on the server using exact decimal arithmetic. Store monetary amounts to the kopeck without floating-point values. Follow the [financial rules](BUSINESS_LOGIC.md) for calculation and display precision. For live previews, request a recalculation from Django and update the affected fragment. Recheck the underlying data when saving.

## Personal budget ownership

**D256, planned for block 4.** Each MVP user owns exactly one personal budget. Create an empty budget via synchronous Django post_save inside the user creation transaction (D265). Backfill existing users with a data migration. Provision no accounts, categories, sources, envelopes or movements. Protect the budget from cascading user deletion. Shared budgets, memberships, roles and budget selection remain outside the MVP.

Keep interface preferences in UserPreferences. Financial settings belong to Budget as their features ship. Resolve the budget on the server from the authenticated user. Scope every financial query and write to that budget, directly or through its related records. Enforce financial name uniqueness within each budget and each respective catalogue. See [access checks](SECURITY.md) and [relationships](DATABASE.md).

For every MVP financial write, use a short transaction.atomic() block and select_for_update() on the authenticated budget first (D271). Then lock affected rows as needed in ascending ID order within each table, accounts before movements. Roll back all linked writes on failure. Keep reads, previews and user input outside the write lock. Independent budgets can progress concurrently. Revisit the strategy for shared budgets.

## Responsibilities to preserve

These responsibilities span releases. Follow the [MVP scope](PRD.md#approved-personal-mvp) when choosing what to build.

All linked financial changes must commit in a single database transaction. Recheck current balances on the server as part of the write. When concurrent activity creates a shortfall, return the updated balance and offer coverage before proceeding. Identify each submission independently of its values. A retry must recover the previous result or execute once if the original failed. Two intentional submissions with identical values remain distinct.

**MVP account balances (D255, planned).** Read current balances from Account.current_balance. Reconstruct historical balances from the authoritative movement journal. Route all movement changes through one Django service. Lock affected accounts in a consistent order, recheck balances and commit movements and balance updates in one transaction. Use no balance maintenance triggers in the MVP. The planned `verify_balances` command compares both representations using a consistent database snapshot and reports mismatches without exposing personal financial details or repairing data.

- Planning stores expectations and supports future periods, templates and annual comparisons.
- Accounts track real balances and movements. Envelopes assign money across accounts.
- Reporting derives actuals from transactions and compares them with plans.
- Savings tracks goals and contributions. Forecasts use eligible funds and spending history.
- Notifications use commitment schedules and spending thresholds for in-app warnings. Telegram alerts follow in version 1.0.

These responsibilities describe behavior. See the [block 4 plan](DEVELOPMENT_PLAN.md#block-4-stages) for module boundaries. Follow the [approved stage 4.1 design](BLOCK_4_DESIGN.md). A purchase affects several views, so the implementation must keep them consistent if a write fails or is retried.

See the [data model](DATABASE.md), [API scope](#api-scope) and [security requirements](SECURITY.md).
