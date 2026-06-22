# Production copy-paste runbook

Use this on the **Docker host** (`100.117.204.91`) after local Docker is working.

---

## One command (recommended)

```bash
cd /path/to/cc-tickets && git pull && bash docker/scripts/sync-local-to-production.sh
```

---

## First-time production only

```bash
cd /path/to/cc-tickets
cp docker/.env.production.template docker/.env.production
# Edit passwords, SITE_NAME=tickets.cortexcraft.com, HTTP_PORT=8881, SOCKETIO_PORT=9000

git pull
FIRST_SITE=1 bash docker/scripts/sync-local-to-production.sh
```

Then on **Apache server** (`59.92.225.218`):

```bash
sudo cp docker/apache/tickets.cortexcraft.com.conf /etc/apache2/sites-enabled/
sudo cp docker/apache/tickets.cortexcraft.com-le-ssl.conf /etc/apache2/sites-enabled/
sudo a2enmod proxy proxy_http proxy_wstunnel ssl headers rewrite
sudo apachectl configtest && sudo systemctl reload apache2
```

---

## Migrate only (no image rebuild)

```bash
cd /path/to/cc-tickets && git pull && SKIP_BUILD=1 bash docker/scripts/sync-local-to-production.sh
```

---

## Full data reset (keep Administrator login only)

Use before a clean production go-live when you want to wipe tickets, orgs, test users, E2E metadata, and contacts — but **keep** the `Administrator` password/login.

**Order:** deploy new code first (so the reset script exists), then reset, then log in as Administrator and recreate org members.

```bash
cd /path/to/cc-tickets
git pull
bash docker/scripts/sync-local-to-production.sh

# Preview what will be deleted (no changes)
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod \
  exec -T backend bench --site tickets.cortexcraft.com execute \
  helpdesk.setup.reset_production_tenant_data.preview_full_reset

# Wipe tenant data; re-seeds CortexCraft org + General project for Administrator
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod \
  exec -T backend bench --site tickets.cortexcraft.com execute \
  helpdesk.setup.reset_production_tenant_data.run_full_reset

# Super Admin role + metadata permissions (org admins after you re-invite them)
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod \
  exec -T backend bench --site tickets.cortexcraft.com execute \
  helpdesk.patches.backfill_hd_super_admin_access.execute

docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod \
  exec -T backend bench --site tickets.cortexcraft.com clear-cache
```

**Preserved:** `Administrator` user + password, global ticket statuses/priorities/types (baseline), HD Settings, email accounts, DocTypes/roles.

**Removed:** all tickets, orgs, projects, members, contacts, non-admin users (e.g. `jagan.pon@…`, demo accounts), E2E statuses, custom form fields, KB articles, saved replies.

**After reset:** log in as `Administrator` → Organisations → Enter **CortexCraft** workspace → Members → invite admins again.

---

## AI / operator prompt (paste as instructions)

```text
You are on the CC-Tickets production Docker host (100.117.204.91).

Goal: make production match the working local Docker environment.

Steps:
1. cd to the cc-tickets repo and git pull origin cc-tickets
2. Run: bash docker/scripts/sync-local-to-production.sh
3. Confirm verify_local_deploy prints OK for all columns
4. Remind operator to:
   - Set MAILJET_* in docker/.env.production and confirm ensure_mailjet_outgoing ran (see docs/production-setup-guide.md §6)
   - Log in as Administrator → Organisations → Enter CortexCraft workspace
   - Hard-refresh browser (Ctrl+Shift+R)
5. On public Apache server 59.92.225.218, confirm tickets.cortexcraft.com-le-ssl.conf:
   - WebSocket upgrade → ws://100.117.204.91:9000/socket.io/
   - Polling → http://100.117.204.91:8881/socket.io/
   - Wildcard *.helpdesk.cortexcraft.com proxied same way (workspace subdomains)
6. Smoke test:
   curl -s 'https://tickets.cortexcraft.com/socket.io/?EIO=4&transport=polling' | head -c 80
   (must contain "sid")

Do NOT use seed_firecontrol_demo on production. Production org is CortexCraft (ensure_cortexcraft_admin_org).

Reference: docs/production-deployment.md, docs/production-setup-guide.md
```

---

## What the script does

`docker/scripts/sync-local-to-production.sh`:

1. `git pull` (unless `SKIP_GIT_PULL=1`)
2. `full-deploy.sh` — build image, migrate, tenancy fields, asset-sync, restart, verify
3. `ensure_cortexcraft_admin_org` — production org (local uses FireControl)
4. `ensure_cc_role_read_permissions` — platform admin CC Project access
5. `mute_emails 0`, workspace host config, `enable_email_notifications`, `ensure_mailjet_outgoing`
6. Final verify + smoke curl checks

---

## Local baseline (run on laptop first)

```bash
cd docker && docker compose up -d
docker compose exec frappe bash /workspace/setup-local-tenancy.sh
docker compose exec frappe bash -c "cd /home/frappe/frappe-bench && bench --site helpdesk.localhost execute helpdesk.setup.verify_local_deploy.execute"
```

All checks must be `OK` before syncing production.

---

## See also

- [production-setup-guide.md](./production-setup-guide.md)
- [production-deployment.md](./production-deployment.md)
- [local-docker.md](./local-docker.md)
