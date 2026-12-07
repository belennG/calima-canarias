#!/usr/bin/env bash
# Runs one ingestion job on the droplet, called by cron (see ops/crontab).
#
# Usage: run-ingestion.sh eea|cams|detect
#
# Every memory-heavy step takes the same lock file, so two of them never run at the
# same time. Each step starts its own Python process (a `docker compose run` container)
# beside the API and Postgres on a 1 GB droplet, and two at once is what ran the
# machine out of memory - see docs/incidents/2026-12-03-api-out-of-memory.md.

set -euo pipefail

# Defaults are the droplet's; the environment overrides them in ops/tests/.
COMPOSE_DIR=${COMPOSE_DIR:-/root/calima-canarias}
LOCK_FILE=${LOCK_FILE:-/var/lock/calima-ingestion.lock}
# An EEA run holds the lock for about 3 minutes, so 30 minutes is a generous wait.
CAMS_LOCK_WAIT_SECONDS=${CAMS_LOCK_WAIT_SECONDS:-1800}
DETECT_LOCK_WAIT_SECONDS=${DETECT_LOCK_WAIT_SECONDS:-1800}

log() {
  echo "$(date -u '+%Y-%m-%d %H:%M:%S') [run-ingestion] $*"
}

ingest() {
  docker compose -f "$COMPOSE_DIR/docker-compose.prod.yml" run --rm api uv run calima-ingest "$@"
}

cd "$COMPOSE_DIR"

# File descriptor 9 stays open on the lock file for the rest of this script, and is
# inherited by the commands it starts, so the lock is held until the job is done.
exec 9>"$LOCK_FILE"

case "${1:-}" in
  eea)
    # Skip rather than wait: each run re-reads every station's full up-to-date file,
    # so the next hourly run catches up on anything this one would have added.
    if ! flock --nonblock 9; then
      log "eea: skipped, another ingestion step is still running"
      exit 0
    fi
    log "eea: started"
    ingest download-measurements-up-to-date
    ingest measurements-up-to-date
    log "eea: finished"
    ;;
  cams)
    # The download runs outside the lock: it mostly waits in the Copernicus queue,
    # which can take hours (see the 2026-12-02 CAMS cron entry in docs/decisions.md),
    # and holding the lock that long would skip every hourly EEA run meanwhile.
    log "cams: download started"
    ingest download-cams-latest
    # Processing does need the lock. Wait rather than skip: CAMS runs once a day, and a
    # skipped run would hold the day's forecasts back until tomorrow's run reads the
    # file (cams-forecasts processes every downloaded file, not just the newest).
    if ! flock --wait "$CAMS_LOCK_WAIT_SECONDS" 9; then
      log "cams: gave up after waiting ${CAMS_LOCK_WAIT_SECONDS}s for the lock"
      exit 1
    fi
    log "cams: processing started"
    ingest cams-forecasts
    # The verification metrics compare these forecasts with the measurements, so they
    # are recomputed here, once a day, while the lock is still held.
    ingest compute-verification
    log "cams: finished"
    ;;
  detect)
    # Once a day: episodes are built from daily means, so running it more often would not
    # change them. Wait rather than skip, like CAMS, or the episode list falls a day behind.
    if ! flock --wait "$DETECT_LOCK_WAIT_SECONDS" 9; then
      log "detect: gave up after waiting ${DETECT_LOCK_WAIT_SECONDS}s for the lock"
      exit 1
    fi
    log "detect: started"
    ingest detect-episodes
    log "detect: finished"
    ;;
  *)
    echo "Usage: $0 eea|cams|detect" >&2
    exit 2
    ;;
esac
