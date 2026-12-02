# Local capacity and load results

Measured 2026-12-02 UTC at `02d7f18ae2c3a7f59b3d694e732dabe7def4d5ef`. All workloads used synthetic data. The runner stopped the disposable test services first and checked that the Docker engine had no other active containers. The two benchmark drivers ran sequentially on the same host. These figures describe this run and machine.

## Environment

| Item | Measured configuration |
| --- | --- |
| OS and virtualization | Ubuntu 26.04.1 LTS on Microsoft WSL 2, Linux `6.18.58.1-microsoft-standard-WSL2` |
| CPU and RAM visible to Docker | AMD Ryzen 7 7840HS, 2 exposed cores with 4 logical CPUs, 8,330,461,184 bytes RAM (7.76 GiB) |
| Container runtime | Docker Engine 29.10.0, Compose 5.8.0 |
| API and workers | Python 3.12.16, Granian 2.7.5, 2 API workers and 2 Celery 5.6.3 worker processes during open-loop measurement |
| PostgreSQL and Redis | PostgreSQL 16.16 at 1.5 CPUs and 768 MiB, Redis 7.4.12 at 0.5 CPU and 192 MiB |
| Database connections | Per API worker, 5 persistent connections, 5 overflow, 250 ms checkout timeout, plus the separate readiness probe pool |
| Admission | 16 in-flight requests and 1 concurrent bcrypt verification per API worker, Granian backlog 512 |
| Synthetic dataset | 5,000 verified users, 20,000 categories, 320,000 seeded transactions |
| Load generation | Host Python open-loop driver, then Locust 2.47.0 on host networking with a 0.75 CPU and 192 MiB limit |

The synthetic loopback runs raise per-IP quotas so throughput reflects application admission and service capacity. Production proxy limits were exercised separately in the Docker smoke test. The open-loop driver uses pre-issued bearer tokens for financial requests, which take the existing legacy access-token path. Locust establishes current refresh-family sessions through real logins. Report cache and queues use separate logical Redis databases across the two drivers.

## Observed results

### Open-loop requests

| Target req/s | Duration | Issued | Successful | Successful req/s | Errors | Mean ms | Median ms | P90 ms | P95 ms | P99 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | 15 s | 300 | 300 | 20.00 | 0% | 14.61 | 10.43 | 18.76 | 23.41 | 146.86 |
| 80 | 30 s | 2,400 | 2,400 | 80.00 | 0% | 13.20 | 9.12 | 14.87 | 19.17 | 196.92 |
| 160 | 60 s | 9,600 | 9,286 | 154.77 | 3.27% | 25.93 | 12.65 | 50.52 | 120.27 | 211.55 |
| 320 | 25 s | 7,998 | 3,468 | 138.72 | 56.64% | 81.31 | 60.23 | 164.64 | 209.73 | 301.23 |
| 20 after spike | 20 s | 400 | 400 | 20.00 | 0% | 13.45 | 10.20 | 17.18 | 20.51 | 68.56 |

The highest tested rate meeting the local gate was 80 requests/s for 30 seconds. The 160 and 320 phases returned 314 and 4,530 intentional 503 responses with `Retry-After`. Two scheduled requests at 320 did not start. There were no observed 429s or request timeouts, and every liveness and readiness probe passed. The same API processes returned to 20 successful requests/s after the spike.

The busiest API worker averaged 108.75% of one CPU core at 160 requests/s, including its bcrypt thread, while the other averaged 4.27%. Both workers approached their connection caps across the run, peaking at 10 and 9 simultaneous checkouts. PostgreSQL peaked at 49.44% of one core and 225.3 MiB. Redis peaked at 6.47% of one core and 17.3 MiB of container memory, with roughly 2.10 MiB of Redis-reported peak memory. PostgreSQL had 5–12 connections after each phase. Peak individual API worker RSS was 119.18 MiB, and peak individual Celery worker RSS was 85.46 MiB. The uneven API load and admission rejections dominated the local result.

For 40 report reads at each cache state, first-query P95 was 12.98 ms and P99 was 65.60 ms. Repeating the same queries gave P95 of 8.08 ms and P99 of 8.32 ms.

### Locust mixed sessions

| Phase | Target / seen users | Spawn/s | Duration | Requests | Successful req/s | Login success | Errors | Mean ms | Median ms | P90 ms | P95 ms | P99 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Warmup | 5 / 3 | 2 | 15 s | 31 | 2.07 | 3 / 8 | 16.13% | 39.09 | 21 | 51 | 210 | 250 |
| Sustained | 25 / 17 | 2 | 45 s | 425 | 8.03 | 17 / 89 | 16.94% | 29.44 | 12 | 81 | 100 | 250 |
| Peak | 50 / 22 | 4 | 30 s | 499 | 10.00 | 22 / 233 | 42.28% | 62.68 | 22 | 160 | 200 | 270 |
| Recovery | 5 / 3 | 2 | 15 s | 26 | 1.62 | 3 / 8 | 19.23% | 37.42 | 15 | 200 | 210 | 230 |
| Slower ramp | 20 / 20 | 1 | 50 s | 436 | 8.89 | 20 / 20 | 0% | 21.59 | 11 | 24 | 66 | 200 |

All 293 Locust failures in the four faster phases were login 503s. Successfully established sessions continued through category, transaction and report operations. A fresh 1-user/s ramp on Redis databases 9–11 reached all 20 users and recorded zero failures. This split isolates login burst pressure from the steady mixed-user workload. [Machine-readable results](performance-results.json)

## Reproduce

Stop development previews and other benchmark runs before measuring. Use a fresh disposable project name and its dedicated service ports.

```bash
export COMPOSE_DISABLE_ENV_FILE=1
export CAPACITY_PROJECT=spendwise-capacity-local-example
export CAPACITY_POSTGRES_PORT=15434 CAPACITY_REDIS_PORT=16381
export ENVIRONMENT=development DEBUG=false SMTP_HOST= SMTP_FROM=
export SECRET_KEY="$(openssl rand -hex 32)"
export DATABASE_POOL_SIZE=5 DATABASE_MAX_OVERFLOW=5 DATABASE_POOL_TIMEOUT_SECONDS=0.25
export LOGIN_BCRYPT_CONCURRENCY=1 MAX_IN_FLIGHT_REQUESTS=16 GRANIAN_BACKPRESSURE=512
make capacity CAPACITY_ARGS='--rates 20 80 160 320 20 --durations 15 30 60 25 20 --cache-probe-users 40'
```

The open-loop mix is 44% transaction lists, 43% monthly reports, 12% transaction creation and 1% login. The same API process remains running through the 320 requests/s spike and the return to 20 requests/s. The local acceptance gate requires at least 95% of scheduled requests issued, P95 of 500 ms or less, at most 1% errors, and at least 98% liveness and readiness success.

For Locust, keep the synthetic PostgreSQL and Redis services active. Run the API with the same worker, pool and admission settings on port 8001. Use Redis logical databases 6–8 so this read/write workload starts with its own cache and rate counters.

```bash
export DATABASE_URL=postgresql://spendwise_capacity:spendwise_capacity_local@127.0.0.1:15434/spendwise_capacity
export REDIS_URL=redis://127.0.0.1:16381/6
export CELERY_BROKER_URL=redis://127.0.0.1:16381/7 CELERY_RESULT_BACKEND=redis://127.0.0.1:16381/8
export RATE_LIMIT_DEFAULT=1000000/minute RATE_LIMIT_LOGIN=1000000/minute
uv run granian --interface asgi --host 127.0.0.1 --port 8001 --workers 2 --no-access-log app.main:app
```

In a separate terminal, run the phases in order. Linux host networking gives the Locust container access to the loopback API. Replace the CSV basename for each phase.

```bash
results=$(mktemp -d)
docker run --rm --network host --cpus 0.75 --memory 192m --user "$(id -u):$(id -g)" \
  -e SPENDWISE_LOCUST_FIRST_USER=2000 \
  -v "$PWD/tests/load/locustfile.py:/bench/locustfile.py:ro" -v "$results:/out" \
  locustio/locust@sha256:90fdf5b9632e67bb556d17784095652871be68318c5074731d911d4caaa42cc3 \
  -f /bench/locustfile.py --headless -H http://127.0.0.1:8001 \
  -u 25 -r 2 -t 45s --csv /out/sustained --only-summary
```

Locust uses a 3:1 mix of transaction-focused and report-focused users with 1–3 second think time. Transaction users list, create, update and delete transactions and list or create categories. Report users query monthly totals, category breakdown and balance trend. The measured progression was 5 users at 2/s for 15 s, 25 at 2/s for 45 s, 50 at 4/s for 30 s, then 5 at 2/s for 15 s.

For the slower follow-up, use `-u 20 -r 1 -t 50s`, a fresh offset of `SPENDWISE_LOCUST_FIRST_USER=3000`, and new Redis logical databases 9–11.

After the runs, stop the API and use `docker compose -p "$CAPACITY_PROJECT" -f docker-compose.capacity.yml stop` to stop the disposable database and Redis.
