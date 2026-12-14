# Deploy SpendWise

Use Docker Engine with Compose 2.24.4 or newer, private PostgreSQL 16, authenticated Redis, and a TLS reverse proxy. Use separate migration and runtime PostgreSQL roles. The runtime role needs access to application tables and sequences, including the email outbox. Grant future table and sequence privileges from the migration owner with default privileges. Keep service ports private.

## Release images

The `Production images` workflow runs on pushes to `main`. It calls the backend and frontend workflows at the same commit and waits for both to pass. It builds both runtime images, runs Trivy against the image archives and exercises the images with disposable PostgreSQL, Redis and Celery. HIGH and CRITICAL vulnerability findings fail the release.

Successful runs publish `ghcr.io/manan-2805/spendwise-backend` and `ghcr.io/manan-2805/spendwise-frontend`. Each run attaches `release-images.json` with the Git revision and registry digests. `latest` follows the current `main` release for convenience. Use the digests for deployment and rollback. Package visibility and registry login depend on the owner's GHCR configuration. [Release workflow](../.github/workflows/release.yml) · [GitHub packages](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)

## Configure and start

Create an ignored, access-restricted environment file outside the repository. The following placeholders describe the settings it needs.

```dotenv
SPENDWISE_BACKEND_IMAGE=ghcr.io/manan-2805/spendwise-backend@sha256:BACKEND_DIGEST
SPENDWISE_FRONTEND_IMAGE=ghcr.io/manan-2805/spendwise-frontend@sha256:FRONTEND_DIGEST
SPENDWISE_FRONTEND_URL=https://money.example.com
SPENDWISE_TRUSTED_HOSTS=["money.example.com"]
SPENDWISE_DATABASE_URL=postgresql://runtime:REPLACE@db.internal/spendwise
SPENDWISE_MIGRATION_DATABASE_URL=postgresql://migrator:REPLACE@db.internal/spendwise
SPENDWISE_REDIS_URL=redis://:REPLACE@redis.internal/0
SPENDWISE_CELERY_BROKER_URL=redis://:REPLACE@redis.internal/1
SPENDWISE_CELERY_RESULT_BACKEND=redis://:REPLACE@redis.internal/2
SPENDWISE_SECRET_KEY=replace
SPENDWISE_ACCOUNT_CURRENCY=EUR
SPENDWISE_LEGACY_ACCOUNT_CURRENCY=XXX
SPENDWISE_SMTP_HOST=smtp.example.com
SPENDWISE_SMTP_PORT=587
SPENDWISE_SMTP_USERNAME=example-user
SPENDWISE_SMTP_PASSWORD=REPLACE
SPENDWISE_SMTP_FROM=notifications@example.com
SPENDWISE_SMTP_FROM_NAME=SpendWise
```

Generate a fresh key with `openssl rand -hex 32` directly into protected secret storage. Percent-encode user information in service URLs as necessary. Set the legacy denomination before applying the currency migration if the previous deployment used a known `VITE_CURRENCY`. `XXX` represents an amount with no currency label. `SPENDWISE_ACCOUNT_CURRENCY` only applies to newly registered accounts. Production expects HTTPS. The normal same-origin browser deployment can leave `SPENDWISE_CORS_ORIGINS` empty.

For private GHCR packages, authenticate using an account with package read access and `docker login ghcr.io --password-stdin`. Run the migration profile with the migration role before starting application services.

```bash
compose() { docker compose --env-file /srv/spendwise/runtime.env -f docker-compose.prod.yml "$@"; }
compose --profile migrate pull
compose run --rm --no-deps migrate
compose up -d --wait
curl --fail https://money.example.com/api/v1/health/ready
```

The stock production frontend listens on host loopback at port 8080. Point the TLS frontend at that port and preserve the public `Host`. For per-client rate limiting, have the TLS edge overwrite `X-Real-IP` with its observed client address. Configure the container Nginx to accept `X-Real-IP` from the single directly connected edge peer by mounting a site-owned `.conf` file under `/etc/nginx/trusted-edge/`. Use the peer address observed by container Nginx, which can be the Docker gateway for host loopback ingress.

```nginx
set_real_ip_from 192.0.2.10/32;
```

The address above is an example. Keep public traffic from reaching container Nginx or FastAPI directly. Container Nginx overwrites the application client-IP header, and FastAPI trusts only its configured proxy address. Without a trusted TLS edge peer, requests share the observed proxy address and its rate-limit bucket. Use `SPENDWISE_PROXY_IP`, `SPENDWISE_PROXY_SUBNET` and `SPENDWISE_PROXY_DYNAMIC_RANGE` together if the default bridge subnet overlaps the host network. [Nginx real-IP module](https://nginx.org/en/docs/http/ngx_http_realip_module.html)

## Update and roll back

1. Back up PostgreSQL and retain the current image manifest.
2. Pull both new digests. Read the Alembic migrations for locking and compatibility requirements.
3. Stop application writes and worker processing if a migration needs a maintenance window. Apply the migration and start both new images together.
4. Check readiness, account login, a report and email delivery. Review logs and worker backlog.
5. To roll back, restore the previous image digests and restart services only if that application supports the current schema. Additive changes can remain when compatible. A prior frontend may format currency using its original build settings and a prior backend may leave queued email rows for the new worker to resume later. Check migration compatibility first.

If application rollback is incompatible, restore the verified backup to a new database and point the previous images at that database. Plan how to handle writes since the backup. Alembic downgrades can discard new metadata and queued messages. [Backup and restore](RESTORE.md)

## Monitor

Check `/api/v1/health/live` for process liveness and `/api/v1/health/ready` for database, cache and broker availability. Keep `/metrics` on a private network. The optional local `make monitoring` stack adds Prometheus and Grafana. Watch request latency and 503s, PostgreSQL pool saturation, Redis memory and outbox oldest-row age. Keep Redis memory headroom and use a policy that preserves rate-limit and broker keys. Configure retention deliberately before enabling permanent purges. [Restore and retention](RESTORE.md)
