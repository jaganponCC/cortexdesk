#!/bin/bash
# Windows-friendly local deploy (avoids tar on bind mounts).
set -e

BENCH=/home/frappe/frappe-bench
SRC=/mnt/cc-tickets-src
SITE="${SITE:-helpdesk.localhost}"
STAGE=/tmp/cc-tickets-overlay

echo ">>> Stage source from $SRC"
rm -rf "$STAGE"
mkdir -p "$STAGE"
cp -a "$SRC/." "$STAGE/"
rm -rf "$STAGE/.git" "$STAGE/node_modules" "$STAGE/desk/node_modules"

echo ">>> Overlay into apps/helpdesk"
cp -a "$STAGE/." "$BENCH/apps/helpdesk/"

cd "$BENCH"
./env/bin/pip install -q -e apps/helpdesk

echo ">>> migrate"
bench --site "$SITE" migrate

echo ">>> seed / refresh demo (idempotent)"
bench --site "$SITE" execute helpdesk.setup.seed_firecontrol_demo.execute || true

echo ">>> build desk + assets"
(cd apps/helpdesk/desk && yarn build)
bench build --app helpdesk
bench --site "$SITE" clear-cache

echo ">>> verify"
bench --site "$SITE" execute helpdesk.setup.verify_local_deploy.execute

echo ""
echo ">>> Done. Hard-refresh: http://helpdesk.localhost:8000/helpdesk"
