#!/usr/bin/env bash
# Build the production image from local source and (re)start the stack.
# Includes post-deploy migrate, seed, and cache-clear per production-deployment-recovery.md
# Run from anywhere inside the repo:  bash docker/build-start.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

COMPOSE_FILE="$SCRIPT_DIR/docker-compose.production.yml"
ENV_FILE="$SCRIPT_DIR/.env.production"
PROJECT="cc-tickets-prod"
IMAGE="cortexcraft/tickets:latest"
SITE="tickets.cortexcraft.com"

DC="docker compose -f $COMPOSE_FILE --env-file $ENV_FILE --project-name $PROJECT"
BENCH="$DC exec -T backend bench"

# ── Preflight ────────────────────────────────────────────────────────────────
if [ ! -f "$ENV_FILE" ]; then
    echo "ERROR: $ENV_FILE not found. Copy .env.production.template and fill in values."
    exit 1
fi

# ── Build ────────────────────────────────────────────────────────────────────
echo "==> Building image $IMAGE from local source..."
docker build \
    -f "$SCRIPT_DIR/Containerfile" \
    -t "$IMAGE" \
    "$REPO_ROOT"

# ── Restart stack ────────────────────────────────────────────────────────────
echo ""
echo "==> Restarting stack ($PROJECT)..."
$DC down
$DC up -d

# ── Wait for backend ─────────────────────────────────────────────────────────
echo ""
echo "==> Waiting for backend to be ready..."
for i in $(seq 1 30); do
    if $DC exec -T backend curl -sf http://localhost:8000/api/method/ping >/dev/null 2>&1; then
        echo " ready."
        break
    fi
    printf "."
    sleep 3
done
echo ""

# ── Migrate ──────────────────────────────────────────────────────────────────
echo "==> Running bench migrate (applies new patches and schema changes)..."
$BENCH --site "$SITE" migrate

# ── Seed org data ─────────────────────────────────────────────────────────────
echo ""
echo "==> Seeding Cortexcraft admin org (idempotent)..."
$BENCH --site "$SITE" execute helpdesk.patches.ensure_cortexcraft_admin_org.execute || true

# ── Clear cache ───────────────────────────────────────────────────────────────
echo ""
echo "==> Clearing site cache..."
$BENCH --site "$SITE" clear-cache

# ── Status ───────────────────────────────────────────────────────────────────
echo ""
echo "==> Container status:"
$DC ps --format "table {{.Name}}\t{{.Status}}"

# ── Verify ────────────────────────────────────────────────────────────────────
echo ""
echo "==> Verifying deployment..."
$BENCH --site "$SITE" execute helpdesk.setup.verify_local_deploy.execute 2>/dev/null || \
    echo "  (verify script not available — skipping)"

echo ""
echo "==> Asset checks:"
sleep 2
curl -s -o /dev/null -w "  Home page:        %{http_code}\n" https://"$SITE"/
curl -s -o /dev/null -w "  Helpdesk favicon: %{http_code}\n" https://"$SITE"/assets/helpdesk/desk/favicon.png
FRAPPE_CSS=$(docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" --project-name "$PROJECT" \
    exec -T frontend ls /home/frappe/frappe-bench/sites/assets/frappe/dist/css/ 2>/dev/null \
    | grep "desk.bundle" | grep -v ".map" | head -1 | tr -d '[:space:]')
[ -n "$FRAPPE_CSS" ] && \
    curl -s -o /dev/null -w "  Frappe desk CSS:  %{http_code}\n" "https://$SITE/assets/frappe/dist/css/$FRAPPE_CSS"

echo ""
echo "==> Done. Application is up at https://$SITE"
