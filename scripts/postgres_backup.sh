#!/usr/bin/env bash
set -euo pipefail

action=${1:?Use dump or restore}
archive=${2:?Provide an archive path}
umask 077

case "$action" in
  dump)
    partial=$(mktemp "$archive.partial.XXXXXX")
    trap 'rm -f -- "$partial"' EXIT
    pg_dump --format=custom --no-owner --no-privileges --file="$partial"
    pg_restore --list "$partial" >/dev/null
    ln -- "$partial" "$archive"
    ;;
  restore)
    : "${PGDATABASE:?Set PGDATABASE to a new, empty target database}"
    pg_restore --no-owner --no-privileges --single-transaction --exit-on-error --dbname="$PGDATABASE" "$archive"
    ;;
  *)
    printf 'Use dump or restore\n' >&2
    exit 2
    ;;
esac
