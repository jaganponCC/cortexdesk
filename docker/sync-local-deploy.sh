#!/bin/bash
# Sync host repo into local Docker bench, migrate, rebuild desk, verify.
# Run from host:
#   docker compose exec frappe bash /workspace/sync-local-deploy.sh
set -e

BENCH=/home/frappe/frappe-bench
SRC=/mnt/cc-tickets-src
SITE="${SITE:-helpdesk.localhost}"

cd "$BENCH"

echo ">>> Overlay latest source from $SRC"
if command -v rsync >/dev/null 2>&1; then
    rsync -a \
        --exclude '.git' \
        --exclude 'node_modules' \
        --exclude 'desk/node_modules' \
        "$SRC/" apps/helpdesk/
else
    (cd "$SRC" && tar --exclude=.git --exclude=node_modules --exclude=desk/node_modules -cf - .) \
        | (cd apps/helpdesk && tar xf -)
fi

./env/bin/pip install -q -e apps/helpdesk

echo ">>> migrate"
bench --site "$SITE" migrate

echo ">>> developer_mode (local E2E + reindex API)"
bench --site "$SITE" set-config developer_mode 1

echo ">>> seed / refresh demo (idempotent)"
if [ "${SKIP_DEMO_SEED:-0}" != "1" ]; then
    bench --site "$SITE" execute helpdesk.setup.seed_firecontrol_demo.execute || true
else
    echo "    SKIP_DEMO_SEED=1 — not re-seeding demo @firecontrol.com users"
fi

echo ">>> build ticket-hub (TicketFlow SPA)"
if [ -f apps/helpdesk/ticket-hub/package.json ]; then
    (cd apps/helpdesk/ticket-hub && yarn install --frozen-lockfile 2>/dev/null || yarn install)
    (cd apps/helpdesk/ticket-hub && yarn build)
fi

echo ">>> build desk + assets"
if [ -d apps/helpdesk/desk ]; then
    (cd apps/helpdesk/desk && yarn build)
fi
bench build --app helpdesk
bench --site "$SITE" clear-cache

echo ">>> verify"
bench --site "$SITE" execute helpdesk.setup.verify_local_deploy.execute

echo ""
echo ">>> Done. Hard-refresh browser: http://helpdesk.localhost:8000/helpdesk"
echo "    Login: Administrator / admin  |  platform@firecontrol.com / admin"
echo "    Enter FireControl workspace before opening Tickets."
