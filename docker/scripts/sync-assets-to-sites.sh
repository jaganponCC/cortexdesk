#!/usr/bin/env bash
# Copy app public/ trees into sites/assets/ so nginx can serve them.
# Uses cp -aL to dereference symlinks (bench build leaves symlinks nginx cannot follow).
#
# Run on the Docker host (pipes script into backend container):
#
#   docker compose -f docker/docker-compose.production.yml \
#     --env-file docker/.env.production --project-name cc-tickets-prod \
#     exec -T backend bash -s < docker/scripts/sync-assets-to-sites.sh
#
# Must run in the backend container AFTER bench build --production.
set -euo pipefail

BENCH="${BENCH:-/home/frappe/frappe-bench}"

for app in frappe helpdesk telephony; do
    SRC="$BENCH/apps/$app/$app/public"
    DST="$BENCH/sites/assets/$app"
    [ -d "$SRC" ] || continue
    [ -L "$DST" ] && rm "$DST"
    [ -d "$DST" ] && rm -rf "$DST"
    cp -aL "$SRC" "$DST"
    echo "Synced $app assets (dereferenced symlinks)"
done
