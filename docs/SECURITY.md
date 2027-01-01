# Security and data handling

The MVP uses Django admin for user creation. Users sign in with a username and password, can sign out and can change their password. Isolate each user's financial data from the first milestone. Public registration and email-based recovery are later features.

“Запомнить меня” sets a 30-day session lifetime. Otherwise use a browser-session cookie. Explicit sign-out ends the session in either mode.

With an active session, `/login/` redirects to Home or a safe local `next` destination. A return to the sign-in page itself falls back to Home. After sign-out, the same bookmark shows the sign-in form.

## Approved MVP requirements (Q1044–Q1052)

**Personal budgets (D256).** Pass the authenticated user to [get_budget](../budgets/selectors.py). It denies anonymous and inactive users and fails closed if the budget is missing. As financial features ship, scope pages, fragments, form choices, bank suggestions, totals, previews and writes to that budget. Recheck all referenced records, including category parents and replacement defaults. Reject foreign identifiers without disclosing records. Keep financial models out of Django admin and protect budgets against cascading user deletion. Do not provision financial data on GET or theme changes.

[Account creation](../accounts/services.py) takes the authenticated user and resolves the budget on the server. The [creation endpoint](../accounts/views.py) verifies a signed UUID, revision and first-account flag scoped to the owner and budget. Explicit replacement of an existing default requires a separate signature over the token and validated inputs. The first automatic default is derived under lock. A UUID or matching digest alone confers no authority. Keep movement queries scoped through the owning account and financial models out of Django admin.

Transaction corrections use authenticated, uncached GET and CSRF-protected POST requests. Resolve the visible movement and every linked reference within the owner's budget. Reject archived accounts on writes. Sign the original and proposed values, owner, budget, revision, financial day, affected balances and reconciliation warning. Recheck under lock. A replay after a successful change cannot apply it twice because the revision has advanced. After a lost response check history before retrying.

**Revision history (stage 3.5, D400–D401).** Treat [full operation snapshots](DATABASE.md#transaction-revision-history) as private financial data, including earlier comments and deleted records. Restrict access to the authorized budget. Keep snapshots out of admin, application logs and diagnostics. Apply the 30-day expiry after deletion independently of backup rotation. [Cleanup](DEPLOYMENT.md#transaction-revision-expiry) retains submission keys. The purge command reports only counts or a generic failure. Only activate an upgraded budget after checking ownership, financial links and the reviewed revision.

Account edits resolve active targets and replacement defaults inside the authenticated budget. Foreign and archived IDs return 404. The server signs the validated proposal, owner, budget, target, action, revision, financial day and relevant figures. Only the signature travels in the confirmation token. Rebuild it under lock and reject changes before writing. A new financial day requires a fresh preview even if the revision has not changed.

Category draft reads and saves resolve the budget from the authenticated user. Expose only active top-level parent choices and valid owned active editing targets. Reject foreign and archived targets or parents and reject attempts to move a child or override inherited fields. POST requires CSRF and the draft budget revision. The existing catalogue service locks the budget and rechecks the revision and references before writing.

Catalogue archive, restoration and deletion use separate CSRF-protected action endpoints and signed proposals scoped to the authenticated owner, target, action and budget revision. A conflict response contains only affected records from the current budget. The browser requests a new proposal after replacement-name changes and confirms that proposal before any mutation. Preserve drafts after stale or uncertain submissions and require review of current data before retrying.

[Envelope services](../envelopes/services.py) resolve active targets inside the authenticated budget. A foreign or archived ID fails before revision checks. Type changes require a signature over the owner, budget, revision, financial day, envelope, previous type and validated proposal. Rebuild it under lock. A stale revision, a different day or an edited proposal requires a fresh preview. Envelope settings have no admin registration.

The [overview](../envelopes/views.py) accepts authenticated GET and HEAD requests and disables caching. It derives the budget from the signed-in user and exposes only the count of archived envelopes. Search terms and filters stay in the browser. The month is the only overview control that changes the URL.

Archive search runs locally on the owner's archived rows. Archived details and history are read-only. [Archive, restore and delete](../envelopes/lifecycle.py) require a CSRF-protected POST for preview and confirmation. The server binds the validated action to the owner, budget, revision, financial day, target state and relevant links. A replacement name requires a new signed proposal. Recheck eligibility under lock, reject stale confirmations and roll back every affected row on failure. Never retry an uncertain commit automatically.

[Reallocation](../envelopes/reallocation_views.py) signs the declared draft fields, owner, budget, financial day and a digest of the server projection. The signed response contains private data and must not enter URLs or logs. Recompute the split under the budget lock and reject a stale revision with HTTP 409. A matching retry returns the prior success without posting again. Reject reused keys with changed content. Render user comments as text.

The [details endpoint](../envelopes/urls.py) reads a single active envelope and its description on demand. Creation, editing, a type preview and setting a star require authenticated, CSRF-protected POST requests. Accept only declared fields. The client cannot assign ownership, a balance, a favorite slot or archive status. Under D454, accept a requested empty position (target_slot) only when creating a starred envelope or adding a star. Validate the range, ownership, revision and availability under the budget lock. Never move or evict another favorite. Return the revision associated with the read or write. Reject stale updates with HTTP 409 and keep the draft open. After an uncertain response check the saved record before retrying.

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
