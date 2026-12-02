# SpendWise backend

FastAPI serves `/api/v1`. `app/api` handles requests, `app/services` applies business rules, `app/repositories` owns SQLAlchemy queries, and `app/worker` handles scheduled work and account emails through Celery. PostgreSQL stores application data, and Redis supports caching and Celery. The backend source and Python project files live at the repository root.

## Local setup

From the repository root, initialize the development settings and start Docker:

```sh
python3 scripts/setup_dev.py
make up-build
make seed
make smoke
```

The API is available at [localhost:8000](http://localhost:8000). Compose runs Alembic before the API starts. The frontend on port 3000 proxies `/api/v1` to the API and preserves the browser host for cookie-authenticated writes.

Install uv and run `make install` to use the locked host tools. For backend-only development, `make dev` runs the API with reload and `make worker` starts a local Celery worker. Stop the Docker app with `make down` before using that workflow so the port is available.

## Email delivery

The Docker development stack captures account emails at [localhost:8025](http://localhost:8025) by default, including messages addressed to real inboxes. For external delivery, add your provider's values to the ignored root `.env`:

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=your-smtp-username
SMTP_PASSWORD=your-smtp-password
EMAILS_FROM_EMAIL=notifications@example.com
EMAILS_FROM_NAME=SpendWise
```

Use the provider's approved sender address and SMTP credentials. Port 587 uses STARTTLS by default and port 465 uses implicit TLS. Existing `SPENDWISE_DEV_SMTP_*` settings take precedence, so remove conflicting development overrides. Set `SPENDWISE_DEV_FRONTEND_URL` to a reachable HTTPS address if recipients will open links away from the machine running SpendWise. Google OAuth settings are unnecessary.

Run `make up` after changing local settings. Sign in with an unverified account and choose **Send verification email**. The app reports whether the relay accepted the message. If it was accepted and the message is absent, check the provider's delivery log and spam folder. Verify that the provider permits delivery to the recipient, especially in sandbox mode.

## Checks and production

- Run `make check` for lint, formatting, types, Bandit, dependency audit, and pytest. The test suite uses its own PostgreSQL and Redis.
- Run `make openapi` after changing the API schema. See the [API contract](../docs/api-contract.md) for runtime details.
- Production requires private PostgreSQL and Redis, HTTPS ingress, deployment secrets, and `SPENDWISE_FRONTEND_URL` plus the exact browser origin in `SPENDWISE_CORS_ORIGINS`. Configure SMTP through `SPENDWISE_SMTP_*` settings in [production Compose](../docker-compose.prod.yml). Apply migrations with `make prod-migrate` before `make prod-up`.
- Use the [restore runbook](../docs/RESTORE.md) to back up and recover PostgreSQL.
