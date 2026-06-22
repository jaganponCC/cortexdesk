#!/usr/bin/env bash
# TicketFlow production deploy with pre-flight checks and post-deploy smoke hints.
# Wraps full-deploy.sh and adds TicketFlow-specific verification.
#
# Usage (from repo root):
#   bash docker/scripts/ticketflow-deploy.sh
#   SKIP_BUILD=1 bash docker/scripts/ticketflow-deploy.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ENV_FILE="$REPO_ROOT/docker/.env.production"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: Missing $ENV_FILE — copy docker/.env.production.template first."
  exit 1
fi

# shellcheck source=/dev/null
source "$ENV_FILE"
SITE="${SITE_NAME:-tickets.cortexcraft.com}"
COMPOSE_FILE="$REPO_ROOT/docker/docker-compose.production.yml"
PROJECT="${COMPOSE_PROJECT_NAME:-cc-tickets-prod}"
COMPOSE=(docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" --project-name "$PROJECT")

echo "=== TicketFlow deploy pre-flight ==="
echo "Site: $SITE"

if [ ! -f "$REPO_ROOT/ticket-hub/package.json" ]; then
  echo "ERROR: ticket-hub sources missing"
  exit 1
fi

echo "==> Running full deploy pipeline..."
bash "$SCRIPT_DIR/full-deploy.sh"

echo ""
echo "=== TicketFlow post-deploy checks ==="

echo "==> Verify tenancy + assets..."
"${COMPOSE[@]}" exec -T backend bench --site "$SITE" execute helpdesk.setup.verify_local_deploy.execute

echo "==> HTTP checks (from frontend container)..."
FRONTEND="${COMPOSE[@]} exec -T frontend"
$FRONTEND curl -sfI "https://${SITE}/ticket_hub/" | head -n1 || echo "WARN: ticket_hub HTTP check failed"
$FRONTEND curl -sfI "https://${SITE}/login" | head -n1 || echo "WARN: login HTTP check failed"

cat <<EOF

=== TicketFlow deploy complete ===

Manual smoke (recommended):
  1. Open https://${SITE}/login → sign in → lands on /ticket_hub/
  2. Settings → Email notifications (panels load)
  3. Settings → Email accounts (list loads)
  4. Settings → SLA escalation (recipients grid)
  5. Tickets list + create ticket

Automated smoke (on CI runner or dev machine with site URL):
  cd ticket-hub
  cp e2e/.env.example e2e/.env
  # set E2E_BASE_URL=https://${SITE}/ticket_hub
  npm ci && npx playwright install chromium
  npm run test:smoke

Docs: docs/ticketflow-setup.md
EOF
