#!/usr/bin/env bash
# Tests for ops/deploy.sh. `docker` is replaced by a fake that records each call, and
# fails `compose pull` when FAKE_PULL_FAILS=1, so no image is ever pulled.

set -euo pipefail

OPS_DIR=$(cd "$(dirname "$0")/.." && pwd)
WORK_DIR=$(mktemp -d)
trap 'rm -rf "$WORK_DIR"' EXIT

failures=0
pass() { echo "PASS: $1"; }
fail() { echo "FAIL: $1"; failures=$((failures + 1)); }

mkdir -p "$WORK_DIR/bin" "$WORK_DIR/compose"
cat > "$WORK_DIR/bin/docker" <<'EOF'
#!/usr/bin/env bash
echo "$*" >> "$DOCKER_CALLS_FILE"
if [[ "$*" == *" pull api" && "${FAKE_PULL_FAILS:-0}" == 1 ]]; then exit 1; fi
EOF
chmod +x "$WORK_DIR/bin/docker"

export PATH="$WORK_DIR/bin:$PATH"
export COMPOSE_DIR="$WORK_DIR/compose"
export DEPLOY_LOG="$WORK_DIR/deploys.log"
export DOCKER_CALLS_FILE="$WORK_DIR/docker-calls.log"

OLD_SHA=1111111111111111111111111111111111111111
NEW_SHA=2222222222222222222222222222222222222222

run() {
  set +e
  output=$("$@" 2>&1)
  status=$?
  set -e
}

reset() {
  printf 'POSTGRES_USER=calima\nBACKEND_IMAGE_TAG=%s\n' "$OLD_SHA" > "$COMPOSE_DIR/.env"
  : > "$DOCKER_CALLS_FILE"
  : > "$DEPLOY_LOG"
}

echo "== deploy.sh"

reset
run "$OPS_DIR/deploy.sh" "$NEW_SHA"
if [[ $status -eq 0 ]] && grep -qx "BACKEND_IMAGE_TAG=$NEW_SHA" "$COMPOSE_DIR/.env" &&
   grep -qx "POSTGRES_USER=calima" "$COMPOSE_DIR/.env" &&
   grep -q "pull api" "$DOCKER_CALLS_FILE" && grep -q "up -d api" "$DOCKER_CALLS_FILE" &&
   grep -q "deployed=$NEW_SHA previous=$OLD_SHA" "$DEPLOY_LOG"; then
  pass "deploys the new SHA, keeps the rest of .env, logs the previous SHA"
else
  fail "normal deploy (status=$status, output: $output)"
fi

reset
FAKE_PULL_FAILS=1 run "$OPS_DIR/deploy.sh" "$NEW_SHA"
if [[ $status -eq 1 ]] && grep -qx "BACKEND_IMAGE_TAG=$OLD_SHA" "$COMPOSE_DIR/.env" &&
   ! grep -q "up -d" "$DOCKER_CALLS_FILE" && [[ ! -s $DEPLOY_LOG ]]; then
  pass "a failed pull restores the old SHA and never touches the running API"
else
  fail "failed pull (status=$status, output: $output)"
fi

reset
printf 'POSTGRES_USER=calima\n' > "$COMPOSE_DIR/.env"
run "$OPS_DIR/deploy.sh" "$NEW_SHA"
if [[ $status -eq 0 ]] && grep -qx "BACKEND_IMAGE_TAG=$NEW_SHA" "$COMPOSE_DIR/.env" &&
   grep -q "previous=none" "$DEPLOY_LOG"; then
  pass "adds BACKEND_IMAGE_TAG to .env on the first deploy"
else
  fail "first deploy (status=$status, output: $output)"
fi

reset
for bad in "" "latest" "7281f0f" "ZZZZ111111111111111111111111111111111111"; do
  run "$OPS_DIR/deploy.sh" $bad
  if [[ $status -ne 2 || -s $DOCKER_CALLS_FILE ]]; then
    fail "rejects '$bad' (status=$status)"
    continue
  fi
done
grep -qx "BACKEND_IMAGE_TAG=$OLD_SHA" "$COMPOSE_DIR/.env" &&
  pass "rejects anything but a full 40-character SHA, without changing .env"

echo
if [[ $failures -gt 0 ]]; then
  echo "$failures test(s) failed"
  exit 1
fi
echo "All deploy tests passed"
