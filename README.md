# SpendWise

[![CI](https://github.com/Manan-2805/SpendWise/actions/workflows/ci.yml/badge.svg)](https://github.com/Manan-2805/SpendWise/actions/workflows/ci.yml)
[![Frontend](https://github.com/Manan-2805/SpendWise/actions/workflows/frontend.yml/badge.svg)](https://github.com/Manan-2805/SpendWise/actions/workflows/frontend.yml)

SpendWise is a self-hosted personal expense tracker. Record income and expenses, organize them into categories, and review monthly totals in a responsive glass interface with light and dark themes. Each account has one persisted currency and stores amounts to two decimal places.

![SpendWise landing page](docs/screenshots/frontend/landing.png)

[Sign in](docs/screenshots/frontend/sign-in.png) · [Light dashboard](docs/screenshots/frontend/dashboard-light.png) · [Dark dashboard](docs/screenshots/frontend/dashboard-dark.png) · [Categories](docs/screenshots/frontend/categories.png) · [Mobile transactions](docs/screenshots/frontend/transactions-mobile.png)

## Try it locally

Install Docker with Compose, GNU Make, and Python 3. From the repository root, run:

```sh
python3 scripts/setup_dev.py
make up-build
make seed
make smoke
```

Open [localhost:3000](http://localhost:3000). Sign in with `demo@spendwise.com` and `Password123` to explore seven sample transactions, or create an account to try email verification. The demo credentials are for the local development stack.

- **Transactions.** Add, edit, delete, and filter income and expenses with categories, dates, notes, and tags.
- **Categories.** Create custom categories with colors and icons, and reassign transactions when deleting a category.
- **Reports.** Switch months, compare income and expenses, and explore the category breakdown.
- **Account.** Update your profile, verify your email, change or reset your password, and sign out of the current session. The API supports password-confirmed account deletion.

Verification and password reset emails go to Mailpit in the default Docker setup. [Local Mailpit inbox](http://localhost:8025)

## Architecture

```mermaid
flowchart LR
    Browser[React workspace] --> Nginx[Nginx same-origin proxy]
    Nginx --> API[FastAPI on Granian]
    API --> PG[(PostgreSQL)]
    API --> Redis[(Redis)]
    Beat[Celery Beat] --> Redis --> Worker[Celery worker]
    Worker --> PG
    Worker --> SMTP[SMTP relay or Mailpit]
```

React, TypeScript and TanStack Query handle browser UI and API state. FastAPI validates requests, SQLAlchemy provides transaction boundaries, and Alembic versions the PostgreSQL schema. Redis provides rate limiting, cache storage and Celery transport. PostgreSQL holds the email queue so requests can commit while the broker is down. Prometheus and Grafana are optional local monitoring tools.

```mermaid
sequenceDiagram
    participant Browser
    participant API
    participant PostgreSQL
    participant Worker
    Browser->>API: Request reset link
    API->>PostgreSQL: Commit token digest and delivery request together
    API-->>Browser: Generic acceptance message
    Worker->>PostgreSQL: Claim due request and check current token
    Worker->>Worker: Submit to SMTP and record outcome
```

| Path | Purpose |
| --- | --- |
| `app/api`, `app/services`, `app/repositories` | HTTP boundary, application rules and queries |
| `app/worker`, `alembic`, `docker` | Background work, schema history and runtime configuration |
| `frontend`, `tests`, `scripts` | Web workspace, verification suites and operational tools |

## Native development

Use Python 3.12 with uv and Node 22.23.5 with npm. Docker still provides PostgreSQL and Redis. Run `make install`, then `make dev` and `make worker` in separate terminals. Run `make frontend-install frontend-dev` in a third. The API listens on port 8000 and Vite on port 3000. Stop the Docker development stack first if it owns those ports.

The Docker stack reads local overrides from the ignored root `.env`. A development relay configuration looks like this.

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=example-user
SMTP_PASSWORD=replace-with-your-provider-password
SMTP_FROM=notifications@example.com
SMTP_FROM_NAME=SpendWise
```

Use STARTTLS on port 587 or implicit TLS on port 465. Set `SPENDWISE_DEV_FRONTEND_URL` if recipients need a different reachable development hostname. With native commands, provide `SMTP_*` and `FRONTEND_URL` in the local environment. See the production guide for HTTPS, private service URLs and generated deployment secrets.

## Sessions and financial data

The browser uses Secure HttpOnly cookies in production. Refresh rotates the credential family, and reuse revokes that family. Logout revokes the current family. Password changes, resets, email changes and deletion invalidate all sessions. Browser recovery distinguishes infrastructure errors from invalid credentials. Email changes and deletion require the current password.

The API transports money as decimal strings and PostgreSQL stores fixed-point values. `ACCOUNT_CURRENCY` sets the default for new accounts. `XXX` displays values without a currency label. Set the migration's legacy denomination explicitly if an earlier installation used a frontend currency label. [API contract](docs/api-contract.md) · [Deployment](docs/DEPLOYMENT.md)

## Verify and operate

| Guide | Covers |
| --- | --- |
| [Frontend](frontend/README.md) | React development, routes, API types, and browser tests |
| [API contract](docs/api-contract.md) | Authentication, errors, and same-origin proxy settings |
| [Deployment](docs/DEPLOYMENT.md) | GHCR images, TLS proxy, migration, monitoring and rollback |
| [Restore runbook](docs/RESTORE.md) | Backups, retention and disposable restore verification |
| [Threat model and decisions](docs/ARCHITECTURE.md) | Trust boundaries, failure policy and design trade-offs |
| [Performance](docs/PERFORMANCE.md) | Measured workload results and reproducible commands |
| [Final verification](docs/FINAL_VERIFICATION.md) | Executed checks, results and remaining limitations |

Use `make up` to start the existing Docker images, `make up-build` to rebuild after source changes, and `make down` to stop the application. The database lives in a named volume.

Run `make check`, `make frontend-check` and `make frontend-e2e`. Backend verification uses real disposable PostgreSQL and Redis, with an 85% line coverage gate. Frontend checks cover strict types, component tests, contrast and bundle budgets. Playwright exercises desktop and mobile widths, keyboard navigation, themes and the transaction-to-report flow. Generate contracts with `make openapi` and `npm --prefix frontend run api:generate`.

The stabilization run passed 206 backend tests at 88.74% coverage, 31 frontend tests and 9 browser cases. The local four-vCPU WSL 2 benchmark passed at 80 requests/s with 19.17 ms P95. A 20-user Locust run completed 436 requests with zero failures at a slower login ramp. [Verification](docs/FINAL_VERIFICATION.md) · [Benchmark methods and results](docs/PERFORMANCE.md)

CI verifies backend and frontend changes. The production workflow runs both gates again on the `main` commit, scans and smoke-tests the built images, and publishes SHA tags and digests to GHCR when all checks pass. Deploy both images at the same revision or by their recorded digests. [Deployment instructions](docs/DEPLOYMENT.md)

This project is designed for a small self-hosted installation. SMTP acceptance cannot guarantee delivery to an inbox. Protect the PostgreSQL backup, restrict the Redis and database networks, and keep the deployment behind HTTPS. [Threat model](docs/ARCHITECTURE.md)
