# AI change log
Every change made by an AI agent: file, what, why. Newest session first.

## 2026-12-02 · `codex/20261202-final-stabilization` · Production stabilization

Stabilize SpendWise authentication, financial data, delivery and production verification.

| File | What changed | Why |
|---|---|---|
| `Makefile` | Run native Beat with the worker and disable proxy processing and query-bearing access logs in Uvicorn | Keep local email delivery active and credential URLs out of access logs |
| `app/api/deps.py` | Check refresh families and map database connection failures | Reject revoked sessions and preserve credentials during outages |
| `app/api/v1/endpoints/auth.py` | Revoke only the current session and return 401 for missing refresh credentials | Keep other sessions usable and distinguish expiry from transient recovery failures |
| `app/api/v1/endpoints/users.py` | Require password confirmation and rate-limit sensitive profile operations | Protect email changes, password updates and account deletion |
| `app/core/config.py` | Validate HTTPS and proxy settings and add account currency and retention settings | Give production explicit trust and account data defaults |
| `app/core/exceptions.py` | Allow a specific password confirmation error code | Distinguish reauthentication from a lost session |
| `app/core/rate_limit.py` | Bound Redis waits and format unavailable responses | Keep rate-limit outages temporary and fail closed |
| `app/core/redis.py` | Use bounded Redis cache timeouts without retries | Let PostgreSQL handle the cache-only failure path quickly |
| `app/core/security.py` | Add the family identifier to access JWTs | Link access credentials to current-session revocation |
| `app/db/session.py` | Remove the in-memory after-commit callbacks | Give email dispatch durable PostgreSQL state |
| `app/main.py` | Install trusted client middleware and map Redis failures | Constrain proxy identity and return structured temporary errors |
| `app/middleware/proxy.py` | Validate the source and normalized client IP | Prevent direct clients from influencing rate-limit identity |
| `app/middleware/security_headers.py` | Send private no-store headers on account and financial API paths | Keep authenticated responses out of HTTP caches |
| `app/models/__init__.py` | Register the account email model | Expose the queue table to Alembic metadata |
| `app/models/auth.py` | Model persistent delivery messages and lease metadata | Retain account mail when broker delivery fails |
| `app/models/transaction.py` | Remove the duplicate user index declaration | Match the deployed leading-column index |
| `app/models/user.py` | Add the persisted denomination and database check | Protect the interpretation of historical amounts |
| `app/repositories/user.py` | Lock email issuance and atomically update versions with RETURNING | Preserve token state and cache generations during concurrent updates |
| `app/schemas/user.py` | Expose currency and validate account password confirmation | Publish the checked account API contract |
| `app/services/auth.py` | Commit failed-login audits, use outbox records, renew family-linked credentials and disable deleted accounts | Strengthen auditing, account mail and session lifecycles |
| `app/services/category.py` | Serialize category creation against account state | Prevent writes after account closure |
| `app/services/email_outbox.py` | Derive tokens from nonces, claim delivery leases and retry failed submissions | Keep pending mail durable without storing raw tokens |
| `app/services/report.py` | Serialize financial writes through active accounts | Keep cache generations and account state current |
| `app/services/transaction.py` | Omit free-text fields from financial audit payloads | Limit retention of personal transaction text |
| `app/services/user.py` | Assign persisted currency, clear pending reset links on password change and limit audit fields | Protect account state, denomination and audit privacy |
| `app/worker/celery_app.py` | Poll the outbox and stop scheduled report warmup | Recover queued mail without unbounded report fan-out |
| `app/worker/tasks.py` | Drain due mail and add opt-in batched account and audit retention | Bound recurring work and keep deletion policy explicit |
| `alembic/versions/20261202_b9f0e7a234c1_account_email_outbox.py` | Create the indexed delivery table | Upgrade existing databases without altering account data |
| `alembic/versions/20261202_c42a0836cbd1_persist_account_currency.py` | Backfill the account denomination and constrain its format | Preserve existing financial amounts |
| `alembic/versions/20261202_d0a54a2bfd92_category_reference_index.py` | Add the missing index on category references | Support referential updates and eliminate migration drift |
| `docker-compose.yml` | Connect the trusted frontend proxy and enable the development queue poller | Keep local Mailpit delivery and client identity working |
| `docs/api-contract.md` | Document mail outbox and persisted currency behavior | Match the application API |
| `docs/openapi.json` | Regenerate the account API schema | Synchronize published endpoint and model contracts |
| `frontend/README.md` | Document the three Playwright browser projects | Make browser-specific checks reproducible |
| `frontend/Dockerfile` | Remove the build-time currency argument, pin the base digests and patch runtime OpenSSL and libxml2 | Keep the image reusable and close the base image findings |
| `frontend/e2e/spendwise.spec.ts` | Exercise the external theme bootstrap and supported browser checks | Verify responsive, accessible behavior with the production CSP setup |
| `frontend/eslint.config.js` | Lint the theme script with browser globals | Keep the production bootstrap covered by frontend lint |
| `frontend/index.html` | Load the theme script from the same origin | Support the frontend script CSP without changing the glass UI |
| `frontend/nginx.conf` | Overwrite forwarding headers and apply frontend security headers | Constrain ingress identity and protect HTML and API responses |
| `frontend/playwright.config.ts` | Add Chromium, Firefox and WebKit projects | Exercise the core UI across browser engines |
| `frontend/public/theme.js` | Apply the stored theme before the app bundle starts | Preserve theme paint with CSP enabled |
| `frontend/scripts/e2e-backend.mjs` | Disable server-level forwarding trust during E2E | Exercise the same proxy trust boundary as the application |
| `frontend/src/features/dashboard/DashboardPage.tsx` | Pass the account denomination to totals and tables | Keep report amounts correctly labelled |
| `frontend/src/features/profile/ProfilePage.tsx` | Collect a current password for an email change | Preserve sensitive account control in the UI |
| `frontend/src/features/reports/CategoryChart.tsx` | Format totals with the account currency | Keep exact report values correctly labelled |
| `frontend/src/features/transactions/TransactionTable.tsx` | Format amounts with the account currency | Keep historical transaction values correctly labelled |
| `frontend/src/features/transactions/TransactionsPage.tsx` | Read the existing session currency | Render the persisted currency in the transactions table |
| `frontend/src/lib/amount.ts` | Use the supplied persisted code and recognize XXX | Remove mutable build-time currency labelling |
| `frontend/src/lib/api/client.test.ts` | Check recovery across server and network outages | Prevent temporary failures from clearing account state |
| `frontend/src/lib/api/generated.ts` | Regenerate TypeScript contracts | Match account profile and deletion request shapes |
| `frontend/src/lib/api/transport.ts` | Distinguish definitive session loss from failed recovery | Preserve local state on transient failures |
| `frontend/src/test/feature-flows.test.tsx` | Exercise the password-confirmed profile update | Verify the user flow and request body |
| `frontend/src/vite-env.d.ts` | Drop the currency build variable type | Remove the obsolete frontend currency setting |
| `tests/integration/conftest.py` | Remove the old post-commit callback fixture | Match the real transaction boundary |
| `tests/integration/test_api/test_auth.py` | Check audit durability, family logout, currency and broker-independent mail | Cover reproduced authentication and denomination defects |
| `tests/integration/test_api/test_persistence.py` | Exercise token and finance races and database unavailability | Verify real PostgreSQL behavior under concurrency |
| `tests/integration/test_api/test_rate_limits.py` | Check proxy trust and Redis outage responses | Verify client identity and failure mode |
| `tests/integration/test_api/test_users.py` | Exercise reauthentication and account lifecycle changes | Protect sensitive requests with integration coverage |
| `tests/integration/test_email_outbox.py` | Check stale, failed and retried delivery records in PostgreSQL | Verify durable email lifecycle across SMTP failure |
| `tests/unit/test_auth_service.py` | Assert family revocation and queued mail state | Cover the new service contracts |
| `tests/unit/test_deps.py` | Mock the domain error for invalid JWTs | Keep unexpected infrastructure errors visible |
| `tests/unit/test_security_headers.py` | Assert private cache headers across API resource groups | Prevent authenticated HTTP caching regressions |
| `tests/unit/test_services/__init__.py` | Remove the empty duplicate package marker | Keep existing tests in the main unit test directory |
| `tests/unit/test_services/test_category_service.py` | Remove a zero-byte placeholder | Keep category verification in the actual unit suite |
| `tests/unit/test_services/test_transaction_service.py` | Remove a zero-byte placeholder | Keep transaction verification in the actual unit suite |
| `tests/unit/test_services/test_user_service.py` | Remove a zero-byte placeholder | Keep user verification in the actual unit suite |
| `tests/unit/test_user_service.py` | Populate the persisted currency in profile fixtures | Keep tests representative of committed user records |
| `docs/CHANGELOG_AI.md` | Record stabilization changes and references | Keep an auditable file-level history |
| `.github/workflows/ci.yml` | Pin actions and make the backend verification reusable | Run the same gate on the source revision being released |
| `.github/workflows/frontend.yml` | Pin actions, make the workflow reusable and check three browser engines | Keep exact-commit frontend verification in the release gate |
| `.github/workflows/release.yml` | Build, scan, smoke-test and publish immutable image tags and digests | Gate production artifacts on matching backend and frontend results |
| `README.md` | Merge the backend guide and summarize architecture, deployment and measured results | Make the root guide the project entry point |
| `backend/README.md` | Remove the consolidated backend guide | Avoid duplicate local and production instructions |
| `docker/Dockerfile` | Use a digest-pinned Python 3.12 Alpine base and update its runtime OS packages | Close inherited Debian findings while preserving the locked Python runtime |
| `docker/Dockerfile.dev` | Disable Uvicorn access logs and automatic forwarded headers | Keep native verification query tokens out of logs |
| `docker-compose.prod.yml` | Consume explicit image references and configure proxy trust, worker readiness and retention | Run independently built artifacts with production settings |
| `docker-compose.release-smoke.yml` | Define disposable PostgreSQL and Redis for image verification | Check the runtime images without connecting to production services |
| `docs/ARCHITECTURE.md` | Record the threat model and operational decisions | Make risks and compatibility trade-offs reviewable |
| `docs/DEPLOYMENT.md` | Document registry deployment, TLS trust, monitoring and rollback | Make the production path and migration expectations reproducible |
| `docs/DEPENDENCY_CHANGES.md` | Log approved production image and OS package changes | Record versions and reasons without changing application dependency locks |
| `docs/RESTORE.md` | Document encrypted backup handling, retention and disposable verification | Give operators a recovery procedure and explicit deletion policy |
| `scripts/postgres_backup.sh` | Dump and restore through PostgreSQL client tools | Automate validated archives and transactional restore |
| `scripts/restore_drill.sh` | Migrate a previous schema and compare a restored fixture | Verify data and denomination preservation |
| `scripts/smoke_production.sh` | Exercise image startup, user isolation, headers, reporting and rate limiting | Verify the production stack in a disposable environment |
| `docker-compose.capacity.yml` | Set explicit PostgreSQL and Redis resource limits | Keep synthetic capacity testing bounded and comparable |
| `scripts/capacity_observability.py` | Record peak API pool checkout counts | Separate connection pressure from observed latency |
| `scripts/run_capacity_test.py` | Measure cold and repeated reports, latency percentiles, successful throughput and resource usage across one running stack | Quantify steady load, shedding and recovery |
| `tests/load/locustfile.py` | Use verified seeded identities, exact synthetic amounts, stable routes and strict success status checks | Produce meaningful Locust request and error totals |
| `tests/unit/test_run_capacity_test.py` | Cover latency and container memory parsing | Protect reproducibility of the capacity report |
| `docs/PERFORMANCE.md` | Record the isolated workload results, metrics and commands | Document local operating limits and recovery from measured evidence |
| `docs/performance-results.json` | Save structured measurements for the recorded phases | Make the results reviewable without retaining raw logs |
| `docs/FINAL_VERIFICATION.md` | Record the revisions, checks, findings, file inventory and engineering ratings | Make verification and limits visible to reviewers |

Version-sensitive references include [PostgreSQL locking](https://www.postgresql.org/docs/16/sql-select.html), [transaction isolation](https://www.postgresql.org/docs/16/transaction-iso.html), [Celery periodic work](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html), [Nginx header inheritance](https://nginx.org/en/docs/http/ngx_http_headers_module.html), [Playwright Docker](https://playwright.dev/docs/docker), [GitHub reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows), and [GHCR publishing](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images).

## 2026-12-02 — `codex/20261202-final-glass` · Transparent UI and external SMTP

Add a public landing page, simplify account screens, and honor the Docker SMTP settings used for real mail.

| File | What changed | Why |
|---|---|---|
| `.env.example` | Document optional root SMTP variables | Make relay setup discoverable |
| `README.md` | Document features, demo access, setup, screenshots, and measured results | Give users a single entry point |
| `backend/README.md` | Add runtime, mail, test, and deployment instructions | Document backend setup where developers can find it |
| `frontend/README.md` | Document the frontend routes and workflows | Explain local development and isolated browser tests |
| `app/core/config.py` | Configure the sender name and automatic development STARTTLS | Support the relay values entered in the root environment file |
| `app/worker/tasks.py` | Use implicit TLS on port 465 and format the sender header | Support provider endpoints and sender names |
| `docker-compose.yml` | Map root SMTP variables into the API and worker | Use external SMTP when configured, with Mailpit as the development default |
| `docker-compose.prod.yml` | Forward the optional sender display name | Make the setting available in production |
| `docs/DEPENDENCY_CHANGES.md` | Log the approved removal and trim historical audit output | Keep the dependency decisions easy to find |
| `docs/api-contract.md` | Link the SMTP guide and remove the historical verification matrix | Keep the runtime contract current |
| `docs/screenshots/frontend/landing.png` | Capture the public landing page | Show the new entry screen |
| `docs/screenshots/frontend/categories.png` | Refresh the categories capture | Show the transparent table layout |
| `docs/screenshots/frontend/dashboard-dark.png` | Refresh the dark dashboard capture | Show the current desktop theme |
| `docs/screenshots/frontend/dashboard-light.png` | Refresh the light dashboard capture | Show the current desktop theme |
| `docs/screenshots/frontend/sign-in.png` | Refresh the sign-in capture | Show the auth page without the navbar |
| `docs/screenshots/frontend/transactions-mobile.png` | Refresh the mobile transactions capture | Show the workspace controls at phone width |
| `frontend/e2e/spendwise.spec.ts` | Cover the landing page, guest layout, and sign-out placement | Catch navigation and transparency regressions |
| `frontend/playwright.config.ts` | Use the selected isolated test port | Avoid conflicts with Docker on port 3000 |
| `frontend/package-lock.json` | Resolve `cross-spawn` to the approved 7.1.0 release | Address the advisory reported by hosted CI |
| `frontend/scripts/e2e-backend.mjs` | Allocate a free frontend port | Run the browser suite while the demo remains online |
| `frontend/src/app/LandingPage.tsx` | Compose a feature overview and example summary using the existing Button and icons | Introduce the app before sign-in |
| `frontend/src/app/Layouts.tsx` | Move icon-only sign-out beside theme controls and simplify guest layout | Give account actions a consistent location |
| `frontend/src/app/router.tsx` | Route the landing page at `/` and the dashboard at `/overview` | Make the home page public |
| `frontend/src/components/ui/chart.tsx` | Apply the shared glass treatment to the tooltip | Match the app surfaces |
| `frontend/src/components/ui/dialog.tsx` | Replace the tinted overlay with blur | Match the transparent theme |
| `frontend/src/components/ui/input.tsx` | Remove dark input fill | Keep both themes transparent |
| `frontend/src/components/ui/sheet.tsx` | Replace the tinted overlay with blur | Match the transparent theme |
| `frontend/src/components/ui/sonner.tsx` | Make toast backgrounds transparent | Match the shared glass surfaces |
| `frontend/src/components/ui/table.tsx` | Use a border accent to indicate row states | Keep table rows clear of fill colors |
| `frontend/src/features/auth/AuthPages.tsx` | Redirect successful authentication to `/overview` | Open the signed-in dashboard |
| `frontend/src/styles.css` | Apply clear blur, semantic borders, hidden scrollbar chrome, and responsive landing and auth layouts | Preserve scrolling and visible focus with transparent surfaces |
| `pyproject.toml` | Remove the unused `python-multipart` declaration | The API accepts JSON |
| `tests/unit/test_worker_tasks.py` | Assert SMTP transport, authentication, and sender header | Verify provider configuration without sending live mail |
| `uv.lock` | Remove the unused parser without changing retained versions | Keep installs reproducible |
| `docs/CHANGELOG_AI.md` | Record the session and verification references | Preserve the change history |

SMTP configuration references. [Docker Compose interpolation](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/) · [Python SMTP client](https://docs.python.org/3/library/smtplib.html)

## 2026-11-24 — `codex/20261124-glass-and-verification` · Icy-blue finish

Apply the requested blue glass palette and clarify the settings needed for external SMTP delivery.

| File | What changed | Why |
|---|---|---|
| `frontend/src/styles.css` | Switch light and dark surfaces, navigation accents, and glass artwork to blue and violet | Apply the requested palette while preserving semantic feedback colors |
| `frontend/index.html` | Update the critical first-paint colors | Match the loaded theme while JavaScript starts |
| `frontend/e2e/spendwise.spec.ts` | Assert the new dark first-paint color | Keep the startup flash regression current |
| `frontend/src/features/categories/CategoriesPage.tsx` | Use a blue default swatch | Match the category editor to the app palette |
| `README.md` | Add a copyable SMTP template, sender and sandbox requirements, and production origin setup | Explain how to send real email and open verification links |
| `docs/screenshots/frontend/sign-in.png` | Recapture the sign-in artwork | Show the requested palette |
| `docs/screenshots/frontend/categories.png` | Recapture the category table | Show the requested palette |
| `docs/screenshots/frontend/dashboard-light.png` | Recapture the light dashboard | Keep the README preview current |
| `docs/screenshots/frontend/dashboard-dark.png` | Recapture the dark dashboard | Keep the README preview current |
| `docs/screenshots/frontend/transactions-mobile.png` | Recapture mobile transactions | Show the blue theme at phone width |
| `docs/CHANGELOG_AI.md` | Record the follow-up changes | Track the session |

The Docker runtime was checked without printing SMTP settings. It still uses Mailpit, with external host and credentials unset. [Amazon SES SMTP credentials](https://docs.aws.amazon.com/ses/latest/dg/smtp-credentials.html) · [Amazon SES sandbox requirements](https://docs.aws.amazon.com/ses/latest/dg/request-production-access.html)

`make check` passed with 184 tests and 88.18% coverage after retrying a PyPI timeout. `make frontend-check` passed with 29 tests, and both Chromium tests passed against the rebuilt Docker frontend.

## 2026-11-24 — `codex/20261124-glass-and-verification`

Refresh the SpendWise interface, make verification delivery observable, and run the development app in Docker.

| File | What changed | Why |
|---|---|---|
| `Makefile` | Include the frontend in Docker startup and teardown, and seed through the API container | Run the application and seed without a host Python service |
| `docker-compose.yml` | Add nginx frontend, API readiness, and Mailpit with configurable SMTP settings | Serve the app on one origin and make local email testable |
| `app/api/v1/endpoints/auth.py` | Report SMTP acceptance or a service error on verification resend | Give the user a result for explicit delivery attempts |
| `app/services/auth.py` | Commit verification tokens before mailing and surface relay errors | Make the link usable when sent and avoid the previous false success |
| `app/core/logging.py` | Suppress raw Uvicorn access URLs in development | Keep verification link tokens out of access logs |
| `tests/integration/test_api/test_auth.py` | Cover accepted mail, absent SMTP, and a failed relay | Verify the real response contract and SMTP call |
| `tests/unit/test_logging.py` | Assert development skips the raw access log | Catch accidental exposure of verification links |
| `frontend/index.html` | Apply the saved theme and show a loading shell before React mounts | Close the gap that showed a white page |
| `frontend/src/app/Layouts.tsx` | Use a consistent route-loading state | Keep the app shell visible during navigation and session loading |
| `frontend/src/components/fields.tsx` | Add semantic messages and reusable password reveal controls | Share accessible form feedback across screens |
| `frontend/src/components/ui/sonner.tsx` | Use semantic colors for toast variants | Distinguish success, warning, and error feedback |
| `frontend/src/features/auth/AuthPages.tsx` | Add animated glass artwork and browser-compatible login and registration hints | Improve sign-in and support password managers |
| `frontend/src/features/auth/VerificationNotice.tsx` | Present an explicit send action and its success or failure | Make email delivery state visible |
| `frontend/src/features/categories/CategoriesPage.tsx` | Add a searchable table, native color picker, upload and preview | Manage categories in one accessible view |
| `frontend/src/features/categories/categoryIcon.ts` | Convert raster uploads into compact monochrome category icons | Reuse the existing server field without a schema change |
| `frontend/src/features/dashboard/DashboardPage.tsx` | Remove the personalized ledger label | Keep the heading focused on the report |
| `frontend/src/features/profile/ProfilePage.tsx` | Reuse password reveal controls | Make password changes easier to review before submission |
| `frontend/src/features/transactions/TransactionTable.tsx` | Group category and date under each description on small screens | Keep amounts and row actions in the mobile viewport |
| `frontend/src/lib/api/transport.ts` | Preserve the service-unavailable detail separately from overload | Show a meaningful email failure |
| `frontend/src/styles.css` | Retheme the navigation, glass surfaces, forms, and animation. Remove the wait cursor from disabled buttons | Improve visual depth, theme consistency, and interaction feedback |
| `frontend/scripts/check-contrast.mjs` | Include warning colors in the contrast budget | Verify semantic warnings in both themes |
| `frontend/src/test/feature-flows.test.tsx` | Test password hints and reveal, verification errors, and category filters and controls | Protect the user-visible changes |
| `frontend/e2e/spendwise.spec.ts` | Exercise the new browser flows and capture screenshots | Validate real interactions and document the interface |
| `frontend/playwright.config.ts` | Permit a running Docker stack as the browser target | Run browser tests without starting a host app service |
| `docs/openapi.json` | Regenerate the API specification for verification errors | Keep the checked-in contract current |
| `frontend/src/lib/api/generated.ts` | Regenerate the TypeScript API types | Match the verification response contract |
| `README.md` | Replace the report-heavy landing page with screenshots, Docker quickstart, and SMTP instructions | Help readers try the app and understand local mail |
| `docs/api-contract.md` | Describe SMTP acceptance and verification failures | Explain the active API behavior |
| `docs/screenshots/frontend/sign-in.png` | Capture the glass sign-in panel | Show the entry screen |
| `docs/screenshots/frontend/categories.png` | Capture the category table | Show the new search and layout |
| `docs/screenshots/frontend/dashboard-light.png` | Recapture the overview in light mode | Show the current dashboard theme |
| `docs/screenshots/frontend/dashboard-dark.png` | Recapture the overview in dark mode | Show the current dashboard theme |
| `docs/screenshots/frontend/transactions-mobile.png` | Capture the compact mobile transaction layout | Show amounts and actions fitting a phone viewport |
| `docs/DEPENDENCY_CHANGES.md` | Remove the link to the retired frontend plan | Keep the dependency history readable |
| `docs/AUDIT.md` | Remove the historical audit | Keep current setup and maintenance information in the repository |
| `docs/capacity.md` | Remove the historical benchmark report | Reduce documentation clutter |
| `docs/plans/2026-11-23-frontend.md` | Remove the completed frontend plan | Reduce documentation clutter |
| `docs/plans/2026-11-23-overload.md` | Remove the completed overload plan | Reduce documentation clutter |
| `docs/CHANGELOG_AI.md` | Record the scope and implementation references | Track the session |

The visual treatment uses layered, tinted CSS glass with solid fallbacks for reduced transparency. The bespoke auth artwork uses CSS and the existing logo. Categories reuse the shadcn table and native file and color inputs, with a small custom encoder for the existing icon field. [Apple materials](https://developer.apple.com/design/human-interface-guidelines/materials) · [Browser sign-in form guidance](https://web.dev/articles/sign-in-form-best-practices) · [GitHub README guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)

Docker smoke checks passed, and Mailpit accepted both a registration message and an explicit resend. Following the verification link marked the synthetic account verified. `make check` passed with 184 tests and 88.18% coverage. `make frontend-check` passed with 29 tests, and the two Chromium tests passed against the built Docker frontend.

## 2026-11-24 — `codex/20261124-final-polish`

Cover transaction and report cache regressions, remove dormant OAuth and unused dependencies, and document recovery and remaining limits.

| File | What changed | Why |
|---|---|---|
| `tests/integration/test_api/test_transactions.py` | Assert HTTP 409 for mismatched category type on create and on updates to either field | Exercise the shared type guard through both API write paths |
| `tests/integration/test_api/test_reports.py` | Prime Redis and verify new monthly cache keys and category breakdowns after rename and reassignment | Catch either missing invalidation while preserving monthly totals |
| `app/api/v1/endpoints/auth.py` | Remove Google sign-in and callback routes | Retire the dormant provider flow |
| `app/core/auth.py` | Delete Authlib provider registration | Remove the OAuth client |
| `app/core/config.py` | Remove Google settings | Remove retired provider configuration |
| `app/services/auth.py` | Remove provider sign-in and linking logic | Keep the supported account flows |
| `app/repositories/auth.py` | Remove provider lookup and insert methods | Remove unused persistence operations |
| `tests/integration/test_api/test_auth.py` | Remove tests for the retired routes | Keep API tests aligned with supported routes |
| `tests/unit/test_auth_service.py` | Remove tests for the retired provider service | Keep service tests aligned with supported methods |
| `app/core/cache.py` | Remove the unused profile cache key builder | Drop the remaining fastapi-cache2 reference |
| `tests/unit/test_cache.py` | Remove the deleted helper's unit test | Keep coverage for the active Redis cache |
| `pyproject.toml` | Remove seven direct dependencies and Flower's Mypy override | Trim unused runtime and development dependencies |
| `uv.lock` | Prune removed packages and their unreachable dependencies | Preserve all retained versions |
| `docs/DEPENDENCY_CHANGES.md` | Record removed versions and reasons | Document the approved dependency changes |
| `docs/api-contract.md` | Remove the retired Google flow reference | Keep the live API guide current |
| `docs/openapi.json` | Regenerate the API schema without the Google routes | Publish the current contract |
| `frontend/src/lib/api/generated.ts` | Regenerate OpenAPI types | Keep the client aligned with the API |
| `README.md` | Put features and screenshots first, refresh test metrics, and list remaining audit findings | Present current capabilities and limits |
| `docs/RESTORE.md` | Record format, commands, and output from a disposable PostgreSQL 16 restore | Make the manual recovery procedure repeatable |
| `docs/CHANGELOG_AI.md` | Record the final polish changes and verification | Track the changes for this session |

All four new cases passed with the existing rules. In a temporary copy, removing the transaction type guard failed all three transaction cases. Removing either category cache bump independently failed the report case.

The registry metadata request timed out during resolution. The removal-only lockfile was pruned from the existing graph, checked with `uv lock --check --offline`, and compared against the previous package versions. `make openapi` and `npm --prefix frontend run api:generate` regenerated the API contract. [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/) · [openapi-typescript CLI](https://openapi-ts.dev/cli)

The disposable restore passed with PostgreSQL 16.16. The source and restore matched on the Alembic revision and all six application table counts. [PostgreSQL 16 pg_dump](https://www.postgresql.org/docs/16/app-pgdump.html) · [PostgreSQL 16 pg_restore](https://www.postgresql.org/docs/16/app-pgrestore.html)

## 2026-11-23 — `codex/20261123-frontend`

Step 0 · Discover and document the API contract for the SpendWise frontend.

| File | What changed | Why |
|---|---|---|
| `Makefile` | Added `make openapi` to call `app.openapi()` with isolated placeholder settings and write sorted JSON | Export a repeatable schema without starting services or reading project environment files |
| `docs/openapi.json` | Recorded the canonical OpenAPI 3.1 export | Provide the input for future client generation |
| `docs/api-contract.md` | Documented browser auth, data shapes, runtime errors, and screen coverage with the verified proxy and email behavior | Give the frontend runtime details missing from the generated schema |
| `docs/CHANGELOG_AI.md` | Recorded the contract discovery changes | Track the files and reasons for this session |

The export uses the FastAPI schema method and runs with uv environment sync disabled. The production origin note follows the pinned Granian 2.7.5 runtime probe and Granian's documented proxy behavior. Docker Compose was run with its default environment-file loading disabled. [FastAPI schema generation](https://fastapi.tiangolo.com/how-to/extending-openapi/) · [uv CLI options](https://docs.astral.sh/uv/reference/cli/#uv-run--no-sync) · [Granian proxy handling](https://github.com/emmett-framework/granian/blob/master/README.md#proxies-and-forwarded-headers) · [Compose environment-file handling](https://docs.docker.com/compose/how-tos/environment-variables/envvars/#compose_disable_env_file)

### Step 1 · Research and origin allowlist regression

| File | What changed | Why |
|---|---|---|
| `tests/integration/test_api/test_persistence.py` | Tested an allowed HTTPS origin and a foreign HTTPS origin with a configured cookie origin allowlist | Verify the approved production configuration accepts only the expected origin in this deployment case |
| `docs/api-contract.md` | Documented deploy-time origin configuration, nginx Host forwarding, the Granian wrapper alternative, and the two follow-ups | Record the deployment decision and preserve deferred work |
| `docs/CHANGELOG_AI.md` | Recorded the regression test and documentation updates | Track Step 1 changes |

Forwarded-header behavior was checked against the installed Granian 2.7.5 wrapper and the upstream docs. [Granian proxy handling](https://github.com/emmett-framework/granian/blob/master/README.md#proxies-and-forwarded-headers) · [nginx proxy headers](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_set_header)

### Step 2 · Design brief

| File | What changed | Why |
|---|---|---|
| `frontend/design-preview.html` | Added a standalone dashboard, form and toast sample with three OKLCH palettes, two themes, embedded Fontsource preview subsets and three SVG marks | Compare the visual directions, typography, and icon choices offline before scaffolding |
| `frontend/check-palette-contrast.mjs` | Added dependency-free contrast measurements for five roles on both surfaces in each theme | Verify the actual preview tokens against WCAG AA and reject out-of-sRGB values |
| `docs/CHANGELOG_AI.md` | Recorded the design deliverables and compatibility checks | Track Step 2 changes and sources |

Contrast uses CSS Color 4 conversion and WCAG 2.2 thresholds. The preview uses an opaque glass fallback and embeds SIL Open Font License subsets. Application font packages await Step 3 approval. A disposable plain SMTP listener on port 1025 accepted the existing worker's verification email with `SMTP_STARTTLS=false` and an empty `SMTP_USERNAME`. Mailpit and backend configuration work are deferred to integration. [CSS Color 4](https://www.w3.org/TR/css-color-4/#color-conversion-code) · [WCAG text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [WCAG non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) · [Reduced transparency](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-transparency) · [Fontsource](https://fontsource.org/docs/getting-started/cdn) · [Mailpit SMTP](https://mailpit.axllent.org/docs/configuration/smtp/)

### Step 3 · Dependency proposal and design selection

| File | What changed | Why |
|---|---|---|
| `docs/DEPENDENCY_CHANGES.md` | Proposed one pinned approval batch for the app, generator, tests, and integration images | Make every new direct dependency and version explicit before installing |
| `docs/CHANGELOG_AI.md` | Recorded the selected design and its acceptance conditions | Preserve the design decisions through planning and implementation |

The user chose Harbor Ink, Barlow Condensed with Instrument Sans, and the Ledger mark. The app must show visibly translucent, blurred CSS glass on the nav, sheets, modals, and toasts. Include opaque fallback rules and verify the appearance in the browser in both themes. Tables and charts use solid surfaces. Remove the standalone preview and its preview-only checker after those design checks have an app-level replacement.

### Step 4 · Implementation plan and registry verification

| File | What changed | Why |
|---|---|---|
| `docs/plans/2026-11-23-frontend.md` | Added the architecture, endpoint matrix, ordered tasks, testing gates, and exact-pin verification | Establish the implementation and approval gates before scaffolding |
| `docs/DEPENDENCY_CHANGES.md` | Marked the baseline conditionally approved and linked the transitive advisory proposal | Preserve the approval status without changing the direct pins |
| `docs/CHANGELOG_AI.md` | Recorded Step 4 planning and verification | Track changes for the session |

Resolved the proposed npm graph in memory, compared it with the public advisory feed, and verified a scoped minimatch override as a proposal only. No package or image was installed. [npm audit](https://docs.npmjs.com/cli/v10/commands/npm-audit/#bulk-advisory-endpoint) · [minimatch advisory](https://github.com/advisories/GHSA-g3hv-75wg-m249)

### Step 5 · Foundation

| File | What changed | Why |
|---|---|---|
| `docs/DEPENDENCY_CHANGES.md` | Recorded the approved npm graph and scoped override | Keep package approval and verification traceable |
| `frontend/.gitignore` | Ignored generated output and local settings | Keep builds and developer values out of Git |
| `frontend/package.json` | Pinned the approved packages and commands | Provide a reproducible frontend toolchain |
| `frontend/package-lock.json` | Locked the audited npm graph | Install the same dependencies in CI and Docker |
| `frontend/index.html` | Added the SPA entry and referrer policy | Mount the browser app without forwarding link tokens |
| `frontend/vite.config.ts` | Configured Vite and Vitest with a strict same-origin proxy | Run and test the SPA on the required port |
| `frontend/eslint.config.js` | Configured React and strict TypeScript linting | Catch frontend mistakes with zero warnings |
| `frontend/tsconfig.json` | Added the Vite project references | Build both TypeScript configurations |
| `frontend/tsconfig.app.json` | Enabled strict browser and test typing | Check application code before bundling |
| `frontend/tsconfig.node.json` | Enabled strict tooling and browser runner typing | Check configuration and E2E code |
| `frontend/public/favicon.svg` | Added the Ledger browser icon | Apply the approved brand |
| `frontend/public/ledger.svg` | Added the Ledger mark | Apply the approved brand |
| `frontend/src/app/Brand.tsx` | Added the linked wordmark | Provide an accessible home link |
| `frontend/src/app/foundation.test.tsx` | Tested the brand and strict proxy settings | Keep the scaffold behavior verifiable |
| `frontend/src/main.tsx` | Mounted the React root | Boot the SPA in strict mode |
| `frontend/src/test/setup.ts` | Configured DOM assertions and cleanup | Isolate rendering tests |
| `docs/CHANGELOG_AI.md` | Recorded this implementation milestone | Track files and reasons |

### Step 5 · Application features

| File | What changed | Why |
|---|---|---|
| `frontend/components.json` | Configured the selected shadcn registry and component paths | Keep local component source consistent |
| `frontend/src/app/Layouts.tsx` | Added guest and protected layouts, theme and logout | Share accessible navigation and session guards |
| `frontend/src/app/query.ts` | Created the shared query cache and account cleanup | Keep server state centralized |
| `frontend/src/app/router.tsx` | Added lazy routes and page recovery | Keep page bundles isolated |
| `frontend/src/components/fields.tsx` | Added shared accessible form controls | Keep form structure and messages consistent |
| `frontend/src/components/ui/button.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/components/ui/chart.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/components/ui/check-icon.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/components/ui/dialog.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/components/ui/input.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/components/ui/loader-icon.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/components/ui/sheet.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/components/ui/sonner.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/components/ui/table.tsx` | Integrated the approved component source or adapter | Reuse maintained interaction and rendering primitives |
| `frontend/src/features/auth/AuthPages.tsx` | Added the auth feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/auth/VerificationNotice.tsx` | Added the auth feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/auth/schema.ts` | Added the auth feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/auth/session.ts` | Added the auth feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/categories/CategoriesPage.tsx` | Added the categories feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/categories/categories.test.ts` | Added targeted behavior assertions | Catch regressions in API, filter and amount handling |
| `frontend/src/features/categories/queries.ts` | Added the categories feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/dashboard/DashboardPage.tsx` | Added the dashboard feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/profile/ProfilePage.tsx` | Added the profile feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/reports/CategoryChart.tsx` | Added the reports feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/reports/queries.ts` | Added the reports feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/transactions/TransactionEditor.tsx` | Added the transactions feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/transactions/TransactionTable.tsx` | Added the transactions feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/transactions/TransactionsPage.tsx` | Added the transactions feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/features/transactions/filters.test.ts` | Added targeted behavior assertions | Catch regressions in API, filter and amount handling |
| `frontend/src/features/transactions/filters.ts` | Added the transactions feature module | Implement the corresponding API interactions and screen states |
| `frontend/src/lib/amount.test.ts` | Added targeted behavior assertions | Catch regressions in API, filter and amount handling |
| `frontend/src/lib/amount.ts` | Validated, compared and formatted exact decimal strings | Preserve financial precision |
| `frontend/src/lib/api/client.test.ts` | Added targeted behavior assertions | Catch regressions in API, filter and amount handling |
| `frontend/src/lib/api/client.ts` | Connected the typed client to cookie transport and status feedback | Share one request policy |
| `frontend/src/lib/api/generated.ts` | Generated API paths and schemas | Keep browser request typing tied to the API export |
| `frontend/src/lib/api/transport.ts` | Implemented runtime error parsing, bounded retries and locked cookie refresh | Preserve session and mutation safety |
| `frontend/src/lib/dates.ts` | Handled date-only values and month ranges | Keep report periods consistent |
| `frontend/src/lib/forms.ts` | Mapped runtime form issues to inputs | Show server validation at the relevant control |
| `frontend/src/main.tsx` | Mounted providers and the lazy router | Start the full SpendWise SPA |
| `frontend/src/styles.css` | Applied Harbor Ink, self-hosted fonts, glass and responsive styles | Deliver the approved accessible design |
| `frontend/src/test/feature-flows.test.tsx` | Tested auth errors, category and transaction CRUD, reports and profile | Cover feature behavior against mock HTTP responses |
| `frontend/src/vite-env.d.ts` | Typed optional currency settings | Validate the public frontend configuration |
| `docs/CHANGELOG_AI.md` | Recorded the application files | Track this milestone |

The shadcn button keeps its Radix Slot contract with CSS variants because the current source imports an unapproved variant helper. The two AnimateIcons adapters use typed callbacks and reduced-motion support. Other primitives are copied from the verified shadcn registry.

### Steps 6–7 · Integration and quality

| File | What changed | Why |
|---|---|---|
| `.env.example` | Documented the optional public currency flag | Make currency formatting discoverable |
| `.github/workflows/ci.yml` | Excluded the new frontend-only hook from the existing backend job | Keep backend checks intact and avoid duplicating the path-filtered frontend job |
| `.github/workflows/frontend.yml` | Added path-filtered build, tests, generation, audit and browser checks | Verify UI changes without changing the backend job |
| `.pre-commit-config.yaml` | Registered the frontend gate for changes under frontend | Run the UI checks with standard commit hooks |
| `Makefile` | Added frontend commands and included the frontend in production startup | Match the repository’s existing entry points |
| `README.md` | Documented local use, checks, deployment and screenshots | Make the frontend operable and reviewable |
| `docker-compose.prod.yml` | Added the nginx frontend service | Serve the production UI alongside the existing API |
| `docker-compose.mailpit.yml` | Added an optional loopback-only Mailpit profile | Inspect development emails without starting it by default |
| `docs/screenshots/frontend/dashboard-dark.png` | Captured the real dark dashboard | Show the approved dark design |
| `docs/screenshots/frontend/dashboard-light.png` | Captured the real light dashboard | Show the approved light design |
| `docs/screenshots/frontend/transactions-mobile.png` | Captured the real mobile transaction page | Show the responsive layout |
| `frontend/.dockerignore` | Limited the Docker build inputs | Keep local settings and artifacts outside the build context |
| `frontend/AGENTS.md` | Filled in the frontend commands | Preserve local contributor instructions |
| `frontend/Dockerfile` | Added a pinned multi-stage non-root image | Build static assets and serve them with nginx |
| `frontend/check-palette-contrast.mjs` | Removed the preview-only checker | Replace it with app-level contrast verification |
| `frontend/design-preview.html` | Removed the approved temporary design preview | Use the implementation and screenshots for review |
| `frontend/e2e/spendwise.spec.ts` | Added the real browser flow, axe and media checks | Verify login, expense creation, reporting and glass fallbacks |
| `frontend/eslint.config.js` | Applied JavaScript rules to integration scripts | Check the full frontend toolchain |
| `frontend/nginx.conf` | Added health, SPA fallback, asset caching and same-origin proxy rules | Preserve the public Host and real API responses |
| `frontend/package.json` | Registered browser and bundle/contrast scripts | Provide repeatable quality commands |
| `frontend/playwright.config.ts` | Configured the Chromium flow and strict server lifecycle | Run the browser against the isolated API and Vite |
| `frontend/scripts/check-bundle.mjs` | Enforced gzip budgets from the build manifest | Keep chart code lazy and entry sizes bounded |
| `frontend/scripts/check-contrast.mjs` | Measured the actual Harbor Ink tokens | Keep WCAG contrast checks after deleting the preview |
| `frontend/scripts/e2e-backend.mjs` | Managed test database, API, browser and cleanup | Run integration without real dotenv files or development databases |
| `frontend/src/lib/api/client.test.ts` | Added the staggered 401 test | Ensure a late response does not trigger another rotation |
| `frontend/src/test/feature-flows.test.tsx` | Covered additional account flows | Verify password validation, reset, verification, logout and password change |
| `frontend/tsconfig.node.json` | Typed DOM callbacks in Playwright | Keep strict typing for browser assertions |
| `frontend/vite.config.ts` | Enabled an explicit disposable E2E upstream | Test the real API while keeping the normal proxy fixed |
| `docs/CHANGELOG_AI.md` | Recorded integration and quality validation | Track files and reasons |

Verified the production nginx proxy with an isolated HTTPS ingress and the real API, including exact-origin rejection and Secure HttpOnly cookie rotation. Verified verification and reset delivery through the optional Mailpit profile. The browser flow exercises axe and CSS transparency fallbacks. [Playwright CI](https://playwright.dev/docs/ci) · [Node setup](https://github.com/actions/setup-node/blob/v6/README.md) · [Compose teardown](https://docs.docker.com/reference/cli/docker/compose/down/)

### Step 7 · Production image audit follow-up

| File | What changed | Why |
|---|---|---|
| `docs/DEPENDENCY_CHANGES.md` | Recorded the nginx OS advisory findings and approval-gated package changes | Keep the image release blocker separate from the passing npm audit |
| `README.md` | Linked the production release blocker | Surface the required remediation before deployment |
| `docs/CHANGELOG_AI.md` | Recorded the follow-up | Track the release decision |

### Step 7 · Visual verification follow-up

| File | What changed | Why |
|---|---|---|
| `frontend/src/styles.css` | Placed the theme toggle next to the wordmark at mobile widths | Reduce the height of sticky navigation |
| `frontend/src/features/reports/CategoryChart.tsx` | Applied the theme’s muted text color to chart labels | Improve dark-mode label contrast |
| `frontend/src/components/ui/sonner.tsx` | Enabled toast dismissal | Keep feedback from covering mobile controls |
| `frontend/e2e/spendwise.spec.ts` | Checked mobile nav height and dismissed the toast before the mobile screenshot | Keep the compact layout covered |
| `docs/screenshots/frontend/dashboard-dark.png` | Refreshed the browser screenshot | Show the final chart contrast |
| `docs/screenshots/frontend/dashboard-light.png` | Refreshed the browser screenshot | Show the final UI |
| `docs/screenshots/frontend/transactions-mobile.png` | Refreshed the browser screenshot | Show the more compact navigation |
| `docs/CHANGELOG_AI.md` | Recorded the screenshot review fixes | Track this visual follow-up |

### PR #7 · Dark-mode table contrast

| File | What changed | Why |
|---|---|---|
| `frontend/src/components/ui/table.tsx` | Limited table-row transitions to the background color | Keep text legible throughout a theme switch |
| `frontend/e2e/spendwise.spec.ts` | Checked the transaction row transition before the dark-mode axe scan | Catch a foreground transition even if the scan runs after it finishes |
| `docs/CHANGELOG_AI.md` | Recorded the contrast fix and regression coverage | Track the CI follow-up |

### PR #7 · Dashboard viewport overflow

| File | What changed | Why |
|---|---|---|
| `frontend/src/features/reports/CategoryChart.tsx` | Clipped horizontal overflow within the chart | Keep the old SVG width from expanding the page while Recharts measures a narrower viewport |
| `frontend/e2e/spendwise.spec.ts` | Asserted chart clipping alongside the existing mobile layout check | Catch the resize regression even when the browser measures the new width quickly |
| `docs/CHANGELOG_AI.md` | Recorded the chart containment fix and regression coverage | Track the second CI follow-up |

## 2026-11-23 — `codex/20261123-overload-and-readme`

Measure API capacity, add overload protection, and update the README. Prepare a Make-only local setup for the API and monitoring.

| File | What changed | Why |
|---|---|---|
| `.gitignore` | Ignored `.env.monitoring` | Keep local Grafana credentials out of Git |
| `Makefile` | Wired installation, local Granian and monitoring startup. Added monitoring health, stop, isolated capacity seed and capacity database commands. Show failed API probe payloads. | Run, seed and diagnose the local stack with Make |
| `alembic.ini` | Add the checkout directory to the migration import path | Run migrations from the production image's uninstalled application source |
| `docker-compose.monitoring.yml` | Disabled the API image's HTTP probe for Celery | Use process status as the Celery startup signal |
| `docker-compose.yml` | Made the local application Dockerfile selectable | Reuse the production runtime image for local monitoring |
| `docs/plans/2026-11-23-overload.md` | Recorded acceptance targets, the session baseline, and a staged test-first plan | Review the overload changes before implementation |
| `scripts/capacity_observability.py` | Collect per-worker SQL, checkout, Redis and bcrypt timings on the benchmark process | Locate stalls through benchmark instrumentation |
| `scripts/run_capacity_test.py` | Added open-loop scheduling, health probes, per-process CPU and database container sampling. Clean up benchmark worker processes between rounds. | Reproduce the mixed workload and distinguish client scheduling limits from API behavior |
| `scripts/seed_load_test_db.py` | Added a deterministic capacity dataset, batched inserts and count validation | Reproduce and verify the required cardinality |
| `scripts/setup_dev.py` | Generate a private Grafana env file once | Support fresh installs and preserve the existing Grafana credential on restart |
| `tests/integration/test_seed_load.py` | Verify dataset ratios, an idempotent rerun and rejection of incomplete fixtures against PostgreSQL | Catch seed drift and duplicate data |
| `tests/unit/test_run_capacity_test.py` | Verify the workload mix, transaction payload, CPU output parsing and worker cleanup | Keep runs comparable and prevent benchmark workers from carrying load into the next round |
| `tests/unit/test_setup_dev.py` | Verify Grafana settings permissions and preservation | Catch credential exposure and inadvertent rotation |
| `docs/CHANGELOG_AI.md` | Recorded the local tooling work | Track changes for the session |

Compose layers the local application and Grafana settings files. [Docker Compose interpolation](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/#substitute-with---env-file)

The migration configuration uses `prepend_sys_path` and `path_separator`. [Alembic configuration tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)

Benchmark queue timing follows the SQLAlchemy implementation pinned in `uv.lock`. [SQLAlchemy 2.0 connection pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html)

The benchmark samples PostgreSQL and Redis container CPU from Docker's live stats stream. [Docker container stats](https://docs.docker.com/reference/cli/docker/container/stats/)

### Task 1 · Disposable capacity database

| File | What changed | Why |
|---|---|---|
| `Makefile`, `docker-compose.capacity.yml` | Use a dedicated capacity project, databases and ports | Keep seed and load writes isolated |
| `scripts/capacity_environment.py` | Check Docker service labels, loopback bindings and PostgreSQL cluster identity | Refuse other servers before writes |
| `scripts/run_capacity_test.py`, `scripts/seed_load_test_db.py` | Verify provenance before capacity migrations, seeding and workload | Enforce the guard at both entry points |
| `tests/unit/test_capacity_environment.py` | Exercise URL refusal and cluster identity matching | Catch unsafe target selection |
| `docs/CHANGELOG_AI.md` | Record isolation and earlier development seed rows | Preserve their disposition |

An early benchmark left synthetic `capacity_user_*` accounts, their categories, and benchmark transactions in the default local development database. Those rows remain there. The new Compose project uses dedicated volumes. [Docker Compose labels](https://docs.docker.com/reference/compose-file/services/#labels) · [PostgreSQL 16 control data functions](https://www.postgresql.org/docs/16/functions-info.html#FUNCTIONS-PG-CONTROLDATA)

### Task 2 · Health probes

| File | What changed | Why |
|---|---|---|
| `app/api/v1/endpoints/health.py` | Exempt health routes from rate limiting and read readiness from the cached snapshot | Serve probes without request-time dependency I/O |
| `app/core/health.py`, `app/main.py` | Refresh readiness in the lifespan with dedicated bounded clients | Report dependency health independently of the request pool |
| `app/core/config.py` | Configure sampling interval, timeout, and snapshot lifetime | Bound dependency checks and expire stale status |
| `tests/integration/test_api/test_health.py` | Test probe exemptions, snapshot transitions, cancellation, and pool isolation | Regress readiness and liveness behavior |
| `docs/CHANGELOG_AI.md` | Record health changes | Track the implementation |

Readiness uses async Redis clients with short timeouts and cancellation. [redis-py async operations](https://redis.io/docs/latest/develop/clients/redis-py/async/)

### Task 3 · PostgreSQL checkout deadline

| File | What changed | Why |
|---|---|---|
| `app/core/config.py`, `app/db/session.py` | Set and validate checkout and retry defaults | Bound the time a request can queue for a connection |
| `app/api/responses.py`, `app/core/exceptions.py`, `app/main.py` | Map pool saturation to a retryable `503` and expose the header to browser clients | Give callers a consistent overload response |
| `tests/integration/test_api/test_persistence.py` | Hold the only connection during a write and retry after the `503` | Check deadline, rollback, and recovery against PostgreSQL |
| `docs/CHANGELOG_AI.md` | Record pool changes | Track the implementation |

SQLAlchemy uses `pool_timeout` for checkout waits and raises its `TimeoutError` when the pool is exhausted. [SQLAlchemy engine configuration](https://docs.sqlalchemy.org/en/20/core/engines.html#sqlalchemy.create_engine.params.pool_timeout) · [SQLAlchemy core exceptions](https://docs.sqlalchemy.org/en/20/core/exceptions.html#sqlalchemy.exc.TimeoutError)

### Task 4 · Login bcrypt and checkout limits

| File | What changed | Why |
|---|---|---|
| `app/api/v1/endpoints/auth.py`, `app/services/auth.py` | Snapshot credentials, end the login read transaction, and recheck credentials under lock before issuing tokens | Release the connection during bcrypt and handle credential changes safely |
| `app/core/config.py` | Set a per-worker verification capacity | Bound CPU use by concurrent login checks |
| `tests/integration/test_api/test_auth.py` | Hold bcrypt open and verify checkout release, saturation, and account races | Exercise the request path against a real pool |
| `tests/unit/test_auth_service.py` | Verify request cancellation retains the slot until hashing finishes | Bound background hashing under disconnects |
| `docs/CHANGELOG_AI.md` | Record login changes | Track the implementation |

### Task 5 · Admission and OpenAPI

| File | What changed | Why |
|---|---|---|
| `app/middleware/overload.py`, `app/main.py` | Limit per-worker in-flight requests ahead of rate limiting and preserve probe paths | Shed excess requests promptly |
| `app/api/responses.py`, `app/api/v1/router.py` | Declare the overload payload, response code, and retry header in OpenAPI | Let generated clients handle overload |
| `app/core/config.py`, `docker-compose.yml`, `docker-compose.prod.yml` | Expose admission, health, login, pool and transport settings | Tune the limits for each deployment |
| `scripts/run_capacity_test.py` | Record rejection p95 and the effective admission setting | Compare the candidate limits |
| `tests/unit/test_overload.py` | Test slot release, health bypass, and OpenAPI | Protect runtime and client behavior |
| `docs/capacity.md` | Record the admission sweep and its issuance limits | Show the basis for selecting a default |
| `docs/plans/2026-11-23-overload.md` | Record the approved sweep, OpenAPI and approval gate updates | Align the staged plan with the approved scope |
| `docs/CHANGELOG_AI.md` | Record admission and schema changes | Track the implementation |

FastAPI merges router responses into the generated schema. [Additional Responses in OpenAPI](https://fastapi.tiangolo.com/advanced/additional-responses/)

### Final 160 req/s check and repository documentation

| File | What changed | Why |
|---|---|---|
| `docs/capacity.md` | Compare the final 160 req/s round with this session's baseline and record the test scope | Show the result with its measurement limits |
| `README.md` | Replace the smoke benchmark with measured capacity, document known limits, and add verified features and an architecture diagram | Explain the API and the measured behavior |
| `AGENTS.md` | Fill the Commands section from existing Make targets | Give contributors the repository's entry points |
| `docs/CHANGELOG_AI.md` | Record the feature evidence and deliberate omissions | Make the documentation claims traceable |

The admission sweep used short 60-second rounds. The API, PostgreSQL, Redis, Celery, and load generator all ran on the same laptop with 4 vCPU and 5.8 GiB RAM. The final round used a fresh disposable database after temporary containers were removed and the development stack was stopped. The named volumes were preserved.

#### Deliberate omissions

- Task 6 Prometheus overload metrics.
- The full before-and-after capacity rerun.
- The 960 req/s round.
- Recovery-time measurement.

#### README feature evidence

- Categories and transactions are implemented in `app/api/v1/endpoints/categories.py` and `app/api/v1/endpoints/transactions.py`. Integration coverage is in `tests/integration/test_api/test_categories.py` and `tests/integration/test_api/test_transactions.py`.
- Reports use `app/services/report.py` and `app/core/cache.py`. Report and cache behaviors are covered in `tests/integration/test_api/test_reports.py` and `tests/unit/test_cache.py`.
- Account flows and email jobs are in `app/api/v1/endpoints/auth.py`, `app/services/auth.py`, and `app/worker/tasks.py`. Coverage is in `tests/integration/test_api/test_auth.py` and `tests/unit/test_worker_tasks.py`.
- Probes, admission, and the retry header are in `app/api/v1/endpoints/health.py`, `app/core/health.py`, `app/middleware/overload.py`, and `app/api/responses.py`. Coverage is in `tests/integration/test_api/test_health.py` and `tests/unit/test_overload.py`.

## 2026-11-22 — `codex/audit-and-fixes`

Resolve the audit's runtime and release findings, verify Make targets, and publish evidence in the README. Google OAuth implementation and licensing were deferred at the user's request.

| File | What changed | Why |
|---|---|---|
| `.dockerignore` | Moved build exclusions to the context root | Keep local credentials and Git metadata out of images |
| `.env.example` | Documented development ports and left the signing key empty | Keep setup instructions consistent with generated settings |
| `.github/workflows/ci.yml` | Added hooks and image build to CI | Gate builds on tests, coverage, lint and security checks |
| `.pre-commit-config.yaml` | Aligned local test and scanner hooks with Make targets | Use isolated test services and shared verification commands |
| `Makefile` | Automated installation, startup, smoke checks, testing, benchmarking and migrations | Make the documented workflows runnable from a fresh checkout |
| `README.md` | Rewrote quick start, API examples, architecture, deployment and checks | Document reproducible commands and measured behavior |
| `alembic/versions/20261122_a8b7e2d1c690_integrity_and_sessions.py` | Added session fields, normalized identities, hashed recovery data and indexed lookups | Enforce integrity and migrate existing data |
| `app/api/deps.py` | Committed successful requests and added cookie-origin and session version checks | Persist writes before success and validate browser authentication |
| `app/api/v1/endpoints/auth.py` | Used configured rate limits, function-scoped sessions and error response cookie clearing | Make auth configuration and revocation effective |
| `app/api/v1/endpoints/categories.py` | Added pagination and function-scoped sessions | Expose additional pages and commit successful writes |
| `app/api/v1/endpoints/health.py` | Bound concurrent readiness probes | Keep dependency failures within the probe timeout |
| `app/api/v1/endpoints/reports.py` | Validated report months and date ranges | Reject invalid or costly queries before doing database work |
| `app/api/v1/endpoints/transactions.py` | Used the commit-before-response session scope | Persist successful financial requests |
| `app/api/v1/endpoints/users.py` | Removed the uninitialized profile cache and shared password change logic | Avoid profile errors and revoke sessions consistently |
| `app/core/cache.py` | Added owner-checked cache locks and Redis failure fallback | Preserve report reads and prevent releasing another writer's lock |
| `app/core/config.py` | Validated production debug, signing key, origins and Redis auth and added delivery settings | Require safe deployment inputs |
| `app/core/logging.py` | Preserved the configured JSON, redaction and trace processors | Emit usable structured application logs |
| `app/core/rate_limit.py` | Read the default limit from settings | Allow deployment-specific request limits |
| `app/core/security.py` | Included session versions in access tokens and unified cookie paths | Support immediate logout and password-change revocation |
| `app/core/tracing.py` | Made console span export opt-in | Keep tracing instrumentation without noisy default output |
| `app/db/session.py` | Added post-commit callbacks and removed query parameter logging | Defer side effects and protect sensitive values |
| `app/main.py` | Sanitized errors, mapped database constraints and handled auth cookies | Return stable client errors without exposing internals |
| `app/middleware/correlation.py` | Canonicalized incoming correlation UUIDs and isolated request context | Protect audit writes and retain useful correlation |
| `app/middleware/security_headers.py` | Applied a scoped docs CSP and auth cache policy | Keep debug docs functional and auth responses uncached |
| `app/models/auth.py` | Mapped refresh-token hash and expiry indexes | Match the migrated lookup and cleanup schema |
| `app/models/category.py` | Mapped active name indexes and shared-category ownership | Mirror database uniqueness and restrict shared access |
| `app/models/transaction.py` | Mapped a partial active transaction paging index | Support stable owner/date ordering |
| `app/models/user.py` | Mapped session version, verification expiry and recovery lookups | Track account security state |
| `app/repositories/auth.py` | Serialized account sessions and retained revoked tokens through expiry | Prevent concurrent rotation forks and preserve reuse detection |
| `app/repositories/category.py` | Used exact name lookups and owner-scoped transaction operations | Avoid pattern matches and cross-user reassignments |
| `app/repositories/transaction.py` | Scoped category joins, escaped search and stabilized ordering | Protect related data and keep page ordering deterministic |
| `app/repositories/user.py` | Matched normalized identities and locked digest lookups | Avoid wildcard matches and concurrent recovery consumption |
| `app/schemas/auth.py` | Shared password strength and UTF-8 byte validation | Keep validation aligned with bcrypt across auth endpoints |
| `app/schemas/category.py` | Validated patches and allowed nullable system ownership in responses | Handle supported data and reject invalid updates |
| `app/schemas/common.py` | Added explicit-null validation helper | Distinguish omitted fields from invalid null patches |
| `app/schemas/report.py` | Allowed an uncategorized breakdown row | Preserve reporting for transactions without a visible category |
| `app/schemas/transaction.py` | Aligned create and patch limits and accepted legacy nullable response fields | Avoid invalid writes and response failures |
| `app/schemas/user.py` | Validated profile patch fields | Reject invalid null and username updates |
| `app/services/audit.py` | Serialized dates and preserved decimal precision | Store valid audit JSON for financial changes |
| `app/services/auth.py` | Hardened rotation and recovery and queued email after commit | Prevent stale sessions and exposure of raw recovery values in storage |
| `app/services/category.py` | Validated reassignment and advanced report cache generations | Preserve category integrity and fresh reports |
| `app/services/report.py` | Keyed cached reports by transactional user generation | Invalidate committed data without keyspace scans |
| `app/services/transaction.py` | Validated category assignment and advanced report generations with writes | Keep financial records consistent with report output |
| `app/services/user.py` | Normalized identity edits and reverified changed addresses | Prevent a verified address or existing sessions from carrying over |
| `app/worker/celery_app.py` | Applied separate Redis settings and worker logging context | Honor broker and result configuration |
| `app/worker/tasks.py` | Implemented SMTP delivery and fixed task execution and report scheduling | Keep async clients on one loop and generate correct monthly jobs |
| `docker-compose.monitoring.yml` | Restricted monitoring ports and access and added persistent storage | Protect administration and keep monitoring state |
| `docker-compose.prod.yml` | Required deployment secrets and separated the migration job | Connect to privately provisioned services with scoped roles |
| `docker-compose.test.yml` | Added isolated disposable loopback services | Keep test traffic and schema changes separate from development |
| `docker-compose.yml` | Wired one-time migrations, development worker and loopback services | Support a predictable local startup |
| `docker/.dockerignore` | Relocated exclusions to the root | Match Docker's context discovery |
| `docker/Dockerfile` | Used a non-root runtime and corrected the health probe | Build the runtime image without startup migration races |
| `docker/Dockerfile.dev` | Used a non-root development image with narrow COPY instructions | Avoid embedding local files |
| `docker/entrypoint.sh` | Removed startup migrations and seed behavior | Leave job sequencing to deployment |
| `docker/prometheus/prometheus.yml` | Scraped the API by Compose service name | Reach the development API without a host port hop |
| `docs/AUDIT.md` | Recorded source findings, prior checks and README claim verdicts | Preserve the baseline for these fixes |
| `docs/CHANGELOG_AI.md` | Recorded each change and its reason | Maintain the repository change log |
| `docs/DEPENDENCY_CHANGES.md` | Recorded 29 security and compatibility lockfile changes | Document the versions and user approval |
| `scripts/run_load_test.py` | Replaced forced database recreation with an isolated HTTP benchmark | Get reproducible numbers without destructive setup or new dependencies |
| `scripts/seed_db.py` | Guarded seeding by environment | Prevent running demo data setup in production |
| `scripts/seed_load_test_db.py` | Guarded load seeding by environment and formatted it for lint | Prevent unintended production use |
| `scripts/setup_dev.py` | Generated a local settings file once with restrictive permissions | Make fresh checkout setup repeatable |
| `tests/conftest.py` | Isolated test settings and shared test data factories | Keep tests independent of developer credentials |
| `tests/integration/conftest.py` | Ran Alembic against disposable services and isolated transactions and rate-limit keys | Exercise the real schema without resetting unrelated services |
| `tests/integration/test_api/test_auth.py` | Checked account-scoped refresh revocation and digested recovery | Verify new auth behavior |
| `tests/integration/test_api/test_persistence.py` | Added independent-session, concurrent refresh, cache and request validation regressions | Catch audit defects through real HTTP entry points |
| `tests/integration/test_base_repository.py` | Moved the real repository CRUD test into the integration suite | Keep unit tests independent of PostgreSQL |
| `tests/unit/test_auth_service.py` | Verified post-commit dispatch, locking and session invalidation | Match and check revised auth contracts |
| `tests/unit/test_base_repository.py` | Moved the test unchanged in purpose to integration | Keep PostgreSQL-backed tests with service fixtures |
| `tests/unit/test_cache.py` | Tested cache fallback, lock ownership and corrupt entries | Cover the revised Redis behavior |
| `tests/unit/test_category_service.py` | Asserted ownership-aware category updates | Verify scoped transaction reassignments |
| `tests/unit/test_config.py` | Added production debug and key rejection checks | Prevent insecure startup settings |
| `tests/unit/test_deps.py` | Asserted successful session commits and set request methods explicitly | Verify session and cookie selection behavior |
| `tests/unit/test_logging.py` | Checked that production setup retains the JSON renderer | Catch logging resets |
| `tests/unit/test_security_headers.py` | Enabled debug explicitly for docs cases and isolated rate limits | Verify headers without depending on local environment or Redis |
| `tests/unit/test_transaction_service.py` | Used async database mocks for mutation tests | Exercise database-backed cache invalidation |
| `tests/unit/test_user_service.py` | Set up the existing profile record for email changes | Exercise the normalized profile update path |
| `tests/unit/test_worker_tasks.py` | Checked worker delivery and returned export data | Test behavior beyond queue configuration |
| `uv.lock` | Applied approved targeted security upgrades | Clear known advisory results for the locked environment |

Version-specific references used for the changes include [FastAPI dependency teardown](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/), [SQLAlchemy 2.0 session semantics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html), [Redis lock ownership](https://redis.io/docs/latest/develop/clients/patterns/distributed-locks/), [Docker build contexts](https://docs.docker.com/build/concepts/context/), and [structlog 25.5.0 defaults](https://github.com/hynek/structlog/blob/25.5.0/src/structlog/stdlib.py#L61-L104).

## 2026-12-14 · codex/20261202-final-stabilization · Release qualification

| File | Change | Reason |
|---|---|---|
| docker-compose.release-smoke.yml | Pass transient database and Redis credentials through the smoke environment. | The three generic-password matches referred to Compose expressions supplied at runtime. |
| scripts/smoke_production.sh | Generate service credentials and optionally seed the previous schema before candidate migration. | Verify upgrades and normal startup with disposable data. |
| .github/workflows/ci.yml | Exercise the candidate and its exact PR base on a disposable runner. | Gate the upgrade before publication. |
| tests/integration/test_api/test_auth.py | Reject a pre-change reset link and consume a fresh link. | Cover credential invalidation on the public API path. |
| README.md | Reorder release, demo and verification instructions. | Make project and release scope easier to find. |
| docs/CHANGELOG_AI.md | Record the qualification changes. | Preserve release history. |

The credential regression retains the first outbox ID before rollback expires ORM attributes. This lets the test check the replacement row without an implicit asynchronous refresh.
