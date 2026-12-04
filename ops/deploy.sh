#!/usr/bin/env bash
# Deploys (or rolls back to) one backend image built by CI, identified by its commit SHA.
#
# Usage: deploy.sh <commit-sha>
#
# It writes the SHA into BACKEND_IMAGE_TAG in .env, pulls that image, recreates the API
# container, and appends a line to the deploy log with the previous SHA, so a rollback
# is just `deploy.sh <previous sha>`.

set -euo pipefail

# Defaults are the droplet's; the environment overrides them in ops/tests/.
COMPOSE_DIR=${COMPOSE_DIR:-/root/calima-canarias}
DEPLOY_LOG=${DEPLOY_LOG:-/root/deploys.log}

new_tag="${1:-}"
# CI tags every image with the full 40-character commit SHA (github.sha).
if [[ ! $new_tag =~ ^[0-9a-f]{40}$ ]]; then
  echo "Usage: $0 <full 40-character commit SHA>" >&2
  exit 2
fi

cd "$COMPOSE_DIR"
env_file="$COMPOSE_DIR/.env"
previous_tag=$(sed -n 's/^BACKEND_IMAGE_TAG=//p' "$env_file")

compose() {
  docker compose -f "$COMPOSE_DIR/docker-compose.prod.yml" "$@"
}

if [[ -n $previous_tag ]]; then
  sed -i.bak "s/^BACKEND_IMAGE_TAG=.*/BACKEND_IMAGE_TAG=$new_tag/" "$env_file"
else
  echo "BACKEND_IMAGE_TAG=$new_tag" >> "$env_file"
fi

# Pull first: if the image doesn't exist (a typo, or CI hasn't published it yet), stop
# here and put the old tag back, before the running API is touched.
if ! compose pull api; then
  if [[ -n $previous_tag ]]; then
    sed -i.bak "s/^BACKEND_IMAGE_TAG=.*/BACKEND_IMAGE_TAG=$previous_tag/" "$env_file"
  else
    sed -i.bak "/^BACKEND_IMAGE_TAG=/d" "$env_file"
  fi
  echo "Could not pull image $new_tag; nothing was deployed." >&2
  exit 1
fi

compose up -d api
echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ') deployed=$new_tag previous=${previous_tag:-none}" >> "$DEPLOY_LOG"
echo "Deployed $new_tag (previous: ${previous_tag:-none}). Roll back with: $0 ${previous_tag:-<sha>}"
