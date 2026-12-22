# Architecture

## Current baseline

[Python dependencies](../requirements.txt) include Django 5.2.20 and psycopg 3.3.10. The web application is in design. The database engine, rendering approach, API strategy and background task runtime await technical review.

## Responsibilities to preserve

All linked financial changes must commit in a single database transaction. Recheck current balances on the server as part of the write. When concurrent activity creates a shortfall, return the updated balance and offer coverage before proceeding. Identify each submission independently of its values. A retry must recover the previous result or execute once if the original failed. Two intentional submissions with identical values remain distinct.

- Planning stores expectations and supports future periods, templates and annual comparisons.
- Accounts track real balances and movements. Envelopes assign money across accounts.
- Reporting derives actuals from transactions and compares them with plans.
- Savings tracks goals and contributions. Forecasts use eligible funds and spending history.
- Notifications use commitment schedules and spending thresholds for in-app and Telegram messages.

These responsibilities describe behavior. Module boundaries and storage choices are open. A purchase affects several views, so the implementation must keep them consistent if a write fails or is retried.

See the [data model](DATABASE.md), [API scope](API.md) and [security questions](SECURITY.md).
