#!/usr/bin/env bash
# Redeploy CortexCraft Tickets from local source after a git pull.
#
# Usage (from repo root):
#   git pull
#   bash docker/redeploy.sh
#
# Options:
#   SKIP_BUILD=1   — skip image rebuild (restart + migrate only)
#   SKIP_EMAIL=1   — skip Mailjet reconfiguration
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
COMPOSE_FILE="$SCRIPT_DIR/docker-compose.production.yml"
ENV_FILE="$SCRIPT_DIR/.env.production"
PROJECT="cc-tickets-prod"

cd "$REPO_ROOT"

# ── Sanity checks ─────────────────────────────────────────────────────────────
if [ ! -f "$ENV_FILE" ]; then
    echo "ERROR: $ENV_FILE not found."
    echo "  Copy docker/.env.production.template and fill in values."
    exit 1
fi

source "$ENV_FILE"
SITE="${SITE_NAME:-tickets.cortexcraft.com}"
IMAGE="${IMAGE:-cortexcraft/tickets:latest}"

COMPOSE=(docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" --project-name "$PROJECT")

bench_exec() {
    "${COMPOSE[@]}" exec -T backend bench --site "$SITE" "$@"
}

wait_for_backend() {
    echo "==> Waiting for backend (up to 5 min)..."
    for i in $(seq 1 60); do
        if "${COMPOSE[@]}" exec -T backend curl -sf -H "Host: $SITE" http://localhost:8000/api/method/ping >/dev/null 2>&1; then
            echo "    Backend ready (${i} × 5s)"
            return 0
        fi
        printf "."
        sleep 5
    done
    echo ""
    echo "ERROR: Backend did not respond after 5 minutes. Check logs:"
    echo "  docker logs ${PROJECT}-backend-1 --tail 30"
    exit 1
}

echo ""
echo "======================================================"
echo "  CortexCraft Tickets — Redeploy"
echo "  Site : $SITE"
echo "  Image: $IMAGE"
echo "======================================================"
echo ""

# ── 1. Tag existing image as backup ──────────────────────────────────────────
TIMESTAMP=$(date -u +%Y%m%dT%H%M%SZ)
if docker image inspect "$IMAGE" >/dev/null 2>&1; then
    BACKUP_TAG="${IMAGE%:*}:backup-${TIMESTAMP}"
    docker tag "$IMAGE" "$BACKUP_TAG"
    echo "==> Backup: $BACKUP_TAG"
    echo ""
fi

# ── 2. Build image ────────────────────────────────────────────────────────────
if [ "${SKIP_BUILD:-0}" != "1" ]; then
    echo "==> Building Docker image from local source..."
    docker build -f "$SCRIPT_DIR/Containerfile" -t "$IMAGE" "$REPO_ROOT"
    echo ""
else
    echo "==> SKIP_BUILD=1 — using existing image"
    echo ""
fi

# ── 3. Bring the stack down then back up ─────────────────────────────────────
echo "==> Restarting stack..."
"${COMPOSE[@]}" down
"${COMPOSE[@]}" up -d
echo ""

# ── 4. Fix /home/frappe/logs permissions (Frappe v16 writes here) ─────────
#    The logs-home Docker volume initialises as root; frappe user needs write access.
echo "==> Fixing log directory permissions..."
"${COMPOSE[@]}" exec -T --user root backend chown -R frappe:frappe /home/frappe/logs 2>/dev/null || true
echo ""

# ── 5. Wait for backend ───────────────────────────────────────────────────────
wait_for_backend
echo ""

# ── 6. Database migrations ────────────────────────────────────────────────────
echo "==> Running migrations..."
bench_exec migrate
echo ""

# ── 7. Build & sync assets ───────────────────────────────────────────────────
echo "==> Building frontend assets..."
bench_exec build --production
echo ""

echo "==> Syncing app assets into sites volume..."
"${COMPOSE[@]}" exec -T backend bash -s < "$SCRIPT_DIR/scripts/sync-assets-to-sites.sh"
echo ""

echo "==> Copying assets.json to site directory..."
"${COMPOSE[@]}" exec -T backend bash -c "
mkdir -p sites/$SITE/assets
cp sites/assets/assets.json sites/$SITE/assets/assets.json
"
echo ""

# ── 8. Email / Mailjet ────────────────────────────────────────────────────────
if [ "${SKIP_EMAIL:-0}" != "1" ]; then
    echo "==> Configuring email notifications..."
    bench_exec set-config mute_emails 0
    bench_exec execute helpdesk.setup.enable_email_notifications.execute
    echo "==> Configuring Mailjet outgoing email..."
    bench_exec execute helpdesk.setup.ensure_mailjet_outgoing.execute || \
        echo "    WARN: Mailjet setup failed — check MAILJET_* in .env.production"
    echo ""
fi

# ── 9. Clear cache ────────────────────────────────────────────────────────────
echo "==> Clearing cache..."
bench_exec clear-cache
bench_exec clear-website-cache
echo ""

# ── 10. Restart services ──────────────────────────────────────────────────────
echo "==> Restarting app services..."
"${COMPOSE[@]}" restart backend websocket worker-default worker-short worker-long scheduler
echo ""

# ── 11. Restart frontend last (forces nginx to re-resolve backend DNS) ────────
echo "==> Restarting nginx (refreshing backend DNS)..."
"${COMPOSE[@]}" restart frontend
sleep 5
echo ""

# ── 12. Smoke checks ──────────────────────────────────────────────────────────
echo "==> Smoke checks..."
LOCAL_PORT="${HTTP_PORT:-8881}"
CHECKS_PASSED=0

for path in /api/method/ping /login /helpdesk/; do
    CODE=$(curl -sf -o /dev/null -w "%{http_code}" "http://127.0.0.1:${LOCAL_PORT}${path}" 2>/dev/null || echo "000")
    if [ "$CODE" = "200" ]; then
        echo "  OK   http://127.0.0.1:${LOCAL_PORT}${path}"
        CHECKS_PASSED=$((CHECKS_PASSED + 1))
    else
        echo "  FAIL http://127.0.0.1:${LOCAL_PORT}${path} → HTTP $CODE"
    fi
done

PUBLIC="https://${SITE}"
CODE=$(curl -sf -o /dev/null -w "%{http_code}" --max-time 10 "${PUBLIC}/api/method/ping" 2>/dev/null || echo "000")
if [ "$CODE" = "200" ]; then
    echo "  OK   ${PUBLIC} (public)"
    CHECKS_PASSED=$((CHECKS_PASSED + 1))
else
    echo "  WARN ${PUBLIC} → HTTP $CODE (Apache/DNS?)"
fi

echo ""
echo "======================================================"
echo "  Redeploy complete — $CHECKS_PASSED/4 checks passed"
echo "  Backup image: ${IMAGE%:*}:backup-${TIMESTAMP}"
echo ""
echo "  App:    https://${SITE}/helpdesk/"
echo "  Portal: https://${SITE}/ticket_hub/"
echo "======================================================"
echo ""
"${COMPOSE[@]}" ps --format "table {{.Name}}\t{{.Status}}"
