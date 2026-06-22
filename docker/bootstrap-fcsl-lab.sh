#!/bin/bash
# Wipe tenant data (keeps Administrator), bootstrap Fire Control org + FCSL staff roster.
# Run from host after Docker stack is up:
#   docker compose exec frappe bash /workspace/bootstrap-fcsl-lab.sh
set -e

BENCH=/home/frappe/frappe-bench
SRC=/mnt/cc-tickets-src
SITE="${SITE:-helpdesk.localhost}"

cd "$BENCH"

echo ">>> Overlay latest source from $SRC"
if [ -d "$SRC/helpdesk" ]; then
    if command -v rsync >/dev/null 2>&1; then
        rsync -a \
            --exclude '.git' \
            --exclude 'node_modules' \
            --exclude 'desk/node_modules' \
            --exclude 'ticket-hub/node_modules' \
            "$SRC/" apps/helpdesk/
    else
        (cd "$SRC" && tar \
            --exclude=.git \
            --exclude=node_modules \
            --exclude=desk/node_modules \
            --exclude=ticket-hub/node_modules \
            -cf - .) \
            | (cd apps/helpdesk && tar xf -)
    fi
    ./env/bin/pip install -q -e apps/helpdesk
fi

echo ">>> Waiting for site $SITE"
for _ in $(seq 1 60); do
    if bench --site "$SITE" list-apps 2>/dev/null | grep -q helpdesk; then
        break
    fi
    sleep 5
done

echo ">>> migrate"
bench --site "$SITE" migrate

XLSX=""
for candidate in \
    "/mnt/cc-tickets-src/FCSL Staff list.xlsx" \
    "/workspace/FCSL Staff list.xlsx" \
    "$SRC/FCSL Staff list.xlsx"; do
    if [ -f "$candidate" ]; then
        XLSX="$candidate"
        break
    fi
done

if [ -n "$XLSX" ]; then
    echo ">>> Using staff workbook: $XLSX"
    bench --site "$SITE" execute helpdesk.setup.bootstrap_fcsl_site.execute \
        --kwargs "{'xlsx_path': '$XLSX'}"
else
    echo "WARN: FCSL Staff list.xlsx not found — using embedded roster fallback"
    bench --site "$SITE" execute helpdesk.setup.bootstrap_fcsl_site.execute
fi

bench --site "$SITE" clear-cache

echo ""
echo ">>> FCSL bootstrap complete."
echo "    Site: http://helpdesk.localhost:8000/helpdesk"
echo "    Workspace: http://firecontrol.helpdesk.localhost:8000/helpdesk"
echo "    Administrator / admin"
echo "    Office admins: admin@firecontrol"
echo "    Technicians & contractors: firecontrol@2026"
