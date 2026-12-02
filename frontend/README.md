# SpendWise frontend

This is the React and TypeScript web app. Vite builds the assets, TanStack Query manages server data, and Radix controls handle dialogs and sheets. The browser uses same-origin API requests and HTTP-only session cookies.

## Run locally

From the repository root, run `python3 scripts/setup_dev.py` the first time, then `make up-build`. The Docker frontend is available at [localhost:3000](http://localhost:3000). Run `make seed` to load the demo account and sample transactions. The [root README](../README.md) has the demo credentials.

For hot reload, install Node.js 22.23.5 and the locked frontend packages. Use separate terminals for `make dev` and `make frontend-dev`. Stop the Docker app first if it is publishing the same ports.

```sh
make install
make frontend-install
```

Vite serves port 3000 and proxies `/api/v1` to the API on port 8000. Start a Celery worker with `make worker` if you need background jobs in this host development workflow. Use the Docker stack for the complete Mailpit flow.

## Routes and source

| Area | Path | Source |
| --- | --- | --- |
| Landing page | `/` | `src/app/LandingPage.tsx` |
| Sign in and registration | `/login`, `/register` | `src/features/auth/` |
| Verify or recover an account | `/verify-email`, `/forgot-password`, `/reset-password` | `src/features/auth/` |
| Dashboard | `/overview` | `src/features/dashboard/` |
| Ledger and categories | `/transactions`, `/categories` | `src/features/transactions/`, `src/features/categories/` |
| Account and password | `/profile` | `src/features/profile/` |

## Verify changes

Run `make frontend-check` for ESLint, Vitest, strict TypeScript, the production build, contrast, and bundle budgets. With Playwright Chromium and its system dependencies installed, run `make frontend-e2e` to exercise the app against disposable API services on separate ports. The browser checks also cover small-screen layout, automated accessibility rules, and theme preferences.

After backend contract changes, run `make openapi` and `npm --prefix frontend run api:generate` from the repository root. See the [API contract](../docs/api-contract.md) for the proxy and cookie requirements.
