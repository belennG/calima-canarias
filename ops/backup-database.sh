#!/usr/bin/env bash
# Nightly database backup on the droplet, called by cron (see ops/crontab).
#
# Writes a compressed pg_dump to BACKUP_DIR and keeps the newest KEEP_BACKUPS files.
# A copy on the droplet does not survive losing the droplet, so ops/mac/pull-backup.sh
# copies the newest one to the maintainer's Mac every day.

set -euo pipefail

COMPOSE_DIR=${COMPOSE_DIR:-/root/calima-canarias}
BACKUP_DIR=${BACKUP_DIR:-/root/backups}
KEEP_BACKUPS=${KEEP_BACKUPS:-7}

log() {
  echo "$(date -u '+%Y-%m-%d %H:%M:%S') [backup-database] $*"
}

cd "$COMPOSE_DIR"
mkdir -p "$BACKUP_DIR"

target="$BACKUP_DIR/calima-$(date -u '+%Y-%m-%d').dump"
partial="$target.part"

# --format=custom is compressed and restores with pg_restore. The variables are
# expanded inside the db container, where its own environment defines them.
docker compose -f docker-compose.prod.yml exec -T db \
  sh -c 'pg_dump --format=custom --username="$POSTGRES_USER" --dbname="$POSTGRES_DB"' \
  > "$partial"
mv "$partial" "$target"
log "wrote $target ($(du -h "$target" | cut -f1))"

# Keep only the newest KEEP_BACKUPS dumps.
ls -1t "$BACKUP_DIR"/calima-*.dump | tail -n +"$((KEEP_BACKUPS + 1))" | while read -r old; do
  rm -f "$old"
  log "removed $old"
done
