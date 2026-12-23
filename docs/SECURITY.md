# Security and data handling

The MVP uses Django admin for account creation. Users sign in with a username and password, can sign out and can change their password. Isolate each user's financial data from the first milestone. Public registration and email-based recovery are later features.

“Запомнить меня” sets a 30-day session lifetime. Otherwise use a browser-session cookie. Explicit sign-out ends the session in either mode.

## Approved MVP requirements (Q1044–Q1052)

**Personal budgets (D256, planned).** Resolve ownership from the authenticated user on the server. Scope pages, fragments, form choices, bank suggestions, totals, previews and writes to that budget. Recheck all referenced records, including category parents and replacement defaults. Reject foreign identifiers without disclosing records. Keep financial models out of Django admin and protect budgets against cascading user deletion. Do not provision financial data on GET or theme changes.

Local access checks are tracked in [Testing](TESTING.md). Financial ownership, backups and production controls require separate verification as those features ship.

Both sign-in forms share a rolling counter per normalized username and client address (`REMOTE_ADDR`). A successful login clears that pair. The limit does not cover attempts spread across different names or addresses. Revisit broader rate limits and trusted proxy configuration before deployment. Remembered sessions expire 30 days from sign-in. Browser session restoration can preserve session cookies, so use explicit sign-out on shared devices.

- Administrators create users and reset forgotten passwords through Django admin. Limit the admin interface to user management. Keep financial records out of admin views. A password reset is a privileged action and does not provide isolation from a trusted operator.
- Scope all reads and writes to the authenticated user, including direct links, form submissions, HTML fragments, linked records, aggregates and reports. Reject references to another user’s records.
- After five failed sign-ins within 15 minutes, limit further attempts for 15 minutes. Apply this rule to both application and admin sign-in (D229).
- Supply application secrets, service passwords and database connection settings through environment variables outside version control.
- Exclude credentials, financial amounts, account names, comments and other personal financial details from logs and diagnostics.
- Take encrypted database backups daily, store them separately from the primary server and retain them for 30 days. See [deployment](DEPLOYMENT.md).
- Require HTTPS for all deployed access, including sign-in and administration.

Use synthetic financial examples in public documentation and test fixtures.

## Later reviews

Review Telegram linking, verification, disconnection and message privacy with that integration. Review export and deletion of financial history with the corresponding release.
