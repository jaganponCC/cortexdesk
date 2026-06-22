#!/bin/bash
set -e
BENCH=/home/frappe/bench-volume/frappe-bench
SRC=/mnt/cc-tickets-src
SITE="${SITE:-helpdesk.localhost}"
SKIP_DESK_BUILD="${SKIP_DESK_BUILD:-1}"

echo ">>> sync ticket-hub source into app tree"
rm -rf "$BENCH/apps/helpdesk/ticket-hub"
cp -a "$SRC/ticket-hub" "$BENCH/apps/helpdesk/ticket-hub"
rm -rf "$BENCH/apps/helpdesk/ticket-hub/node_modules"

echo ">>> overlay local helpdesk source"
if command -v rsync >/dev/null 2>&1; then
  rsync -a \
    --exclude '.git' \
    --exclude 'node_modules' \
    --exclude 'desk/node_modules' \
    --exclude 'ticket-hub/node_modules' \
    --exclude 'helpdesk/public/ticket_hub' \
    "$SRC/" "$BENCH/apps/helpdesk/"
else
  (cd "$SRC" && tar --exclude=.git --exclude=node_modules --exclude=desk/node_modules -cf - .) \
    | (cd "$BENCH/apps/helpdesk" && tar xf -)
fi
"$BENCH/env/bin/pip" install -q -e "$BENCH/apps/helpdesk"

echo ">>> sync www + hooks"
cp -a "$SRC/helpdesk/www/ticket_hub" "$BENCH/apps/helpdesk/helpdesk/www/"
cp -a "$SRC/helpdesk/hooks.py" "$BENCH/apps/helpdesk/helpdesk/hooks.py"
if [ -f "$SRC/helpdesk/www/login.html" ]; then
  cp -a "$SRC/helpdesk/www/login.html" "$BENCH/apps/helpdesk/helpdesk/www/login.html"
fi
if [ -f "$SRC/helpdesk/www/login.py" ]; then
  cp -a "$SRC/helpdesk/www/login.py" "$BENCH/apps/helpdesk/helpdesk/www/login.py"
fi
if [ -d "$SRC/helpdesk/public/css" ]; then
  mkdir -p "$BENCH/apps/helpdesk/helpdesk/public/css"
  cp -a "$SRC/helpdesk/public/css/"* "$BENCH/apps/helpdesk/helpdesk/public/css/" 2>/dev/null || true
fi

echo ">>> install + build ticket-hub"
cd "$BENCH/apps/helpdesk/ticket-hub"
if command -v yarn >/dev/null 2>&1; then
  yarn install && yarn build
else
  npm install && npm run build
fi

if [ ! -f "$BENCH/apps/helpdesk/helpdesk/public/ticket_hub/hub-manifest.json" ]; then
  echo "ERROR: ticket-hub build did not produce hub-manifest.json" >&2
  exit 1
fi

echo ">>> migrate + link assets"
cd "$BENCH"
bench --site "$SITE" migrate
if [ "$SKIP_DESK_BUILD" = "1" ]; then
  bench build --app helpdesk --skip-assets 2>/dev/null || bench build --app helpdesk
else
  bench build --app helpdesk
fi

bench --site "$SITE" clear-cache

echo ">>> ensure demo users can create tickets in workspace"
bench --site "$SITE" execute helpdesk.setup.ensure_workspace_defaults.execute || true
bench --site "$SITE" execute helpdesk.setup.ensure_firecontrol_e2e_projects.execute || true

bench --site "$SITE" set-config workspace_host_suffix cortexdesk.localhost 2>/dev/null || true
bench --site "$SITE" execute helpdesk.setup.ensure_cortexdesk_hosts.execute 2>/dev/null || true

echo ">>> Done — open http://cortexdesk.localhost:8000/ticket_hub"
