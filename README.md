# Nvelope

<img src="docs/design/baksik-readme.png" alt="Baksik holding a mint envelope with a gold coin seal" width="96" align="right">

Nvelope is a personal budgeting web app in development. Its goal is to help people plan a month, divide money they have received into envelopes, and see how much they can spend today while keeping upcoming bills covered.

For example, you might plan to spend 20,000 RUB on groceries, put 15,000 RUB in the grocery envelope and spend 12,000 RUB. You have **3,000 RUB available** for groceries and **8,000 RUB left in the monthly plan**.

The first user will start with a clean budget and enter transactions manually. The project is also a portfolio project intended to grow into a free public service for individuals.

## Project status

The [approved architecture](docs/ARCHITECTURE.md) uses Django, PostgreSQL, Django templates, HTMX, JavaScript and custom CSS. Blocks 1 through 3 of 0.1.0 are merged. The local app supports sign-in, password changes, sign-out and a shared interface with responsive navigation and two themes. Block 4 is implemented, locally verified and accepted by the owner. It adds personal budgets, account management and opening balance corrections, and Settings with manual expense categories, subcategories and income sources, including archiving, restoration and eligible category deletion. CI and merge are pending.

Start with the [development plan](docs/DEVELOPMENT_PLAN.md), [engineering rules](docs/ENGINEERING.md) and [block 4 technical design](docs/BLOCK_4_DESIGN.md).

For local development, install the [development dependencies](requirements-dev.txt) and run the [Ruff checks](docs/ENGINEERING.md#local-checks). The [project instructions](AGENTS.md) cover coordination of the eight Codex roles.

## Local startup

On first startup with a new Docker volume, Compose creates your own local PostgreSQL database. It starts with no user accounts or budget data. Subsequent runs reuse the data in that volume.

Use Docker Compose v2 with Linux containers. Copy `.env.example` to `.env` once. Generate two separate values with `python -c "import secrets; print(secrets.token_hex(48))"` and fill in DJANGO_SECRET_KEY and POSTGRES_PASSWORD. Keep the file private. PostgreSQL uses these database credentials when initializing the volume.

```sh
docker compose up --build --wait
curl --fail http://127.0.0.1:8000/health/
```

For local Python commands and pgAdmin, connect to `127.0.0.1:25438`. The web container connects to `db:5432` on the Compose network. For an existing installation, set `POSTGRES_PORT=25438` in the local `.env`, rerun the startup command above and update any saved pgAdmin connection. Keep the existing credentials and database volume.

The development server applies migrations at startup. Expect HTTP 200 and `{"status":"ok"}` when PostgreSQL responds. A database failure returns HTTP 503. Compose keeps the database volume across shutdowns. Rebuild after source changes. See [local checks](docs/ENGINEERING.md#local-checks) for tests and [latest verification](docs/TESTING.md#block-4-final-verification).

Run `docker compose exec web python manage.py verify_balances` to check all stored balances. Expect `checked=0 mismatches=0` on an empty installation. The command reports counts only and never modifies data. A nonzero exit indicates a discrepancy or a failed check.

When upgrading an existing volume to stage 4.2.1, pause user creation before startup. Back up PostgreSQL and test restoration separately. Rebuild the web container and check [budget coverage](docs/DATABASE.md#block-4-ownership-and-migrations) before allowing new users. Each administrator and regular user receives an empty budget. A protected budget prevents deletion of its owner.

### First sign-in

The superuser you create here has administrator privileges only in your local copy of Nvelope. This account grants no access to any other installation.

With Compose running, create your first local administrator interactively:

```sh
docker compose exec web python manage.py createsuperuser
```

Open [Django admin](http://127.0.0.1:8000/admin/) and add a regular user under Users. Leave staff and superuser permissions off. Sign out of admin, then [sign in](http://127.0.0.1:8000/login/) with the regular account. Admin and app share a browser session. Use a separate browser profile to test both at once.

Use Home or Settings to change the current password or sign out. For a forgotten password, the administrator can set a new one from the user's admin page. See [access rules](docs/SECURITY.md). Stop local services with `docker compose down`.

## Documentation

| Topic | Read |
| --- | --- |
| Product scope | [Requirements](docs/PRD.md), [User stories](docs/USER_STORIES.md), [Interface](docs/UI_UX.md) |
| Financial model | [Glossary](docs/GLOSSARY.md), [Business rules](docs/BUSINESS_LOGIC.md) |
| Engineering | [Architecture](docs/ARCHITECTURE.md), [Data model](docs/DATABASE.md), [API scope](docs/ARCHITECTURE.md#api-scope) |
| Operations and quality | [Security](docs/SECURITY.md), [Testing](docs/TESTING.md), [Deployment](docs/DEPLOYMENT.md) |
| Project history and plans | [Decisions](docs/DECISIONS.md), [Roadmap](docs/ROADMAP.md), [Changelog](CHANGELOG.md) |
| Working in this repository | [Agent instructions](AGENTS.md) |
