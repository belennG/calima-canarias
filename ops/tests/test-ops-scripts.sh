#!/usr/bin/env bash
# Tests for ops/run-ingestion.sh and ops/log-memory.sh.
#
# Needs Linux (flock, /proc), so it runs in CI on ubuntu-latest. `docker` is replaced
# by a fake that records each call and returns straight away, so no container ever
# starts; another ingestion step is simulated by holding the same lock file.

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
echo "$(date +%s.%N) $*" >> "$DOCKER_CALLS_FILE"
# Answers the two questions restart-unhealthy.sh asks; every other call prints nothing.
case "$*" in
  *"ps --quiet api"*) echo "${FAKE_API_CONTAINER_ID:-}" ;;
  "inspect "*) echo "${FAKE_API_HEALTH:-healthy}" ;;
esac
EOF
chmod +x "$WORK_DIR/bin/docker"

export PATH="$WORK_DIR/bin:$PATH"
export COMPOSE_DIR="$WORK_DIR/compose"
export LOCK_FILE="$WORK_DIR/ingestion.lock"
export DOCKER_CALLS_FILE="$WORK_DIR/docker-calls.log"

# Runs a command, keeping its combined output and exit status instead of letting
# `set -e` stop the tests.
run() {
  set +e
  output=$("$@" 2>&1)
  status=$?
  set -e
}

reset_docker_calls() { : > "$DOCKER_CALLS_FILE"; }
docker_call_count() { wc -l < "$DOCKER_CALLS_FILE" | tr -d ' '; }
docker_call() { sed -n "${1}p" "$DOCKER_CALLS_FILE"; }
docker_call_time() { docker_call "$1" | cut -d' ' -f1; }

# Holds the lock in the background, like another ingestion step that is still running,
# and returns once it is actually held.
hold_lock_for_seconds() {
  flock "$LOCK_FILE" sleep "$1" &
  while flock --nonblock "$LOCK_FILE" true; do sleep 0.05; done
}

echo "== run-ingestion.sh"

reset_docker_calls
run "$OPS_DIR/run-ingestion.sh" eea
if [[ $status -eq 0 && $(docker_call_count) -eq 2 &&
      $(docker_call 1) == *"run --rm api uv run calima-ingest download-measurements-up-to-date" &&
      $(docker_call 2) == *"run --rm api uv run calima-ingest measurements-up-to-date" ]]; then
  pass "eea runs download, then upsert, when the lock is free"
else
  fail "eea with a free lock (status=$status, calls: $(cat "$DOCKER_CALLS_FILE"))"
fi

reset_docker_calls
hold_lock_for_seconds 2
run "$OPS_DIR/run-ingestion.sh" eea
wait
if [[ $status -eq 0 && $(docker_call_count) -eq 0 && $output == *"eea: skipped"* ]]; then
  pass "eea skips, without failing, when another step holds the lock"
else
  fail "eea with a held lock (status=$status, output: $output)"
fi

reset_docker_calls
hold_lock_for_seconds 2
CAMS_LOCK_WAIT_SECONDS=10 run "$OPS_DIR/run-ingestion.sh" cams
wait
waited_seconds=$(awk -v start="$(docker_call_time 1)" -v end="$(docker_call_time 2)" 'BEGIN { print int(end - start) }')
if [[ $status -eq 0 && $(docker_call_count) -eq 3 &&
      $(docker_call 1) == *"calima-ingest download-cams-latest" &&
      $(docker_call 2) == *"calima-ingest cams-forecasts" &&
      $(docker_call 3) == *"calima-ingest compute-verification" && $waited_seconds -ge 1 ]]; then
  pass "cams downloads without the lock, then waits for it before processing and verification"
else
  fail "cams waiting for the lock (status=$status, waited=${waited_seconds}s, calls: $(cat "$DOCKER_CALLS_FILE"))"
fi

reset_docker_calls
hold_lock_for_seconds 4
CAMS_LOCK_WAIT_SECONDS=1 run "$OPS_DIR/run-ingestion.sh" cams
wait
if [[ $status -eq 1 && $(docker_call_count) -eq 1 && $output == *"cams: gave up"* ]]; then
  pass "cams fails, without processing, when the lock is never released"
else
  fail "cams giving up (status=$status, output: $output)"
fi

reset_docker_calls
hold_lock_for_seconds 1
DETECT_LOCK_WAIT_SECONDS=10 run "$OPS_DIR/run-ingestion.sh" detect
wait
if [[ $status -eq 0 && $(docker_call_count) -eq 1 &&
      $(docker_call 1) == *"run --rm api uv run calima-ingest detect-episodes" ]]; then
  pass "detect waits for the lock, then runs detection"
else
  fail "detect with a held lock (status=$status, calls: $(cat "$DOCKER_CALLS_FILE"))"
fi

run "$OPS_DIR/run-ingestion.sh" something-else
if [[ $status -eq 2 && $output == *"Usage:"* ]]; then
  pass "an unknown job name prints usage and exits 2"
else
  fail "unknown job name (status=$status, output: $output)"
fi

echo "== log-memory.sh"

export LOG_FILE="$WORK_DIR/memory.log"
"$OPS_DIR/log-memory.sh"
"$OPS_DIR/log-memory.sh"
line_pattern='^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z available_mb=[0-9]+ swap_used_mb=[0-9]+ pages_swapped_in=[0-9]+ pages_swapped_out=[0-9]+$'
if [[ $(wc -l < "$LOG_FILE") -eq 2 ]] && ! grep -Evq "$line_pattern" "$LOG_FILE"; then
  pass "each run appends one well-formed line"
else
  fail "log-memory lines: $(cat "$LOG_FILE")"
fi

echo "== restart-unhealthy.sh"

reset_docker_calls
FAKE_API_CONTAINER_ID=abc123 FAKE_API_HEALTH=healthy run "$OPS_DIR/restart-unhealthy.sh"
if [[ $status -eq 0 && $(docker_call_count) -eq 2 && -z $output ]]; then
  pass "a healthy api is left alone, and nothing is logged"
else
  fail "healthy api (status=$status, output: $output, calls: $(cat "$DOCKER_CALLS_FILE"))"
fi

reset_docker_calls
FAKE_API_CONTAINER_ID=abc123 FAKE_API_HEALTH=unhealthy run "$OPS_DIR/restart-unhealthy.sh"
if [[ $status -eq 0 && $(docker_call 3) == *"restart abc123" && $output == *"api restarted"* ]]; then
  pass "an unhealthy api is restarted, and the restart is logged"
else
  fail "unhealthy api (status=$status, output: $output, calls: $(cat "$DOCKER_CALLS_FILE"))"
fi

reset_docker_calls
FAKE_API_CONTAINER_ID= run "$OPS_DIR/restart-unhealthy.sh"
if [[ $status -eq 0 && $(docker_call_count) -eq 1 && $output == *"not found"* ]]; then
  pass "a missing api container is logged, without failing"
else
  fail "missing api (status=$status, output: $output)"
fi

echo
if [[ $failures -gt 0 ]]; then
  echo "$failures test(s) failed"
  exit 1
fi
echo "All ops tests passed"
