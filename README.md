# Nvelope

<img src="docs/design/baksik-readme.png" alt="Baksik holding a mint envelope with a gold coin seal" width="96" align="right">

Nvelope is a personal budgeting web app in development. Its goal is to help people plan a month, divide money they have received into envelopes, and see how much they can spend today while keeping upcoming bills covered.

For example, you might plan to spend 20,000 RUB on groceries, put 15,000 RUB in the grocery envelope and spend 12,000 RUB. You have **3,000 RUB available** for groceries and **8,000 RUB left in the monthly plan**.

The first user will start with a clean budget and enter transactions manually. The project is also a portfolio project intended to grow into a free public service for individuals.

## Project status

Version 0.1.0 is complete. Blocks 1–4 are merged into main. Users can sign in, change passwords, switch themes, manage accounts and correct opening balances. Each user has a separate personal budget. Settings supports manual expense categories, subcategories and income sources, including archiving, restoration and deletion of eligible categories. See the [verification results](docs/TESTING.md#version-010-verification) and [architecture](docs/ARCHITECTURE.md).

Start with the [development plan](docs/DEVELOPMENT_PLAN.md), [engineering rules](docs/ENGINEERING.md) and [block 4 technical design](docs/BLOCK_4_DESIGN.md).

For local development, install the [development dependencies](requirements-dev.txt) and run the [Ruff checks](docs/ENGINEERING.md#local-checks). The [project instructions](AGENTS.md) cover coordination of the eight Codex roles.

## Local startup

On first startup with a new Docker volume, Compose creates your own local PostgreSQL database. It starts with no user accounts or budget data. Subsequent runs reuse the data in that volume.

Use Docker Compose v2 with Linux containers. Copy `.env.example` to `.env` once. Generate two separate values with `python -c "import secrets; print(secrets.token_hex(48))"` and fill in DJANGO_SECRET_KEY and POSTGRES_PASSWORD. Keep the file private. PostgreSQL uses these database credentials when initializing the volume.

```sh
docker compose up --build --wait
curl --fail http://127.0.0.1:8000/health/
```

After the first successful build, opening Docker Desktop starts both services under the [unless-stopped policy](https://docs.docker.com/engine/containers/start-containers-automatically/). A manual stop persists across restarts. Run `docker compose up -d --wait` to resume both services after a manual stop or `docker compose down`. The test command ending in `db` only starts PostgreSQL. Web checks database connectivity before migrations even when Docker Engine starts both services simultaneously.

### Local diagnostics

Check current container state and recent events from the project directory.

```sh
docker compose ps -a
docker compose logs --timestamps --tail 100 web db
docker compose exec -T web tail -50 /var/log/nvelope/events.log
docker compose exec -T db tail -50 /var/log/nvelope/events.log
```

The last two commands read UTC events from separate [named volumes](https://docs.docker.com/engine/storage/volumes/) (`web_logs` and `db_logs`). Each keeps one active file and three older files of about 1 MiB each, newest archive first (`events.log.1` through `events.log.3`). These volumes survive container recreation and ordinary `docker compose down`. Never use `down -v` to troubleshoot a local installation. It also deletes the budget database volume.

If a service is stopped, open its log volume in Docker Desktop or inspect its state with `docker inspect --format '{{json .State}}' nvelope-web-1`. Docker's per-container logs rotate separately and disappear on recreation. The [startup script](service-log.sh) records fixed event names to avoid copying SQL, request URLs, secrets or financial data into diagnostics. Abrupt termination can lose the last events. If no new `starting` event appears, check Docker Desktop itself. On Windows, look for start and stop requests in `%LOCALAPPDATA%\Docker\log\vm\init.log`. Treat engine logs as private.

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
