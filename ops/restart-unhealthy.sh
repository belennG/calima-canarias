#!/usr/bin/env bash
# Restarts the API container when Docker marks it unhealthy, called by cron every 5
# minutes (see ops/crontab).
#
# The `restart: unless-stopped` policy only acts when a container exits. A frozen API
# (alive, but not answering) never exits, so it would stay frozen. The image's health
# check (backend/Dockerfile: every 30s, 3 retries) already marks that state as
# `unhealthy`; this script is what acts on it. Background:
# docs/incidents/2026-12-03-api-out-of-memory.md.

set -euo pipefail

# Defaults are the droplet's; the environment overrides them in ops/tests/.
COMPOSE_DIR=${COMPOSE_DIR:-/root/calima-canarias}

log() {
  echo "$(date -u '+%Y-%m-%d %H:%M:%S') [restart-unhealthy] $*"
}

cd "$COMPOSE_DIR"

container_id=$(docker compose -f docker-compose.prod.yml ps --quiet api)
if [[ -z "$container_id" ]]; then
  # Not running at all: the restart policy and the uptime check cover that case.
  log "api container not found, nothing to do"
  exit 0
fi

health=$(docker inspect --format '{{.State.Health.Status}}' "$container_id")
if [[ "$health" == "unhealthy" ]]; then
  log "api is unhealthy, restarting it"
  docker restart "$container_id" > /dev/null
  log "api restarted"
fi
