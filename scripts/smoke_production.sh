#!/usr/bin/env bash
set -euo pipefail

export SPENDWISE_BACKEND_IMAGE=${1:?Provide a local backend image reference}
export SPENDWISE_FRONTEND_IMAGE=${2:?Provide a local frontend image reference}
export POSTGRES_PASSWORD REDISCLI_AUTH SPENDWISE_SECRET_KEY
POSTGRES_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_hex(20))')
REDISCLI_AUTH=$(python3 -c 'import secrets; print(secrets.token_hex(20))')
SPENDWISE_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
export SPENDWISE_DATABASE_URL="postgresql://spendwise_smoke:$POSTGRES_PASSWORD@postgres/spendwise_smoke"
export SPENDWISE_MIGRATION_DATABASE_URL=$SPENDWISE_DATABASE_URL
export SPENDWISE_REDIS_URL="redis://:$REDISCLI_AUTH@redis/0"
export SPENDWISE_CELERY_BROKER_URL="redis://:$REDISCLI_AUTH@redis/1"
export SPENDWISE_CELERY_RESULT_BACKEND="redis://:$REDISCLI_AUTH@redis/2"
export SPENDWISE_FRONTEND_URL=https://frontend
export SPENDWISE_FRONTEND_PORT=0
export SPENDWISE_TRUSTED_HOSTS='["frontend"]'
export SPENDWISE_SMTP_HOST= SPENDWISE_SMTP_FROM=

project="spendwise-release-smoke-$$"
compose=(docker compose --env-file /dev/null -p "$project" -f docker-compose.prod.yml -f docker-compose.release-smoke.yml)
cleanup() {
  "${compose[@]}" down
}
trap cleanup EXIT

"${compose[@]}" up -d --wait postgres redis
if [[ -n ${SPENDWISE_UPGRADE_FROM_IMAGE:-} ]]; then
  : "${SPENDWISE_BASE_SEED:?Provide the previous release seed script}"
  SPENDWISE_BACKEND_IMAGE=$SPENDWISE_UPGRADE_FROM_IMAGE "${compose[@]}" run --rm --no-deps migrate
  SPENDWISE_BACKEND_IMAGE=$SPENDWISE_UPGRADE_FROM_IMAGE "${compose[@]}" run --rm --no-deps \
    -e ENVIRONMENT=development -v "$SPENDWISE_BASE_SEED:/tmp/seed.py:ro" migrate python -c \
    'import runpy; runpy.run_path("/tmp/seed.py", run_name="__main__")'
fi
"${compose[@]}" run --rm --no-deps migrate
if [[ -n ${SPENDWISE_UPGRADE_FROM_IMAGE:-} ]]; then
  count=$("${compose[@]}" exec -T postgres psql -U spendwise_smoke -d spendwise_smoke -Atc 'SELECT count(*) FROM transactions')
  [[ $count == 7 ]] || { echo "Expected seven legacy seed transactions after upgrade" >&2; exit 1; }
fi
"${compose[@]}" up -d --wait web frontend celery_worker celery_beat
"${compose[@]}" exec -T celery_worker celery -A app.worker.celery_app inspect ping --timeout=8
"${compose[@]}" exec -T web python - <<'PY'
import json
import secrets
from datetime import date
from urllib.error import HTTPError
from urllib.request import Request, urlopen

origin = "http://frontend:8080"
prefix = "/api/v1"

def request(path, *, data=None, token=None, expected=200, client_header=None):
    headers = {"Host": "frontend"}
    if client_header is not None:
        headers.update({"X-SpendWise-Client-IP": client_header, "X-Forwarded-For": client_header, "X-Real-IP": client_header})
    body = None if data is None else json.dumps(data).encode()
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        response = urlopen(Request(origin + path, data=body, headers=headers), timeout=10)
    except HTTPError as error:
        response = error
    with response:
        assert response.status == expected, (path, response.status, expected)
        return response.headers, response.read()

for path in ("/", "/profile", "/theme.js", prefix + "/health/ready"):
    headers, content = request(path)
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert "max-age=" in headers["Strict-Transport-Security"]
    assert content

password = secrets.token_hex(12) + "Bb1!"
credentials = {"email": "smoke@example.com", "password": password}
headers, raw = request(prefix + "/auth/register", expected=201, data={
    **credentials, "username": "smoke", "confirm_password": password,
})
registered = json.loads(raw)
cookie_headers = headers.get_all("Set-Cookie")
assert cookie_headers and all("Secure" in value and "HttpOnly" in value for value in cookie_headers)
logged_in = json.loads(request(prefix + "/auth/login", data=credentials)[1])
headers, raw = request(prefix + "/auth/me", token=logged_in["access_token"])
assert json.loads(raw)["username"] == "smoke"
assert "no-store" in headers["Cache-Control"]
request(prefix + "/auth/logout", token=logged_in["access_token"], data={})
request(prefix + "/auth/me", token=logged_in["access_token"], expected=401)
request(prefix + "/auth/me", token=registered["access_token"])
auth = registered["access_token"]
category = json.loads(request(prefix + "/categories/", data={"name": "Smoke", "type": "expense"}, token=auth, expected=201)[1])
request(prefix + "/transactions/", data={
    "category_id": category["id"], "amount": "10.01", "type": "expense", "transaction_date": date.today().isoformat(), "description": "Smoke expense",
}, token=auth, expected=201)
headers, raw = request(prefix + "/reports/monthly-summary", token=auth)
assert json.loads(raw)["expense"] == "10.01"
assert "no-store" in headers["Cache-Control"]
for number in range(1, 6):
    request(prefix + "/auth/login", data={"email": "absent@example.com", "password": password},
            expected=401 if number < 5 else 429, client_header=f"192.0.2.{number}")
print("Production proxy, headers, readiness, session isolation, decimal report and rate-limit checks passed.")
PY
