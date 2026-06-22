#!/usr/bin/env bash
# Full production deploy: build image, start stack, migrate, sync assets, verify.
# Run from repo root on the Docker host:
#
#   bash docker/scripts/full-deploy.sh
#
# Skips image rebuild when SKIP_BUILD=1:
#   SKIP_BUILD=1 bash docker/scripts/full-deploy.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
COMPOSE_FILE="$REPO_ROOT/docker/docker-compose.production.yml"
ENV_FILE="$REPO_ROOT/docker/.env.production"
PROJECT="cc-tickets-prod"
SITE="${SITE_NAME:-tickets.cortexcraft.com}"

COMPOSE=(docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" --project-name "$PROJECT")

if [ ! -f "$ENV_FILE" ]; then
    echo "ERROR: $ENV_FILE not found. Copy docker/.env.production.template and fill in values."
    exit 1
fi

# shellcheck source=/dev/null
source "$ENV_FILE"
SITE="${SITE_NAME:-$SITE}"

echo "=== CC-Tickets full deploy (site: $SITE) ==="

if [ "${SKIP_BUILD:-0}" != "1" ]; then
    echo "==> Building image..."
    docker build -f "$REPO_ROOT/docker/Containerfile" -t "${IMAGE:-cortexcraft/tickets:latest}" "$REPO_ROOT"

    echo "==> Restarting stack..."
    "${COMPOSE[@]}" down
    "${COMPOSE[@]}" up -d

    echo "==> Waiting for backend..."
    for i in $(seq 1 30); do
        if "${COMPOSE[@]}" exec -T backend curl -sf http://localhost:8000/api/method/ping >/dev/null 2>&1; then
            break
        fi
        printf "."
        sleep 2
    done
    echo ""
else
    echo "==> SKIP_BUILD=1 — recreating app containers only..."
    "${COMPOSE[@]}" up -d --force-recreate \
        backend websocket worker-default worker-short worker-long scheduler frontend
    sleep 5
fi

echo "==> Migrate: $SITE"
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" migrate

echo "==> Ensure tenancy custom fields (idempotent)..."
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" execute helpdesk.patches.add_cc_organization_tenancy.execute || true
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" execute helpdesk.patches.add_cc_project_tenancy.execute || true
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" execute helpdesk.patches.add_cc_contact_tenancy.execute || true
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" migrate

echo "==> Build all app assets (updates sites/assets/assets.json)..."
"${COMPOSE[@]}" exec -T backend bench build --production

echo "==> Sync app assets into sites volume (run AFTER bench build to overwrite symlinks nginx cannot follow)..."
"${COMPOSE[@]}" exec -T backend bash -s < "$REPO_ROOT/docker/scripts/sync-assets-to-sites.sh"

echo "==> Copy assets.json to site directory..."
"${COMPOSE[@]}" exec -T backend bash -c "
mkdir -p sites/$SITE/assets
cp sites/assets/assets.json sites/$SITE/assets/assets.json
"

DEPLOY_VERSION="$(date -u +%Y%m%dT%H%M%SZ)"
echo "==> Stamp deploy asset version: $DEPLOY_VERSION"
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" set-config deploy_asset_version "$DEPLOY_VERSION"

echo "==> Clear cache..."
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" clear-cache
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" clear-website-cache

echo "==> Restart web services..."
"${COMPOSE[@]}" restart backend websocket frontend worker-default worker-short worker-long

echo "==> Verify assets are served by nginx..."
HTTP_PORT="${HTTP_PORT:-8881}"
"${COMPOSE[@]}" exec -T backend python3 - <<'PY' | while read -r path; do
import json
from pathlib import Path
assets = json.loads(Path("/home/frappe/frappe-bench/sites/assets/assets.json").read_text())
for key in ("website.bundle.css", "frappe-web.bundle.js"):
    url = assets.get(key, "")
    if url.startswith("/assets/"):
        print(url[len("/assets/"):])
PY
  code="$(curl -sf -o /dev/null -w '%{http_code}' "http://127.0.0.1:${HTTP_PORT}/assets/${path}" 2>/dev/null || echo "000")"
  if [ "$code" != "200" ]; then
    echo "ERROR: asset 404 — /assets/${path} (HTTP ${code})"
    exit 1
  fi
  echo "  OK /assets/${path}"
done

if ! curl -sf "http://127.0.0.1:${HTTP_PORT}/login" | grep -q 'frappe-web.bundle'; then
  echo "ERROR: /login HTML missing frappe-web.bundle reference"
  exit 1
fi
echo "  OK /login references frappe-web.bundle"

echo "==> Verify..."
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" execute helpdesk.setup.verify_local_deploy.execute

echo ""
echo "=== Deploy complete ==="
echo "  TicketFlow: https://$SITE/ticket_hub/"
echo "  Desk:       https://$SITE/helpdesk/"
echo "  Local:      http://localhost:${HTTP_PORT:-8881}/ticket_hub/"
echo ""
"${COMPOSE[@]}" ps --format "table {{.Name}}\t{{.Status}}"
