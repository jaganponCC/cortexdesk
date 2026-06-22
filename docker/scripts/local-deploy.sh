#!/usr/bin/env bash
# Local Docker deploy: sync source, build ticket-hub, migrate, verify.
set -euo pipefail

BENCH_DIR="${BENCH_DIR:-/home/frappe/bench-volume/frappe-bench}"
SRC_DIR="${SRC_DIR:-/mnt/cc-tickets-src}"
SITE="${SITE:-helpdesk.localhost}"

cd "$BENCH_DIR"

echo "==> Overlay source from $SRC_DIR..."
if command -v rsync >/dev/null 2>&1; then
  rsync -a \
    --exclude '.git' \
    --exclude 'node_modules' \
    --exclude 'desk/node_modules' \
    --exclude 'ticket-hub/node_modules' \
    --exclude 'helpdesk/public/ticket_hub' \
    "$SRC_DIR/" apps/helpdesk/
else
  (cd "$SRC_DIR" && tar \
    --exclude=.git \
    --exclude=node_modules \
    --exclude=desk/node_modules \
    --exclude=ticket-hub/node_modules \
    --exclude=helpdesk/public/ticket_hub \
    -cf - .) | (cd apps/helpdesk && tar xf -)
fi

echo "==> Build ticket-hub..."
cd apps/helpdesk/ticket-hub
npm install
npm run build

echo "==> Migrate $SITE..."
cd "$BENCH_DIR"
bench --site "$SITE" migrate

echo "==> Ensure tenancy custom fields..."
bench --site "$SITE" execute helpdesk.patches.add_cc_organization_tenancy.execute || true
bench --site "$SITE" execute helpdesk.patches.add_cc_project_tenancy.execute || true
bench --site "$SITE" execute helpdesk.patches.add_cc_contact_tenancy.execute || true
bench --site "$SITE" execute helpdesk.patches.add_ticketflow_metadata_fields.execute || true
bench --site "$SITE" execute helpdesk.patches.ensure_cortexcraft_admin_org.execute || true

echo "==> Build helpdesk assets..."
bench build --production

echo "==> Clear cache..."
bench --site "$SITE" clear-cache

echo "==> Verify deploy..."
bench --site "$SITE" execute helpdesk.setup.verify_local_deploy.execute

echo "=== Local deploy complete ==="
