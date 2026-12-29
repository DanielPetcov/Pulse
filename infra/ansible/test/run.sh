#!/usr/bin/env bash
# Runs the real playbook against a throwaway server in a container, then checks
# the result, a deployment and a reboot. It needs Docker and Ansible, and uses
# the images published by CI. The container is privileged, because it runs
# systemd and its own Docker.
set -euo pipefail
cd "$(dirname "$0")/.."

SERVER=pulse-ansible-test
WORK="$(mktemp -d)"
cleanup() {
  docker rm -f -v "$SERVER" >/dev/null 2>&1 || true
  rm -rf "$WORK"
}
trap cleanup EXIT

step() { echo; echo "=== $*"; }
fail() { echo "FAILED: $*" >&2; exit 1; }
on_server() { docker exec "$SERVER" "$@"; }
setting() { on_server sed -n "s/^$1=//p" /opt/pulse/.env; }
playbook() {
  ansible-playbook -i "$SERVER," -c community.docker.docker \
    -e "secrets_dir=$WORK/secrets" "$@" playbook.yml | tee "$WORK/output"
}
wait_until_ready() {
  for _ in $(seq 60); do
    on_server curl -fsS -m 3 -o /dev/null http://localhost/readyz 2>/dev/null && return
    sleep 1
  done
  fail "Pulse is not ready"
}

step "Start an empty server"
docker build -q -t "$SERVER" test
docker run -d --privileged --cgroupns=private --tmpfs /run --tmpfs /run/lock \
  --name "$SERVER" "$SERVER" >/dev/null
sleep 3

step "First run installs everything"
playbook
wait_until_ready
[ "$(on_server stat -c '%a %U' /opt/pulse/.env)" = "600 root" ] || fail ".env is readable by others"

step "Second run changes nothing"
playbook -v
grep -q 'changed=0 ' "$WORK/output" || fail "the playbook is not idempotent"

step "Deploy a specific version"
tag="${DEPLOY_TAG:?set DEPLOY_TAG to a published image, such as sha-1a2b3c4}"
on_server /opt/pulse/scripts/deploy.sh "$tag"

step "Ansible keeps the deployed version"
playbook >/dev/null
[ "$(setting PULSE_TAG)" = "$tag" ] || fail "the version was reset"

step "Data and services survive a reboot"
on_server curl -fsS -o /dev/null -X POST http://localhost/api/targets \
  -H "Authorization: Bearer $(setting API_TOKEN)" -H "Content-Type: application/json" \
  -d '{"name": "Example", "url": "https://example.com"}'
docker restart "$SERVER" >/dev/null
wait_until_ready
on_server curl -fsS http://localhost/api/targets | grep -q example.com || fail "the target is gone"

step "The nightly cleanup works"
on_server test -f /etc/cron.d/pulse || fail "the cleanup is not scheduled"
on_server /opt/pulse/scripts/cleanup.sh

echo; echo "All checks passed"
