# Running Nvelope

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

If a service is stopped, open its log volume in Docker Desktop or inspect its state with `docker inspect --format '{{json .State}}' nvelope-web-1`. Docker's per-container logs rotate separately and disappear on recreation. The [startup script](../service-log.sh) records fixed event names to avoid copying SQL, request URLs, secrets or financial data into diagnostics. Abrupt termination can lose the last events. If no new `starting` event appears, check Docker Desktop itself. On Windows, look for start and stop requests in `%LOCALAPPDATA%\Docker\log\vm\init.log`. Treat engine logs as private.

For local Python commands and pgAdmin, connect to `127.0.0.1:25438`. The web container connects to `db:5432` on the Compose network. For an existing installation, set `POSTGRES_PORT=25438` in the local `.env`, rerun the startup command above and update any saved pgAdmin connection. Keep the existing credentials and database volume.

For the 0.2.0 corrections upgrade, back up the database before applying [accounts migration 0006](DATABASE.md#reconciliation-storage-in-stage-32-d321). Rebuild the local app with `docker compose up --build --wait --no-deps web` when the database is running. Run `docker compose exec -T web python manage.py migrate --check` and `docker compose exec -T web python manage.py verify_balances`. Expect zero mismatches. After any reconciliation is voided, reversing 0006 would discard its status and is blocked. Prefer a forward fix. If a restore is necessary, preserve the current database separately before restoring a compatible backup and matching code.

The development server applies migrations at startup. Expect HTTP 200 and `{"status":"ok"}` when PostgreSQL responds. A database failure returns HTTP 503. Compose keeps the database volume across shutdowns. Rebuild after source changes. See [local checks](ENGINEERING.md#local-checks) for tests.

Run `docker compose exec web python manage.py verify_balances` to check all stored balances. Expect `checked=0 mismatches=0` on an empty installation. The command reports counts only and never modifies data. A nonzero exit indicates a discrepancy or a failed check.

When upgrading an existing volume to stage 4.2.1, pause user creation before startup. Back up PostgreSQL and test restoration separately. Rebuild the web container and check [budget coverage](DATABASE.md#block-4-ownership-and-migrations) before allowing new users. Each administrator and regular user receives an empty budget. A protected budget prevents deletion of its owner.

### First sign-in

The superuser you create here has administrator privileges only in your local copy of Nvelope. This account grants no access to any other installation.

With Compose running, create your first local administrator interactively:

```sh
docker compose exec web python manage.py createsuperuser
```

Open [Django admin](http://127.0.0.1:8000/admin/) and add a regular user under Users. Leave staff and superuser permissions off. Sign out of admin, then [sign in](http://127.0.0.1:8000/login/) with the regular account. Admin and app share a browser session. Use a separate browser profile to test both at once.

Use Home or Settings to change the current password or sign out. For a forgotten password, the administrator can set a new one from the user's admin page. See [access rules](SECURITY.md). Stop local services with `docker compose down`.

## Deployment planning

The local Docker command uses Django's development server with `--insecure` to serve static files while `DEBUG=False`. Keep this limited to local Compose. Serve collected static assets separately when deploying with Gunicorn and HTTPS.

Develop and validate the personal MVP locally. Use Docker Compose to start Django and PostgreSQL together (Q1043). The [local Compose configuration](../compose.yaml) passed local startup and persistence checks. After stabilization, deploy to a server for private access from a phone and computer. Public registration follows later. Use a private Linux VPS running Docker Compose. Caddy terminates HTTPS and forwards application requests to Gunicorn. Run scheduled work through Django management commands. Select the hosting provider, scheduler and domain before deployment.

**Q1048–Q1052.** Require HTTPS for deployed access. Supply secrets and database settings through environment variables outside the repository. Schedule daily encrypted database backups to storage separate from the primary server with 30-day retention. Verify recovery using an isolated restore.

Before the first deployment, document the selected environment, configuration and secrets, database initialization, migration procedure, application startup and notification scheduling.

Before every server update, create a fresh database backup and identify the previous application version. Document how to restore a compatible schema and recover data if rollback is necessary. Verify the health check, sign-in and a scheduled task after deployment. Rehearse restoration in an isolated environment. GitHub Actions runs tests on pull requests and pushes to main. Deployment is a separate step. Record verified commands here once the environment exists. See [Security](SECURITY.md) for access and data handling decisions.

## Envelope transition (0.3.0)

Obtain approval for the working database separately from the rehearsal. Pause writes, record the current application revision and create a fresh full PostgreSQL backup outside the repository. Confirm it restores into an isolated database. Keep the application offline until verification finishes.

1. Apply schema migrations and check for pending migrations.
2. Follow the [per-budget rehearsal](TESTING.md#r4r6-rehearsal). Compare each inventory with the approved matches. Stop on changed or conflicting mappings. Apply each reviewed digest only to its own budget. A repeated run must report complete mappings.
3. Compare original account, movement and expense data. Only the new columns may differ. Run `python manage.py verify_balances`. Check history, card counts and settings before reopening writes.
4. If any step fails, keep writes paused. Restore the full backup into a clean database and use the matching prior application revision. Validate balances before switching back. Do not rely on reverse migrations. Reversal can stop after partially rolling back the migration graph, and reversing transactions 0005 is blocked for excluded purchases.
