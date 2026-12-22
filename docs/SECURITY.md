# Security design questions

The MVP uses Django admin for account creation. Users sign in with a username and password, can sign out and can change their password. Isolate each user's financial data from the first milestone. Public registration and email-based recovery are later features.

| Area | Question to resolve |
| --- | --- |
| Identity | How should session expiry and administrator-assisted recovery work? |
| Ownership | How is access scoped to the current user's accounts, envelopes, reports and exports? |
| Telegram | How is a chat linked, verified and disconnected? What financial details may appear in a message? |
| Data handling | Which fields may appear in logs, backups and support diagnostics? |
| Lifecycle | How can a user export or delete financial history? |
| Operations | Where are secrets stored and how is recovery tested? |

Use synthetic financial examples in public documentation and test fixtures.
