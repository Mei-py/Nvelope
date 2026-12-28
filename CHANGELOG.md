# Changelog

## 0.2.0

Cash movements and transaction history passed [verification](docs/TESTING.md#version-020-local-verification) on main at `a9a7756`.

- Record income and expenses, transfer money between accounts and include optional fees. Home shows monthly totals and the five latest entries.
- Reconcile balances, record missing transactions and track adjustments separately from income and spending. Archive and restore accounts with their history intact.
- Search transactions, filter by account, period, amount or category and review daily totals. Open history from Home, account cards and the archive.
- Preview balance changes before editing or deleting entries. Keep the original reconciliation snapshot when correcting an adjustment.

Before upgrading, review the [migration and backup notes](docs/DEPLOYMENT.md#local-startup) for accounts migration 0006.

## 0.1.0

Blocks 1–4 passed [final verification](docs/TESTING.md#version-010-verification) on main at `3f28836`.

### Foundation

- Added the Django project, local PostgreSQL service, Docker Compose setup, migrations and health endpoint. See [local startup](docs/DEPLOYMENT.md#local-startup).
- Added Ruff, pytest, Playwright and GitHub Actions. See [local checks](docs/ENGINEERING.md#local-checks).

### Access

- Added administrator-managed users, password changes and resets, sign-in, optional 30-day sessions and sign-out.
- Protected application routes and added temporary sign-in limits shared by the application and admin.

### Shared interface

- Added responsive navigation across eight protected sections and light and dark themes saved per user.
- Added shared form controls, dialogs, validation and feedback, plus [80 colors](docs/design/envelope-palette.md) and [482 icons in 15 groups](docs/UI_UX.md#icon-picker).

### Accounts and catalogues

- Provision one empty personal budget per user and isolate financial records by budget, with a Moscow time zone default and revision-based write protection.
- Add account creation and editing, dated opening movements, independent headline and budget totals, one active default account, and confirmed opening balance corrections. Store rubles as exact decimals and share the budget lock across financial writes.
- Add Settings with owner-scoped manual expense categories, subcategories and income sources, shared icons and colors, independent empty states and archive counts. Subcategories inherit their parent color and spending type.
- Add confirmed category and source archiving and restoration, restore only the original category archive batch, resolve name conflicts atomically, and allow confirmed deletion of unused expense categories without cascading to children.
- Provide both themes and responsive account and Settings layouts, accessible shared controls, and recovery from stale revisions and unsuccessful responses. See the [block 4 design](docs/BLOCK_4_DESIGN.md) and [development plan](docs/DEVELOPMENT_PLAN.md#block-4-stages).

See the [development plan](docs/DEVELOPMENT_PLAN.md) for upcoming work and the [decision log](docs/DECISIONS.md) for design history.
