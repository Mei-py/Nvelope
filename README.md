# Nvelope

<img src="docs/design/baksik-readme.png" alt="Baksik holding a mint envelope with a gold coin seal" width="96" align="right">

Nvelope is a personal budgeting web app. The MVP interview is complete and work on the project skeleton has started. It helps people plan a month, divide money they have received into envelopes, and see how much they can spend today while keeping upcoming bills covered.

For example, you might plan to spend 20,000 RUB on groceries, put 15,000 RUB in the grocery envelope and spend 12,000 RUB. You have **3,000 RUB available** for groceries and **8,000 RUB left in the monthly plan**.

The first user will start with a clean budget and enter transactions manually. The project is also a portfolio project intended to grow into a free public service for individuals.

## Project status

The [approved architecture](docs/ARCHITECTURE.md) uses Django, PostgreSQL, Django templates, HTMX, JavaScript and custom CSS. The skeleton exposes only `/health/`. Sign-in and budget screens are pending.

Start with the [development plan](docs/DEVELOPMENT_PLAN.md) and [engineering rules](docs/ENGINEERING.md). The first milestone covers the project skeleton, sign-in and user isolation.

For local development, install the [development dependencies](requirements-dev.txt) and run the [Ruff checks](docs/ENGINEERING.md#local-checks). The [project instructions](AGENTS.md) cover coordination of the eight Codex roles.

## Local startup

Use Docker Compose v2 with Linux containers. Copy `.env.example` to `.env` once. Generate two separate values with `python -c "import secrets; print(secrets.token_hex(48))"` and fill in DJANGO_SECRET_KEY and POSTGRES_PASSWORD. Keep the file private. PostgreSQL uses these database credentials when initializing the volume.

```sh
docker compose up --build --wait
curl --fail http://127.0.0.1:8000/health/
docker compose down
```

The development server applies migrations at startup. Expect HTTP 200 and `{"status":"ok"}` when PostgreSQL responds. A database failure returns HTTP 503. Compose keeps the database volume across shutdowns. Rebuild after source changes. See [local checks](docs/ENGINEERING.md#local-checks) for tests and [verification status](docs/TESTING.md#skeleton-verification).

## Documentation

| Topic | Read |
| --- | --- |
| Product scope | [Requirements](docs/PRD.md), [User stories](docs/USER_STORIES.md), [Interface](docs/UI_UX.md) |
| Financial model | [Glossary](docs/GLOSSARY.md), [Business rules](docs/BUSINESS_LOGIC.md) |
| Engineering | [Architecture](docs/ARCHITECTURE.md), [Data model](docs/DATABASE.md), [API](docs/API.md) |
| Operations and quality | [Security](docs/SECURITY.md), [Testing](docs/TESTING.md), [Deployment](docs/DEPLOYMENT.md) |
| Project history and plans | [Decisions](docs/DECISIONS.md), [Roadmap](docs/ROADMAP.md), [Changelog](CHANGELOG.md) |
| Working in this repository | [Agent instructions](AGENTS.md) |
