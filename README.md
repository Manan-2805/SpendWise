# SpendWise

[![CI](https://github.com/Manan-2805/SpendWise/actions/workflows/ci.yml/badge.svg)](https://github.com/Manan-2805/SpendWise/actions/workflows/ci.yml)
[![Frontend](https://github.com/Manan-2805/SpendWise/actions/workflows/frontend.yml/badge.svg)](https://github.com/Manan-2805/SpendWise/actions/workflows/frontend.yml)

SpendWise is a self-hosted personal expense tracker. Record income and expenses, organize them into categories, and review monthly totals and category breakdowns from a responsive web workspace.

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
- **Account.** Update your profile, verify your email, and change or reset your password.

Verification and password reset emails go to [Mailpit](http://localhost:8025) by default. Follow the backend guide to send through an external SMTP relay.

## Develop and operate

| Guide | Covers |
| --- | --- |
| [Backend](backend/README.md) | FastAPI, PostgreSQL, Redis, Celery, SMTP, checks, and deployment |
| [Frontend](frontend/README.md) | React development, routes, API types, and browser tests |
| [API contract](docs/api-contract.md) | Authentication, errors, and same-origin proxy settings |
| [Restore runbook](docs/RESTORE.md) | PostgreSQL backup, recovery, and the disposable restore drill |

Use `make up` to start the existing Docker images, `make up-build` to rebuild after source changes, and `make down` to stop the application. The database lives in a named volume.

## Verification

Run `make check`, `make frontend-check`, and `make frontend-e2e` from the repository root. The backend suite uses disposable PostgreSQL and Redis and enforces 85% line coverage. The frontend checks cover lint, strict TypeScript, unit and component tests, contrast, and bundle size. Chromium checks the landing page, account navigation, and the transaction-to-report flow.

| Check | 2026-12-02 result |
| --- | --- |
| `make check` | 186 tests passed, 88.83% backend line coverage |
| `make frontend-check` | 29 tests passed, lint, types, build, contrast, and bundle budgets passed |
| `make frontend-e2e` | 3 Chromium tests passed |
| `npm audit --prefix frontend` | No vulnerabilities reported |
