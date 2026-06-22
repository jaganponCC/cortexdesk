#!/bin/bash
# Run inside the frappe container after bench is up:
#   docker compose exec frappe bash /workspace/setup-local-tenancy.sh
set -e
cd /home/frappe/bench-volume/frappe-bench
SITE="${SITE:-helpdesk.localhost}"

echo ">>> migrate"
bench --site "$SITE" migrate

echo ">>> seed FireControl demo users"
bench --site "$SITE" execute helpdesk.setup.bootstrap_fresh_site.execute

echo ">>> build helpdesk assets"
bench --site "$SITE" build --app helpdesk

bench --site "$SITE" set-config workspace_host_suffix cortexdesk.localhost 2>/dev/null || true
bench --site "$SITE" execute helpdesk.setup.ensure_cortexdesk_hosts.execute 2>/dev/null || true

echo ">>> done"
echo "CortexDesk: http://cortexdesk.localhost:8000/ticket_hub"
echo "  (add to hosts file if needed: 127.0.0.1 cortexdesk.localhost)"
echo "Legacy Frappe site URL still works: http://helpdesk.localhost:8000/ticket_hub"
echo "  platform@firecontrol.com / admin"
echo "  agent@firecontrol.com / admin"
echo "  Administrator / admin"
echo "Customer portal:"
echo "  http://helpdesk.localhost:8000/helpdesk/my-tickets"
echo "  customer@firecontrol.com / admin"
