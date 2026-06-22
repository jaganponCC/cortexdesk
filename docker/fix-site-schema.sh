#!/bin/bash
# Full bootstrap + E2E smoke test for a fresh Docker site.
set -e
BENCH=/home/frappe/bench-volume/frappe-bench
SITE="${SITE:-helpdesk.localhost}"
SRC=/mnt/cc-tickets-src

echo ">>> overlay helpdesk source"
cp "$SRC/helpdesk/tenant/db_schema.py" "$BENCH/apps/helpdesk/helpdesk/tenant/db_schema.py"
cp "$SRC/helpdesk/tenant/permissions.py" "$BENCH/apps/helpdesk/helpdesk/tenant/permissions.py"
cp "$SRC/helpdesk/api/dashboard.py" "$BENCH/apps/helpdesk/helpdesk/api/dashboard.py"
cp "$SRC/helpdesk/api/ticket_metadata.py" "$BENCH/apps/helpdesk/helpdesk/api/ticket_metadata.py"
cp "$SRC/helpdesk/patches/add_ticketflow_metadata_fields.py" "$BENCH/apps/helpdesk/helpdesk/patches/add_ticketflow_metadata_fields.py"
cp "$SRC/helpdesk/patches/add_ticket_notification_watchers.py" "$BENCH/apps/helpdesk/helpdesk/patches/add_ticket_notification_watchers.py"
cp "$SRC/helpdesk/tenant/permissions.py" "$BENCH/apps/helpdesk/helpdesk/tenant/permissions.py"
cp "$SRC/helpdesk/setup/bootstrap_fresh_site.py" "$BENCH/apps/helpdesk/helpdesk/setup/bootstrap_fresh_site.py"
cp "$SRC/helpdesk/setup/e2e_smoke_test.py" "$BENCH/apps/helpdesk/helpdesk/setup/e2e_smoke_test.py"
cp "$SRC/helpdesk/setup/e2e_write_operations_test.py" "$BENCH/apps/helpdesk/helpdesk/setup/e2e_write_operations_test.py"
cp "$SRC/helpdesk/helpdesk/doctype/hd_ticket/hd_ticket.py" "$BENCH/apps/helpdesk/helpdesk/helpdesk/doctype/hd_ticket/hd_ticket.py"

cd "$BENCH"
echo ">>> bootstrap fresh site"
bench --site "$SITE" execute helpdesk.setup.bootstrap_fresh_site.execute

echo ">>> E2E smoke test"
bench --site "$SITE" execute helpdesk.setup.e2e_smoke_test.execute

echo ">>> E2E write operations"
bench --site "$SITE" execute helpdesk.setup.e2e_write_operations_test.execute

echo ">>> clear cache"
bench --site "$SITE" clear-cache
echo ">>> All checks passed"
