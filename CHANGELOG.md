# Changelog

## Unreleased

No version has been released yet. The following changes are available on main.

### Foundation

- Added the Django project, local PostgreSQL service, Docker Compose setup, migrations and health endpoint. See [local startup](README.md#local-startup).
- Added Ruff, pytest, Playwright and GitHub Actions. See [local checks](docs/ENGINEERING.md#local-checks).

### Access

- Added administrator-managed users, password changes and resets, sign-in, optional 30-day sessions and sign-out.
- Protected application routes and added temporary sign-in limits shared by the application and admin.

### Shared interface

- Added responsive navigation across eight protected sections and light and dark themes saved per user. Financial sections still contain placeholders.
- Added shared form controls, dialogs, validation and feedback, plus [80 colors](docs/design/envelope-palette.md) and [482 icons in 15 groups](docs/UI_UX.md#icon-picker).

See the [development plan](docs/DEVELOPMENT_PLAN.md) for upcoming work and the [decision log](docs/DECISIONS.md) for design history.
