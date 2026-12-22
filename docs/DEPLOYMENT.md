# Deployment planning

The local Docker command uses Django's development server with `--insecure` to serve static files while `DEBUG=False`. Keep this limited to local Compose. Serve collected static assets separately when deploying with Gunicorn and HTTPS.

Develop and validate the personal MVP locally. Use Docker Compose to start Django and PostgreSQL together (Q1043). The [local Compose configuration](../compose.yaml) passed local startup and persistence checks. See [startup instructions](../README.md#local-startup). After stabilization, deploy to a server for private access from a phone and computer. Public registration follows later. Use a private Linux VPS running Docker Compose. Caddy terminates HTTPS and forwards application requests to Gunicorn. Run scheduled work through Django management commands. Select the hosting provider, scheduler and domain before deployment.

**Q1048–Q1052.** Require HTTPS for deployed access. Supply secrets and database settings through environment variables outside the repository. Schedule daily encrypted database backups to storage separate from the primary server with 30-day retention. Verify recovery using an isolated restore.

Before the first deployment, document the selected environment, configuration and secrets, database initialization, migration procedure, application startup and notification scheduling.

Before every server update, create a fresh database backup and identify the previous application version. Document how to restore a compatible schema and recover data if rollback is necessary. Verify the health check, sign-in and a scheduled task after deployment. Rehearse restoration in an isolated environment. GitHub Actions runs tests on push. Deployment is a separate step. Record verified commands here once the environment exists. See [Security](SECURITY.md) for access and data handling decisions.
