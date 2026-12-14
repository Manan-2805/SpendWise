# Final verification

## Revisions and scope

| Reference | Revision |
| --- | --- |
| Original `origin/main` | `5ebd624` |
| Runtime stabilization | `be11babd75bd506c4fc716e2cc8a89aded7de910` |
| Final application, release tooling and benchmark source | `02d7f18ae2c3a7f59b3d694e732dabe7def4d5ef` |

The report accompanies a documentation commit on `codex/20261202-final-stabilization`. The comparison is against the freshly fetched `origin/main` baseline. The [change log](CHANGELOG_AI.md) names every changed file and its reason.

## Confirmed findings and resolutions

| Finding | Resolution and evidence |
| --- | --- |
| Failed credentials emitted logs but rolled their audit rows back | Commit the failed-login audit before raising the client error. PostgreSQL regressions reproduced the missing rows for known and unknown identities. Unknown addresses are omitted from the new audit payloads. |
| Mail publication depended on an in-process callback after commit | Persist the digest and outbox record atomically. Celery polls with leases, expiry checks and bounded retry. PostgreSQL tests covered a broker-independent commit, stale jobs and SMTP rejection followed by recovery. |
| Frontend proxy identity and HTTP response caching had implicit defaults | Nginx overwrites its app header, and FastAPI accepts it from the explicit peer. A production smoke case supplied changing header values and hit the same expected login limit. Private API resources use `no-store`. |
| Sensitive profile changes and account deletion relied on the session alone | Require the current password. The UI collects it for email changes. Deletion disables the account, invalidates sessions and clears password and email-token digests. |
| Logout revoked every device, and refresh reuse left newly issued access tokens usable | Put the family identifier in access JWTs and validate the current family. Logout revokes that family and security changes retain account-wide invalidation. Integration tests exercise two sessions and concurrent refresh. |
| A temporary refresh failure cleared frontend account state | Propagate recoverable service and network errors. Clear account state when credentials are definitively invalid. Integration tests cover refused database and Redis connections. |
| Email and password tokens needed fresh state during contention | Lock and reload accounts during token issuance and consumption. Concurrent verification and reset produced one successful consumer each. |
| Historical amounts inherited the frontend build's currency | Store the denomination per account. Preserve existing amounts during migration and resolve formatting from the account API. Changing the default leaves existing data labels intact. |
| Account updates used a read-modify-write cache increment | Increment under SQL and serialize relevant finance changes against the active account. The concurrent category-type regression allows only one conflicting change to succeed. |
| The ORM and migrated transaction indexes had drifted | Add the category reference index and remove the redundant user index declaration. The previous-schema drill finished with `alembic check` reporting no new operations. |
| Scheduled report fan-out performed work without a saved report artifact | Remove the schedule and keep report requests on demand. Retain legacy task names and the balance-trend API for compatibility. |
| Old production OS layers failed the image vulnerability policy | Owner-approved OS updates reduced the release scan from 2 critical and 100 high backend findings and 11 high frontend findings to zero high or critical findings in both images. |

The audit also checked authenticated CORS and origin rules, resource ownership, category reassignment, transaction filters, pagination, decimal aggregation, Redis cache expiry, startup probes, and structured logging. Existing flows remained covered by the integration and browser suites. Native Uvicorn access logging is disabled to keep URL tokens out of logs.

## Executed checks

| Command or check | Observed result |
| --- | --- |
| `make check` | 206 backend tests passed on real disposable PostgreSQL and Redis. Line coverage **88.74%** passed the 85% gate. Ruff lint and format, Mypy, Bandit and pip-audit passed. |
| `make frontend-check` | 31 Vitest tests in 6 files. ESLint, TypeScript, Vite build, contrast and bundle budgets passed. |
| `make frontend-e2e` in the Playwright 1.65.1 image | 9 passed, 3 each in Chromium, Firefox and WebKit. Desktop and 390-pixel layouts, keyboard interaction and both themes passed. The locked WSL Firefox build crashed inside axe, so automated axe assertions ran in Chromium and WebKit. Firefox ran the same functional browser flows. |
| `make openapi` and `npm --prefix frontend run api:generate` | Generated the checked-in OpenAPI and TypeScript contracts. |
| Gitleaks staged scan and commit hook | Passed. A full-history scan flagged one test `Settings` signing fixture in `c7b448f8`. Current tests generate their signing value per run. |
| Bandit, pip-audit and `npm audit --prefix frontend` | Bandit identified no issues. No known dependency findings in the Python and npm audits. The local SpendWise distribution has no PyPI advisory entry. |
| Production Docker builds and `bash scripts/smoke_production.sh` | Patched backend and frontend images built. Readiness, Celery worker ping, Secure HttpOnly cookie flags, family logout, exact `10.01` report, frontend/API headers and proxy-bound rate limiting passed. |
| Trivy 0.70.0, `--scanners vuln --severity HIGH,CRITICAL --exit-code 1` | Both final runtime images passed with zero findings at the release thresholds. |
| Release workflow configuration audit | Confirmed the `main` push trigger, both same-commit reusable verification jobs, scoped registry write access and scan/smoke ordering before pipeline publication. |
| Fresh migration | Verified by the production smoke stack and fresh browser test databases. |
| `bash scripts/restore_drill.sh` | Previous schema `a8b7e2d1c690` upgraded to `d0a54a2bfd92`, and `alembic check` found no drift. PostgreSQL 16.16 dumped and restored into an empty database. The restored snapshot matched the source, including one EUR expense worth exactly `9999999999.01`, one category and an empty outbox. |

The local backend and frontend image manifest digests were `sha256:64464d5d5420153872a15a9630d65e47cbdbea8fdbf19f7d8b8ad32190278998` and `sha256:d72c424b410b8138feef16b1b81229a9062cee66011d2ca38ca277ca3e5db466`. GHCR publication and registry digest recording depend on a successful protected `main` run. No deployment was performed.

## Local capacity and recovery

The WSL 2 host exposed four logical CPUs and 7.76 GiB of RAM to Docker. The seeded workload used 5,000 accounts, 20,000 categories and 320,000 transactions. Open-loop throughput met the gate at 80 successful requests/s with 19.17 ms P95. The 320 requests/s spike produced 4,530 controlled 503s and recovered when the rate returned to 20 requests/s. Locust reached 20 concurrent users at a 1-user/s ramp, with 436 successes and 66 ms P95. Faster Locust ramps hit login admission limits. [Detailed results](PERFORMANCE.md) · [Machine-readable results](performance-results.json)

## File inventory

There are 17 added, 70 modified and 5 removed files in the baseline comparison. Added files include the release workflow, three migrations, proxy and outbox code, smoke and backup scripts, verification tests, and operational guides. Existing application, frontend, tooling and test files are listed by path in the change log. Removed files are `backend/README.md` and the four empty files under `tests/unit/test_services/`. [File-by-file changes](CHANGELOG_AI.md)

## Remaining trade-offs

- SMTP acceptance is asynchronous at the mailbox. A worker crash near relay acceptance can result in a duplicate message. SMTP failure and recovery were injected in the integration suite. Live provider deliverability requires deployment verification.
- A Redis outage stops the shared rate limiter and returns a temporary 503. Isolated cache errors can use PostgreSQL. The supported production configuration needs Redis headroom and a trusted TLS edge peer for individual IP limits.
- Older access tokens without a family identifier remain valid until expiry or account-version invalidation. Browsers without Web Locks coordinate only within each tab.
- Permanent account and audit purges are disabled by default. Set an explicit retention policy and cover backup expiry as part of operations. Legacy OAuth data and audit export tasks remain for compatibility.
- A repository license remains an owner decision. Production backup recovery time and sustained throughput require testing on the eventual deployment environment.

## Ratings

| Area | Score | Deduction |
| --- | --- | --- |
| Engineering | 8.5/10 | External delivery and shared dependencies remain operational failure points. |
| Security | 8.5/10 | Legacy session transition, registry publishing, and edge TLS behavior have distinct deployment considerations. |
| Architecture | 8.5/10 | Email uses at-least-once semantics, and one Redis service is shared across several responsibilities. |
| Frontend | 8.5/10 | Cross-engine flows passed. Automated Firefox accessibility coverage is limited by the local crash. |
| Testing | 8.5/10 | Coverage passed the gate and stayed below 90%. The SMTP provider was simulated. |
| DevOps | 8/10 | Local image scanning, smoke and backup restore passed. The protected release workflow still needs its first successful publication. |
| Documentation | 9/10 | Core guides and measured verification are present. License terms remain undecided. |
| Maintainability | 8.5/10 | Compatibility retains legacy unused data structures and task entry points. |
| Portfolio | 9/10 | The repository demonstrates repeatable system checks. Measured results are from a single virtualized host. |
| Production readiness | 8/10 | Deployment-specific TLS, SMTP, registry and retention configuration still need operator verification. |
