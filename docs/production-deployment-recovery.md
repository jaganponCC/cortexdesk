# Production deployment recovery (tickets.cortexcraft.com)

**Incident runbook** — use when production is broken after a deploy.

For architecture, config files, and the normal deploy workflow, see [production-deployment.md](./production-deployment.md).

Use this checklist when the production site shows broken login CSS, permission errors on `HD Ticket.cc_organization`, dashboard 500s, WebSocket console errors, or “Priority required” on ticket create after deploying CC tenancy changes.

## Root causes

Production typically has **new helpdesk code** deployed but:

1. **`bench migrate` not run** — CC tenancy custom fields and patches were never applied to MariaDB.
2. **`bench build` incomplete** — HTML references hashed Frappe CSS bundles that do not exist on disk (404).
3. **Frontend bug (fixed in repo)** — ticket create spread `templateFields` over `priority`, clearing the selected value.

---

## 1. Login page CSS broken (404)

The [login page](https://tickets.cortexcraft.com/login) references bundles such as:

- `/assets/frappe/dist/css/website.bundle.IDXSEPQK.css`
- `/assets/frappe/dist/css/login.bundle.D4BEFGHC.css`

If these return **404**, the HTML was generated with asset hashes from site config, but the **CSS files were never built or are not on the server**. Some JS bundles may exist while CSS bundles do not (partial build).

### Fix

```bash
cd /path/to/frappe-bench

bench build                    # builds ALL apps (frappe + helpdesk)
# or at minimum:
bench build --app frappe
bench build --app helpdesk

bench --site tickets.cortexcraft.com clear-cache
bench restart
```

Hard-refresh the browser (Ctrl+Shift+R) after deploy.

### Verify

```bash
curl -I https://tickets.cortexcraft.com/assets/frappe/dist/css/login.bundle.D4BEFGHC.css
```

Expected: **HTTP 200**.

---

## 1b. TicketFlow (`/ticket_hub`) blank or login loop

[TicketFlow](https://tickets.cortexcraft.com/ticket_hub) redirects guests to `/login`. If Frappe **website/login CSS bundles 404** (see §1), login may fail or look broken and users never reach the app.

TicketFlow shell HTML loads from `/ticket_hub`; JS/CSS from `/assets/helpdesk/ticket_hub/`. Both must exist after deploy.

### Fix (Docker host, from repo root)

```bash
bash docker/scripts/ticketflow-deploy.sh
# or: bash docker/scripts/full-deploy.sh
```

`ticketflow-deploy.sh` wraps `full-deploy.sh` and runs TicketFlow-specific verification. See [ticketflow-setup.md](./ticketflow-setup.md).

This rebuilds the image (desk + **ticket-hub** + `bench build --production`), migrates, syncs assets with `cp -aL` (nginx cannot follow symlinks), and runs `verify_local_deploy`.

If the image is already current:

```bash
SKIP_BUILD=1 bash docker/scripts/full-deploy.sh
```

### Verify

```bash
# TicketFlow shell
curl -I https://tickets.cortexcraft.com/ticket_hub/

# TicketFlow bundle (hash from hub-manifest.json)
curl -I https://tickets.cortexcraft.com/assets/helpdesk/ticket_hub/assets/index-BlJ7Oq17.js

# Login CSS (hash from live /login HTML — must be 200, not 404)
curl -I https://tickets.cortexcraft.com/assets/frappe/dist/css/website.bundle.AL3OFPUG.css

# In container
bench --site tickets.cortexcraft.com execute helpdesk.setup.verify_local_deploy.execute
```

Expected: `ticket_hub_assets: OK`, `frappe_login_assets: OK`.

---

## 2. `HD Ticket.cc_organization` permission error (Tickets sidebar)

This is usually **not** a real RBAC denial for Administrator. It occurs when:

1. **`bench migrate` was not run** — custom fields from CC tenancy patches were never added:
   - `HD Ticket.cc_organization`
   - `HD Ticket.cc_project`
   - `User.cc_default_organization`
   - `HD Notification.cc_organization`
   - etc.

2. The desk UI (especially **Kanban view**) requests `cc_organization` in list fields. If the column/field is missing, Frappe may report a **permission error on that field**.

3. For **Administrator**, ticket lists are scoped to the **CortexCraft** org only. After migrate, **enter the CortexCraft workspace** (sidebar **Organisations** → Enter workspace). Without that, lists can appear empty or fail.

### Fix

```bash
bench --site tickets.cortexcraft.com migrate
bench --site tickets.cortexcraft.com clear-cache
```

Verify columns exist:

```bash
bench --site tickets.cortexcraft.com mariadb -e "
  SHOW COLUMNS FROM \`tabUser\` LIKE 'cc_default_organization';
  SHOW COLUMNS FROM \`tabHD Ticket\` LIKE 'cc_organization';
"
```

Seed org/project data if the site is empty:

```bash
bench --site tickets.cortexcraft.com execute helpdesk.patches.ensure_cortexcraft_admin_org.execute
bench --site tickets.cortexcraft.com execute helpdesk.setup.seed_firecontrol_demo.execute
```

Then log in as Administrator → **Organisations** → enter **CortexCraft** workspace → open **Tickets**.

**Ticket list error “Filter must be a tuple or list”:** caused by an invalid OR filter in list APIs (fixed in helpdesk — tenant scope for **HD Ticket** lists is applied via `permission_query`, not OR list filters). Run `bench migrate` so `cc_routed_from_organization` exists for **Route to Administration** tracking.

### Related API error (500)

If the desk UI fails on load with:

```text
Unknown column 'cc_default_organization' in 'field list'
```

in `helpdesk.api.tenant.get_workspace_context` or `helpdesk.api.auth.get_user`, the same **`bench migrate`** step fixes it.

---

## 3. Dashboard internal server error

Dashboard APIs filter on `cc_organization` (`helpdesk/api/dashboard.py`). If that column is missing, queries throw **500** — the same migration gap as above.

**Fix:** run `bench migrate`, `clear-cache`, and `restart` (see full checklist below).

---

## 4. “Priority required” even when Medium/High is selected

**Frontend bug (fixed in repo):** In `desk/src/pages/ticket/TicketNew.vue`, `...templateFields` was spread after `priority`, so the template’s empty `priority: ""` overwrote the user’s selection. The UI showed Medium/High, but submit sent no priority.

### Fix

Deploy updated `desk/` source and rebuild:

```bash
cd apps/helpdesk/desk && yarn build   # or: npm run build
cd ../../..
bench build --app helpdesk
bench --site tickets.cortexcraft.com clear-cache
```

---

## Complete production recovery (run in order)

```bash
cd /path/to/frappe-bench

# 1. Database — tenancy fields, permissions, CortexCraft org
bench --site tickets.cortexcraft.com migrate

# 2. Seed data (if fresh or empty site)
bench --site tickets.cortexcraft.com execute helpdesk.patches.ensure_cortexcraft_admin_org.execute
# Optional demo data:
# bench --site tickets.cortexcraft.com execute helpdesk.setup.seed_firecontrol_demo.execute

# 3. Frontend assets
cd apps/helpdesk/desk && yarn build && cd ../../..
bench build
bench --site tickets.cortexcraft.com clear-cache
bench restart
```

### Docker (if source is mounted)

```bash
docker exec <frappe-container> bash -c "
  cd /home/frappe/frappe-bench
  bench --site tickets.cortexcraft.com migrate
  cd apps/helpdesk/desk && yarn build
  cd /home/frappe/frappe-bench
  bench build
  bench --site tickets.cortexcraft.com clear-cache
"
# Restart container or: bench restart
```

Adjust site name, container name, and paths to match your setup.

---

## Post-recovery verification

| Check | Expected |
|--------|----------|
| Login CSS | `curl -I .../login.bundle.*.css` → **200** |
| Workspace API | `GET /api/method/helpdesk.api.tenant.get_workspace_context` (logged in) → **200** |
| Tickets (Administrator) | In **CortexCraft** workspace → ticket list loads |
| New ticket | Priority Medium/High → submits without “Priority required” |
| Dashboard | Opens without internal server error |

---

## Deployment rule (avoid recurrence)

After every production deploy:

```bash
bash docker/scripts/full-deploy.sh
```

Or manually: migrate → asset-sync → clear-cache → restart. Never deploy code without `bench migrate`.

See [production-deployment.md](./production-deployment.md) for the full two-server architecture and Apache/Docker routing.

---

## Local Docker verification

From the repo root (Docker stack in `docker/`):

```bash
# 1. Sync latest source into the running container
docker exec docker-frappe-1 bash -c "
  cd /mnt/cc-tickets-src &&
  tar --exclude=.git --exclude=node_modules --exclude=desk/node_modules -cf - . |
  (cd /home/frappe/frappe-bench/apps/helpdesk && tar xf -)
"

# 2. Migrate + build
docker exec docker-frappe-1 bash -c "
  cd /home/frappe/frappe-bench &&
  ./env/bin/pip install -q -e apps/helpdesk &&
  bench --site helpdesk.localhost migrate &&
  cd apps/helpdesk/desk && yarn build &&
  cd /home/frappe/frappe-bench &&
  bench build --app helpdesk &&
  bench --site helpdesk.localhost clear-cache
"

# 3. Automated checks (columns, workspace API, dashboard)
docker exec docker-frappe-1 bash -c "
  cd /home/frappe/frappe-bench &&
  bench --site helpdesk.localhost execute helpdesk.setup.verify_local_deploy.execute
"
```

Open **http://helpdesk.localhost:8000/helpdesk** (add `127.0.0.1 helpdesk.localhost` to hosts file if needed). Login: `Administrator` / `admin`.

Enable ticket email notifications (optional one-liner after migrate):

```bash
docker exec docker-frappe-1 bash -c "
  cd /home/frappe/frappe-bench &&
  bench --site helpdesk.localhost set-config mute_emails 0 &&
  bench --site helpdesk.localhost execute helpdesk.setup.enable_email_notifications.execute
"
```

---

## WebSocket errors after deploy

If the browser console shows `WebSocket connection failed`, `Error connecting to socket.io: Invalid origin`, or Socket.IO polling `400`:

**Cause:** Frappe Socket.IO auth compares `Host` and `Origin`. Browsers often omit `Origin` on same-origin polling XHR; without it the server returns `Invalid origin`, the session is torn down, and the next polling request returns `400`.

**Fix (nginx — already in `docker/nginx/frappe.conf`):** restart frontend after deploy so the `socketio_origin` map is active:

```bash
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod \
  restart frontend
```

**Also check:**

1. Apache SSL vhost uses **split** Socket.IO routing (see `docker/apache/tickets.cortexcraft.com-le-ssl.conf`):
   - **Polling** → nginx `:8881` (nginx synthesizes missing `Origin`)
   - **WebSocket upgrade** → Socket.IO `:9000` direct (Apache→nginx WS tunnel returns HTTP 400)
2. nginx frontend restarted after deploy (`restart frontend`) so the `socketio_origin` map is active.
3. Hard-refresh browser (`Ctrl+Shift+R`).
4. Test without browser extensions (`requests.js` / `200.js` in the stack trace are extension scripts).

---

## Production deploy (Docker Compose)

**Recommended:**

```bash
bash docker/scripts/full-deploy.sh
```

Quick reference: [production-deployment.md](./production-deployment.md), `docker/README.md`.

---

## See also

- [Production deployment](./production-deployment.md) — architecture, Apache, `full-deploy.sh`, WebSocket routing
- [Local Docker](./local-docker.md) — exact local stack, demo users, migrate/seed commands
- [Local → production parity](./production-setup-guide.md) — align production with working local
- [CC Organization tenancy](./cc-organization-tenancy.md) — tenancy model, roles, and patches
- Patches: `helpdesk/patches/add_cc_organization_tenancy.py`, `add_cc_project_tenancy.py`, `ensure_cortexcraft_admin_org.py`
