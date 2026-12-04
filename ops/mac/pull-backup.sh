#!/usr/bin/env bash
# Copies the droplet's newest database backup to this Mac, called daily by launchd
# (see com.calima-canarias.pull-backup.plist). Keeps the newest KEEP_BACKUPS copies.
#
# Runs with nobody at the keyboard, so the SSH key must log in without a passphrase
# prompt (or with the passphrase stored in the macOS Keychain).

set -euo pipefail

DROPLET=${DROPLET:-root@api.estudiombg.es}
REMOTE_DIR=${REMOTE_DIR:-/root/backups}
LOCAL_DIR=${LOCAL_DIR:-$HOME/Backups/calima-canarias}
KEEP_BACKUPS=${KEEP_BACKUPS:-7}

log() {
  echo "$(date '+%Y-%m-%d %H:%M:%S') [pull-backup] $*"
}

mkdir -p "$LOCAL_DIR"

# BatchMode: fail instead of waiting for a password nobody will type.
newest=$(ssh -o BatchMode=yes -o ConnectTimeout=20 "$DROPLET" "ls -1t $REMOTE_DIR/calima-*.dump | head -n 1")
if [[ -z "$newest" ]]; then
  log "no backup found in $DROPLET:$REMOTE_DIR"
  exit 1
fi
name=$(basename "$newest")

if [[ -f "$LOCAL_DIR/$name" ]]; then
  log "already have $name"
  exit 0
fi

scp -o BatchMode=yes -o ConnectTimeout=20 "$DROPLET:$newest" "$LOCAL_DIR/$name.part"
mv "$LOCAL_DIR/$name.part" "$LOCAL_DIR/$name"
log "copied $name ($(du -h "$LOCAL_DIR/$name" | cut -f1))"

ls -1t "$LOCAL_DIR"/calima-*.dump | tail -n +"$((KEEP_BACKUPS + 1))" | while read -r old; do
  rm -f "$old"
  log "removed $(basename "$old")"
done
