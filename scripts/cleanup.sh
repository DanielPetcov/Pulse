#!/usr/bin/env bash
# Delete check results older than RETENTION_DAYS (default 7).
# Run it daily, for example from cron:
#   15 3 * * * /path/to/pulse/scripts/cleanup.sh
set -euo pipefail

RETENTION_DAYS="${RETENTION_DAYS:-7}"
if ! [[ "$RETENTION_DAYS" =~ ^[1-9][0-9]*$ ]]; then
  echo "RETENTION_DAYS must be a positive whole number" >&2
  exit 1
fi

cd "$(dirname "$0")/.."

# psql reads the query from stdin, because :variables don't work with -c.
docker compose exec -T db sh -c \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -v days="$1"' \
  sh "$RETENTION_DAYS" <<'SQL'
DELETE FROM check_results
WHERE checked_at < NOW() - make_interval(days => :days);
SQL
