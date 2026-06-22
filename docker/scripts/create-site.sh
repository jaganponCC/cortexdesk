#!/usr/bin/env bash
# One-time script to create the Frappe site and install apps.
# Run this ONCE after the stack is up for the first time:
#
#   docker compose -f docker/docker-compose.production.yml \
#     --env-file docker/.env.production exec backend bash docker/scripts/create-site.sh
#
# Or from inside the backend container:
#   bash /workspace/scripts/create-site.sh
set -euo pipefail

SITE="${SITE_NAME:-tickets.cortexcraft.com}"
DB_ROOT_PW="${MARIADB_ROOT_PASSWORD:-}"
ADMIN_PW="${ADMIN_PASSWORD:-admin}"
BENCH="/home/frappe/frappe-bench"

if [ -z "$DB_ROOT_PW" ]; then
    echo "ERROR: MARIADB_ROOT_PASSWORD must be set." >&2
    exit 1
fi

cd "$BENCH"

echo "=== Creating site: $SITE ==="
bench new-site "$SITE" \
    --mariadb-root-password "$DB_ROOT_PW" \
    --admin-password "$ADMIN_PW" \
    --no-mariadb-socket

echo "=== Installing telephony ==="
bench --site "$SITE" install-app telephony

echo "=== Installing helpdesk ==="
bench --site "$SITE" install-app helpdesk

echo "=== Enabling server scripts ==="
bench --site "$SITE" set-config server_script_enabled 1

echo "=== Building assets into sites/assets/ ==="
bench build --app helpdesk --production

echo "=== Setting default site ==="
bench use "$SITE"

echo ""
echo "Done! Site is available at: https://$SITE"
echo "Admin login: Administrator / $ADMIN_PW"
