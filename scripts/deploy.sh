#!/usr/bin/env bash
# Runs on the server: switch to another image tag, and go back if it fails.
#   sudo /opt/pulse/scripts/deploy.sh sha-1a2b3c4
# Rolling back by hand is the same command with an older tag. Database
# migrations are not undone, so they must also work with the previous version.
set -euo pipefail

TAG="${1:-}"
READY_URL="${READY_URL:-http://localhost/readyz}"

if ! [[ "$TAG" =~ ^sha-[0-9a-f]{7}$ ]]; then
  echo "Usage: deploy.sh sha-<7 character commit>" >&2
  exit 1
fi

cd "$(dirname "$0")/.."

# Only one deployment at a time
exec 9>.deploy.lock
flock -w 120 9 || { echo "Another deployment is still running" >&2; exit 1; }

previous="$(sed -n 's/^PULSE_TAG=//p' .env)"

start() {
  sed -i "s/^PULSE_TAG=.*/PULSE_TAG=$1/" .env
  docker compose up -d --remove-orphans || return 1
  for _ in $(seq 30); do
    if curl -fsS -m 3 -o /dev/null "$READY_URL" 2>/dev/null &&
      docker compose ps --status running --services | grep -qx worker; then
      return 0
    fi
    sleep 1
  done
  return 1
}

# Download first: if the tag doesn't exist, the running version is untouched
PULSE_TAG="$TAG" docker compose pull --quiet web migrate worker

if start "$TAG"; then
  echo "Deployed $TAG (was $previous)"
  exit 0
fi

echo "$TAG did not become ready, going back to $previous" >&2
docker compose logs --tail 30 migrate web worker >&2 || true
if start "$previous"; then
  echo "Running $previous again" >&2
else
  echo "$previous did not start either, the service is down" >&2
fi
exit 1
