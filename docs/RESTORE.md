# PostgreSQL backup and restore

Use PostgreSQL client tools matching the server's major version. Supply connection settings through `PGSERVICE` or an access-restricted PostgreSQL password file. Prefer a dedicated backup role with permission to read all application tables and sequences. Keep archives encrypted with restricted access, replicate them off-host, and test recovery on a schedule. A nightly dump provides a snapshot recovery point. Writes after the last successful dump need a separate recovery plan.

## Back up and restore

```bash
PGSERVICE=spendwise_backup bash scripts/postgres_backup.sh dump /secure/archive/spendwise-2026-12-02.dump
PGSERVICE=spendwise_restore PGDATABASE=spendwise_restored bash scripts/postgres_backup.sh restore /secure/archive/spendwise-2026-12-02.dump
```

The dump uses PostgreSQL's custom format, checks the archive, and refuses to overwrite an existing file. Create the restore target as a fresh database before running the second command. Restore runs in a single transaction and exits on errors. Backups omit ownership and grants. Provision and verify the runtime and migration roles separately.

Before cutting over, compare Alembic revision, account and financial row counts, an exact decimal total, and sample reports. The PostgreSQL archive includes queued email metadata. Keep outbound workers stopped during restore verification so restored jobs do not send mail. Existing unexpired links and queued mail may remain usable after recovery. A signing key rotation invalidates JWTs and requires new pending email requests.

For example, retain 7 daily and 4 weekly encrypted dumps off-host and verify a restore monthly. Choose a schedule that matches the accepted data-loss window and privacy obligations. This project uses logical dumps without bundled WAL archiving.

## Application retention

Account deletion disables the account immediately, revokes sessions and clears password and email-token digests. Soft-deleted identity and financial rows remain in PostgreSQL pending operator policy. Set `SPENDWISE_DELETED_ACCOUNT_RETENTION_DAYS` to enable permanent account purging. Associated financial rows and email jobs are removed by database cascades. Audit rows have their user foreign key cleared and are eligible for separate purging with `SPENDWISE_AUDIT_RETENTION_DAYS`. Both settings default to `0`, which disables permanent purges. Set these values only after agreeing on retention and backup expiry. Audit records may include historical metadata created by older versions.

Expired refresh tokens are cleaned hourly. Reset tokens expire after one hour and verification links after one day. Expired email jobs are discarded by the worker. Redis report values expire after one hour. Redis and archived backups follow their own retention policy.

## Disposable drill

```bash
bash scripts/restore_drill.sh
```

The drill creates a PostgreSQL container, applies the previous schema, inserts synthetic financial data, upgrades and checks the schema, and restores a custom archive into a second disposable database. It verifies the exact decimal total, persisted currency and row counts. [Recorded verification](FINAL_VERIFICATION.md) · [PostgreSQL 16 pg_dump](https://www.postgresql.org/docs/16/app-pgdump.html) · [PostgreSQL 16 pg_restore](https://www.postgresql.org/docs/16/app-pgrestore.html)
