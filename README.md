# SpendWise

[![CI](https://github.com/Manan-2805/SpendWise/actions/workflows/ci.yml/badge.svg)](https://github.com/Manan-2805/SpendWise/actions/workflows/ci.yml)
[![Frontend](https://github.com/Manan-2805/SpendWise/actions/workflows/frontend.yml/badge.svg)](https://github.com/Manan-2805/SpendWise/actions/workflows/frontend.yml)

SpendWise is a self-hosted personal expense tracker. Record income and expenses, organize them into categories, and review monthly totals and category breakdowns from a responsive web workspace.

![SpendWise landing page](docs/screenshots/frontend/landing.png)

[Sign in](docs/screenshots/frontend/sign-in.png) · [Light dashboard](docs/screenshots/frontend/dashboard-light.png) · [Dark dashboard](docs/screenshots/frontend/dashboard-dark.png) · [Categories](docs/screenshots/frontend/categories.png) · [Mobile transactions](docs/screenshots/frontend/transactions-mobile.png)

## Key Features

- **Transactions.** Add, edit, delete, and filter income and expenses with categories, dates, notes, and tags.
- **Categories.** Create custom categories with colors and icons, and reassign transactions when deleting a category.
- **Reports.** Switch months, compare income and expenses, and explore the category breakdown.
- **Account.** Update your profile, verify your email, and change or reset your password.

## Architecture & Tech Stack

React and TypeScript call FastAPI through a same-origin Nginx proxy. PostgreSQL owns accounts and financial records. Redis supports cached reports, rate limiting and Celery transport. Alembic applies schema updates before the development API starts.

## Quick Start / Try the Demo

Install Docker with Compose, GNU Make, and Python 3. From the repository root, run:

```sh
python3 scripts/setup_dev.py
make up-build
make seed
make smoke
```

Open [localhost:3000](http://localhost:3000). Sign in with `demo@spendwise.com` and `Password123` to explore seven sample transactions, or create an account to try email verification. The demo credentials are for the local development stack.

Verification and password reset emails go to [Mailpit](http://localhost:8025) by default. Follow the backend guide to send through an external SMTP relay.

Use `make up` to start the existing Docker images, `make up-build` to rebuild after source changes, and `make down` to stop the application. The database lives in a named volume.

## Development

See the backend and frontend guides for Python, Node, locked installs and local development commands. The setup script writes ignored development settings.

## Build & Release

Build the development images with `make up-build`. See the backend guide for the production Compose configuration, private service prerequisites and migration command. The default branch currently documents a source build.

## Testing & Verification

Run `make check`, `make frontend-check`, and `make frontend-e2e` from the repository root. The backend suite uses disposable PostgreSQL and Redis and enforces 85% line coverage. The frontend checks cover lint, strict TypeScript, unit and component tests, contrast, and bundle size. Chromium checks the landing page, account navigation, and the transaction-to-report flow.

## Configuration & Security

Keep the database and Redis private. Replace local demo credentials before using a deployment outside loopback. Use synthetic transactions for demonstrations.

## Limitations & Deployment Scope

The local stack includes Mailpit. External mail requires an SMTP relay. Use the demo for a single self-hosted ledger, with no payment or bank integration.

## Further Documentation

| Guide | Covers |
| --- | --- |
| [Backend](backend/README.md) | FastAPI, PostgreSQL, Redis, Celery, SMTP, checks, and deployment |
| [Frontend](frontend/README.md) | React development, routes, API types, and browser tests |
| [API contract](docs/api-contract.md) | Authentication, errors, and same-origin proxy settings |
| [Restore runbook](docs/RESTORE.md) | PostgreSQL backup, recovery, and the disposable restore drill |
