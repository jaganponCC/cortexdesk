#!/usr/bin/env bash
# Sync production with local Docker behaviour (full deploy + parity steps).
#
# Run on the Docker host (100.117.204.91) from the repo root:
#
#   git pull
#   bash docker/scripts/sync-local-to-production.sh
#
# Options (environment variables):
#   SKIP_GIT_PULL=1     — do not run git pull
#   SKIP_BUILD=1        — passed to full-deploy.sh (migrate only, no image rebuild)
#   FIRST_SITE=1        — run create-site.sh before deploy (brand-new production only)
#   SKIP_EMAIL_SETUP=1  — skip mute_emails + enable_email_notifications
#
# After this script: set MAILJET_* in docker/.env.production (see docs/production-setup-guide.md).
# Apache WebSocket rules: docker/apache/tickets.cortexcraft.com-le-ssl.conf on 59.92.225.218
#
# See docs/production-setup-guide.md
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
COMPOSE_FILE="$REPO_ROOT/docker/docker-compose.production.yml"
ENV_FILE="$REPO_ROOT/docker/.env.production"
PROJECT="cc-tickets-prod"

cd "$REPO_ROOT"

if [ ! -f "$ENV_FILE" ]; then
    echo "ERROR: $ENV_FILE not found."
    echo "  cp docker/.env.production.template docker/.env.production"
    echo "  Edit MARIADB_ROOT_PASSWORD, ADMIN_PASSWORD, SITE_NAME, HTTP_PORT=8881, SOCKETIO_PORT=9000"
    exit 1
fi

# shellcheck source=/dev/null
source "$ENV_FILE"
SITE="${SITE_NAME:-tickets.cortexcraft.com}"

COMPOSE=(docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" --project-name "$PROJECT")

bench_exec() {
    "${COMPOSE[@]}" exec -T backend bench --site "$SITE" "$@"
}

echo "=============================================="
echo " CC-Tickets: local → production sync"
echo " Site: $SITE"
echo " Repo: $REPO_ROOT"
echo "=============================================="
echo ""

# ── 0. Latest code ───────────────────────────────────────────────────────────
if [ "${SKIP_GIT_PULL:-0}" != "1" ]; then
    if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        echo "==> git pull"
        git pull --ff-only || git pull
        echo ""
    else
        echo "WARN: not a git repo — skipping git pull"
        echo ""
    fi
else
    echo "==> SKIP_GIT_PULL=1"
    echo ""
fi

# ── 1. First-time site (optional) ────────────────────────────────────────────
if [ "${FIRST_SITE:-0}" = "1" ]; then
    echo "==> FIRST_SITE=1 — creating Frappe site..."
    "${COMPOSE[@]}" up -d mariadb redis-cache redis-queue redis-socketio
    sleep 10
    "${COMPOSE[@]}" exec -T backend bash docker/scripts/create-site.sh
    echo ""
fi

# ── 2. Full deploy (build, migrate, assets, verify) ─────────────────────────
echo "==> Running full-deploy.sh..."
SKIP_BUILD="${SKIP_BUILD:-0}" bash "$SCRIPT_DIR/full-deploy.sh"
echo ""

# ── 3. Production org + permissions (local uses FireControl seed) ─────────
echo "==> Ensure Cortexcraft org + Administrator membership..."
bench_exec execute helpdesk.patches.ensure_cortexcraft_admin_org.execute
echo ""

echo "==> Ensure CC Project/Organization role read permissions..."
bench_exec execute helpdesk.patches.ensure_cc_role_read_permissions.execute || true
bench_exec migrate
echo ""

# ── 4. Site config parity with local (email + scripts) ─────────────────────
if [ "${SKIP_EMAIL_SETUP:-0}" != "1" ]; then
    echo "==> Site config: mute_emails=0, server_script_enabled=1"
    bench_exec set-config mute_emails 0
    bench_exec set-config server_script_enabled 1
    WORKSPACE_SUFFIX="${WORKSPACE_HOST_SUFFIX:-helpdesk.cortexcraft.com}"
    echo "==> Site config: workspace_host_suffix=${WORKSPACE_SUFFIX}, ticket_hub_use_workspace_hosts=1"
    bench_exec set-config workspace_host_suffix "$WORKSPACE_SUFFIX"
    bench_exec set-config ticket_hub_use_workspace_hosts 1
    echo "==> Enable HD email notification flags..."
    bench_exec execute helpdesk.setup.enable_email_notifications.execute
    echo "==> Configure Mailjet outgoing (skipped if MAILJET_* unset)..."
    bench_exec execute helpdesk.setup.ensure_mailjet_outgoing.execute || true
    echo ""
else
    echo "==> SKIP_EMAIL_SETUP=1"
    echo ""
fi

# ── 5. Final cache + verify ─────────────────────────────────────────────────
echo "==> Clear cache..."
bench_exec clear-cache
echo ""

echo "==> Final verify..."
bench_exec execute helpdesk.setup.verify_local_deploy.execute
echo ""

# ── 6. External smoke checks (best-effort) ─────────────────────────────────
echo "=============================================="
echo " Manual steps (cannot be automated here)"
echo "=============================================="
echo " 1. Set MAILJET_* in docker/.env.production (or site config); sync runs ensure_mailjet_outgoing"
echo " 2. Login as Administrator → Organisations → Enter Cortexcraft workspace"
echo " 3. Apache (59.92.225.218): wildcard *.helpdesk.cortexcraft.com + SSL vhost"
echo "    WebSocket → ws://100.117.204.91:9000  |  polling → :8881"
echo ""

if command -v curl >/dev/null 2>&1; then
    echo "==> Smoke checks..."
    LOCAL_URL="http://127.0.0.1:${HTTP_PORT:-8881}/api/method/ping"
    if curl -sf "$LOCAL_URL" >/dev/null 2>&1; then
        echo "  OK  backend ping (localhost:${HTTP_PORT:-8881})"
    else
        echo "  WARN backend ping failed: $LOCAL_URL"
    fi

    PUBLIC_BASE="https://${SITE}"
    if curl -sf --max-time 10 "${PUBLIC_BASE}/helpdesk/" -o /dev/null 2>&1; then
        echo "  OK  ${PUBLIC_BASE}/helpdesk/"
    else
        echo "  WARN could not reach ${PUBLIC_BASE}/helpdesk/ (Apache/DNS?)"
    fi

    POLL=$(curl -sf --max-time 10 "${PUBLIC_BASE}/socket.io/?EIO=4&transport=polling" 2>/dev/null | head -c 120 || true)
    if echo "$POLL" | grep -q sid; then
        echo "  OK  Socket.IO polling (public URL)"
    else
        echo "  WARN Socket.IO polling — check Apache + SOCKETIO_PORT=9000"
    fi
    echo ""
fi

echo "=============================================="
echo " Sync complete"
echo "   App: https://${SITE}/helpdesk/"
echo "   Docs: docs/production-setup-guide.md"
echo "=============================================="
"${COMPOSE[@]}" ps --format "table {{.Name}}\t{{.Status}}"
