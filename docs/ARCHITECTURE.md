# Architecture

## Current baseline

[Python dependencies](../requirements.txt) include Django 5.2.20 and psycopg 3.3.10. The local skeleton uses PostgreSQL 17 and a database readiness endpoint. Run scheduled work through Django management commands invoked by a scheduler. The private deployment uses Docker Compose, Gunicorn and Caddy on a Linux VPS. See [deployment](DEPLOYMENT.md).

## Approved MVP architecture (Q1036–Q1043)

Keep Django's built-in `User` model for the MVP (D228).

Build one Python and Django application with modules for accounts, transactions, envelopes, planning, savings and reporting. Use PostgreSQL from the first local development milestone. Start the application and database together with Docker Compose.

Render pages and HTML fragments with Django templates. Use HTMX and JavaScript for interactions and shared components styled with custom CSS based on the approved mockups. Defer a separate REST API until a mobile client or external integration needs it.

Calculate all financial results on the server using exact decimal arithmetic. Store monetary amounts to the kopeck without floating-point values. Follow the [financial rules](BUSINESS_LOGIC.md) for calculation and display precision. For live previews, request a recalculation from Django and update the affected fragment. Recheck the underlying data when saving.

## Responsibilities to preserve

These responsibilities span releases. Follow the [MVP scope](PRD.md#approved-personal-mvp) when choosing what to build.

All linked financial changes must commit in a single database transaction. Recheck current balances on the server as part of the write. When concurrent activity creates a shortfall, return the updated balance and offer coverage before proceeding. Identify each submission independently of its values. A retry must recover the previous result or execute once if the original failed. Two intentional submissions with identical values remain distinct.

- Planning stores expectations and supports future periods, templates and annual comparisons.
- Accounts track real balances and movements. Envelopes assign money across accounts.
- Reporting derives actuals from transactions and compares them with plans.
- Savings tracks goals and contributions. Forecasts use eligible funds and spending history.
- Notifications use commitment schedules and spending thresholds for in-app warnings. Telegram alerts follow in version 1.0.

These responsibilities describe behavior. Detailed module boundaries and the physical schema remain open. A purchase affects several views, so the implementation must keep them consistent if a write fails or is retried.

See the [data model](DATABASE.md), [API scope](API.md) and [security requirements](SECURITY.md).
