#!/usr/bin/env bash
set -euo pipefail

export TEST_POSTGRES_PORT=0 COMPOSE_DISABLE_ENV_FILE=1
compose=(docker compose -p "spendwise-restore-drill-$$" -f docker-compose.test.yml)
trap '"${compose[@]}" down' EXIT
"${compose[@]}" up -d --wait postgres
port=$("${compose[@]}" port postgres 5432)

export DATABASE_URL="postgresql://spendwise_test:spendwise_test_local@127.0.0.1:${port##*:}/spendwise_test"
export ENVIRONMENT=development DEBUG=false REDIS_URL=redis://127.0.0.1/0
export CELERY_BROKER_URL=redis://127.0.0.1/1 CELERY_RESULT_BACKEND=redis://127.0.0.1/2
export SECRET_KEY
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
alembic=${SPENDWISE_ALEMBIC:-.venv/bin/alembic}
"$alembic" upgrade a8b7e2d1c690

psql() {
  "${compose[@]}" exec -T postgres psql -XAt --set=ON_ERROR_STOP=1 --username=spendwise_test "$@"
}
psql --dbname=spendwise_test <<'SQL'
INSERT INTO users (username, email) VALUES ('restore_fixture', 'restore@example.com');
INSERT INTO categories (user_id, name, type)
SELECT id, 'Fixture', 'expense' FROM users WHERE username = 'restore_fixture';
INSERT INTO transactions (user_id, category_id, amount, type, transaction_date)
SELECT user_id, id, '9999999999.01', 'expense', DATE '2026-11-22' FROM categories WHERE name = 'Fixture';
SQL

LEGACY_ACCOUNT_CURRENCY=EUR "$alembic" upgrade head
"$alembic" check
"${compose[@]}" cp scripts/postgres_backup.sh postgres:/tmp/postgres_backup.sh
"${compose[@]}" exec -T postgres pg_dump --version
"${compose[@]}" exec -T -e PGUSER=spendwise_test -e PGDATABASE=spendwise_test postgres \
  bash /tmp/postgres_backup.sh dump /tmp/spendwise.dump
"${compose[@]}" exec -T postgres createdb --username=spendwise_test --template=template0 restored
"${compose[@]}" exec -T -e PGUSER=spendwise_test -e PGDATABASE=restored postgres \
  bash /tmp/postgres_backup.sh restore /tmp/spendwise.dump

summary="SELECT version_num FROM alembic_version;
SELECT currency, COUNT(*), SUM(amount) FROM transactions JOIN users ON users.id = transactions.user_id GROUP BY currency;
SELECT 'outbox', COUNT(*) FROM account_email_outbox;
SELECT 'categories', COUNT(*) FROM categories;"
source=$(psql --dbname=spendwise_test --command="$summary")
restored=$(psql --dbname=restored --command="$summary")
[[ "$source" == "$restored" ]]
[[ "$restored" == *'EUR|1|9999999999.01'* ]]
printf '%s\n' 'Migration and restore comparisons passed.' "$restored"
