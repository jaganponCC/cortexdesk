# Production setup guide — CC-Tickets / TicketHub

**Last updated:** 2026-06-05  
**Branch:** `cc-tickets` (includes Phase 2: TicketHub, workspace subdomains, Mailjet outbound)

End-to-end guide for deploying **CortexCraft CC-Tickets** (Frappe Helpdesk fork) to production. Covers infrastructure, Docker, tenancy, workspace subdomains, Mailjet email, and verification.

For incident recovery see [production-deployment-recovery.md](./production-deployment-recovery.md).  
For architecture diagrams and Apache deep-dive see [production-deployment.md](./production-deployment.md).  
For local development see [local-docker.md](./local-docker.md).

---

## 1. What you are deploying

| Layer | Technology | Production URL |
|-------|------------|----------------|
| **Frappe site** | One site, multi-tenant | `tickets.cortexcraft.com` |
| **Agent UI (TicketHub)** | Vue 3 SPA | `/ticket_hub/` |
| **Legacy desk SPA** | Vue 3 (Frappe Helpdesk) | `/helpdesk/` |
| **Customer portal** | Native Vue in TicketHub | `/portal/tickets`, `/portal/kb` |
| **Workspace login** | Per-org subdomain | `{slug}.helpdesk.cortexcraft.com` |
| **Real-time** | Socket.IO | Apache → Docker `:9000` / `:8881` |
| **Outbound email** | Mailjet SMTP (Frappe Email Account) | noreply@yourdomain.com |

**Tenancy model:** One Frappe site; isolation by **CC Organization** + **CC Project** membership. See [cc-organization-tenancy.md](./cc-organization-tenancy.md).

---

## 2. Architecture

Production uses **two servers**:

| Server | Host | Role |
|--------|------|------|
| **Public proxy** | `59.92.225.218` | Apache: HTTPS (Let's Encrypt), reverse proxy |
| **Docker host** | `100.117.204.91` | Docker Compose stack (MariaDB, Redis, Gunicorn, nginx, Socket.IO, workers) |

```text
Browser ──HTTPS──► Apache (59.92.225.218)
                      │
         ┌────────────┼────────────┐
         │ polling    │ WS upgrade │
         ▼            ▼            │
    nginx :8881   Socket.IO :9000  │
         │            │            │
         └────► Gunicorn :8000 ◄──┘
                    │
              MariaDB + Redis
```

| Traffic | Apache routes to |
|---------|------------------|
| `/helpdesk`, `/ticket_hub`, `/api`, `/assets` | `http://100.117.204.91:8881/` → nginx → Gunicorn |
| Socket.IO **polling** | `http://100.117.204.91:8881/socket.io/` |
| Socket.IO **WebSocket** | `ws://100.117.204.91:9000/socket.io/` (**direct**, not via nginx) |

**Why split Socket.IO routing:** WebSocket upgrades fail (HTTP 400) if tunneled Apache→nginx→Socket.IO. Polling must go through nginx so a missing `Origin` header can be synthesised for Frappe auth.

---

## 3. Prerequisites

### DNS

| Record | Purpose |
|--------|---------|
| `tickets.cortexcraft.com` → public server | Main site, desk, API |
| `*.helpdesk.cortexcraft.com` → public server | Workspace subdomains (TicketHub + branded login) |

### Servers

- Docker + Docker Compose on the Docker host
- Apache 2.4 with `proxy`, `proxy_http`, `proxy_wstunnel`, `ssl`, `headers`, `rewrite`
- Let's Encrypt certificate for `tickets.cortexcraft.com` (and wildcard cert for `*.helpdesk.cortexcraft.com` if using workspace hosts)
- Git clone of this repo on the Docker host
- SSH: `ssh -i ~/.ssh/cortex-new-server cortex@59.92.225.218` (public); Docker host reachable from Apache

### Mailjet (outbound email)

- Mailjet account with API key + secret key
- Verified sender domain (SPF/DKIM) for `MAILJET_FROM_EMAIL` (e.g. `noreply@cortexcraft.com`)
- Outbound only — no inbound IMAP required for agent notifications

---

## 4. Environment file

Create **`docker/.env.production`** from the template (never commit this file):

```bash
cp docker/.env.production.template docker/.env.production
```

### Required variables

| Variable | Example | Purpose |
|----------|---------|---------|
| `IMAGE` | `cortexcraft/tickets:latest` | Docker image tag |
| `HTTP_PORT` | `8881` | nginx on Docker host (Apache proxies here) |
| `SOCKETIO_PORT` | `9000` | Socket.IO on Docker host (Apache WS proxy) |
| `MARIADB_ROOT_PASSWORD` | strong password | MariaDB root |
| `SITE_NAME` | `tickets.cortexcraft.com` | Frappe site name |
| `ADMIN_PASSWORD` | strong password | Frappe `Administrator` password |

### Workspace URLs (agent email links)

| Variable | Example | Purpose |
|----------|---------|---------|
| `WORKSPACE_HOST_SUFFIX` | `helpdesk.cortexcraft.com` | Subdomain suffix for org workspaces |

Agent assignment emails link to:

`https://{org-slug}.helpdesk.cortexcraft.com/ticket_hub/tickets/{id}`

### Mailjet (outbound SMTP)

| Variable | Required | Purpose |
|----------|----------|---------|
| `MAILJET_API_KEY` | Yes | Mailjet API key (SMTP login) |
| `MAILJET_SECRET_KEY` | Yes | Mailjet secret (SMTP password) |
| `MAILJET_FROM_EMAIL` | Yes | Sender address (verified in Mailjet) |
| `MAILJET_FROM_NAME` | No | Display name (default: TicketHub) |
| `MAILJET_REPLY_TO` | No | Reply-To (default: same as FROM; use noreply) |

Compose passes these to `backend`, workers, and `scheduler` via `docker-compose.production.yml`.

**Security:** Store secrets only in `docker/.env.production` (gitignored). Never commit API keys to the repo.

---

## 5. First-time production setup

Run on the **Docker host** (`100.117.204.91`) from the repo root.

### Step 1 — Configure environment

```bash
cd /path/to/cc-tickets
cp docker/.env.production.template docker/.env.production
# Edit all passwords, MAILJET_* vars, WORKSPACE_HOST_SUFFIX
```

### Step 2 — Create Frappe site (once)

```bash
git pull origin cc-tickets

docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production \
  --project-name cc-tickets-prod \
  up -d mariadb redis-cache redis-queue redis-socketio

# Wait ~30s for MariaDB healthy, then:
FIRST_SITE=1 bash docker/scripts/sync-local-to-production.sh
```

Or manually:

```bash
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production \
  --project-name cc-tickets-prod \
  exec -T backend bash docker/scripts/create-site.sh
```

This installs `telephony` + `helpdesk`, builds assets, and sets `Administrator` password from `ADMIN_PASSWORD`.

### Step 3 — Full deploy + parity

If the site already exists:

```bash
bash docker/scripts/sync-local-to-production.sh
```

This script:

1. `git pull`
2. `full-deploy.sh` — build image, migrate, asset sync, restart, verify
3. `ensure_cortexcraft_admin_org` — production admin org (not FireControl demo)
4. `ensure_cc_role_read_permissions`
5. Site config: `mute_emails=0`, workspace host suffix, Mailjet Email Account
6. `enable_email_notifications` + `ensure_mailjet_outgoing`
7. `verify_local_deploy`

### Step 4 — Apache (public server, once)

On `59.92.225.218`:

```bash
sudo cp docker/apache/tickets.cortexcraft.com.conf /etc/apache2/sites-enabled/
sudo cp docker/apache/tickets.cortexcraft.com-le-ssl.conf /etc/apache2/sites-enabled/
sudo a2enmod proxy proxy_http proxy_wstunnel ssl headers rewrite
sudo apachectl configtest && sudo systemctl reload apache2
```

Update `100.117.204.91` in the SSL vhost if the Docker host IP changes.

**Workspace subdomains:** Add Apache vhost(s) or wildcard SSL for `*.helpdesk.cortexcraft.com` proxying to the same Docker host (`:8881` / `:9000` split). Frappe resolves the org from the `Host` header.

### Step 5 — Log in and enter workspace

1. Open `https://tickets.cortexcraft.com/login`
2. Log in as `Administrator` / your `ADMIN_PASSWORD`
3. **Organisations** → **Enter workspace** on **CortexCraft**
4. Open TicketHub: `https://tickets.cortexcraft.com/ticket_hub/`  
   Or workspace URL: `https://cortexcraft.helpdesk.cortexcraft.com/ticket_hub/`

**Do not** run `seed_firecontrol_demo` on production. Production uses **CortexCraft** (`ensure_cortexcraft_admin_org`).

---

## 6. Mailjet setup

Agent notifications (assignment, ticket updates, SLA warnings, etc.) send via **Frappe SMTP** using Mailjet. No Mailjet REST API code in the app — standard `frappe.sendmail` → Email Account.

### 6.1 Mailjet dashboard

1. Create API key + secret in Mailjet → Account → REST API / SMTP
2. Add and verify your sending domain (SPF, DKIM)
3. Use the API key as SMTP username and secret as SMTP password (`in-v3.mailjet.com:587`, TLS)

### 6.2 Configure production env

In `docker/.env.production`:

```bash
MAILJET_API_KEY=your_api_key
MAILJET_SECRET_KEY=your_secret_key
MAILJET_FROM_EMAIL=noreply@yourdomain.com
MAILJET_FROM_NAME=TicketHub
MAILJET_REPLY_TO=noreply@yourdomain.com
WORKSPACE_HOST_SUFFIX=helpdesk.cortexcraft.com
```

Restart app containers after changing env vars:

```bash
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production \
  --project-name cc-tickets-prod \
  up -d --force-recreate backend worker-default worker-short worker-long scheduler
```

### 6.3 Provision Email Account (automated)

`sync-local-to-production.sh` runs:

```bash
bench --site tickets.cortexcraft.com execute helpdesk.setup.ensure_mailjet_outgoing.execute
```

Manual equivalent:

```bash
COMPOSE="docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod"

$COMPOSE exec -T backend bench --site tickets.cortexcraft.com \
  execute helpdesk.setup.ensure_mailjet_outgoing.execute
```

Creates/updates **TicketHub Mailjet** Email Account:

- SMTP: `in-v3.mailjet.com:587` (TLS)
- `default_outgoing = 1`
- Incoming disabled (outbound only)
- Reply-To from `MAILJET_REPLY_TO`

Verify in Desk: **Settings → Email Account** → **TicketHub Mailjet** → not `awaiting_password`.

### 6.4 Enable notification templates

```bash
$COMPOSE exec -T backend bench --site tickets.cortexcraft.com \
  execute helpdesk.setup.enable_email_notifications.execute
```

Or in **HD Settings → Email Notifications**, enable:

| Template | When sent |
|----------|-----------|
| **Assignment To Agent** | User assigned to ticket (ToDo hook) |
| **New ticket to agent** | New ticket in project |
| **Ticket update** | Status / priority / org / project change |
| **Reply to agents** | Customer/agent reply |
| **Acknowledgement** | Customer creates ticket (portal/email) |

Assignment emails include a **workspace subdomain** ticket link, e.g.:

`https://firecontrol.helpdesk.cortexcraft.com/ticket_hub/tickets/42`

Customer acknowledgement emails link to the **portal** (`/helpdesk/my-tickets/...`), not TicketHub.

### 6.5 Site config for workspace URLs

Applied automatically by sync script:

```bash
bench --site tickets.cortexcraft.com set-config workspace_host_suffix helpdesk.cortexcraft.com
bench --site tickets.cortexcraft.com set-config ticket_hub_use_workspace_hosts 1
bench --site tickets.cortexcraft.com set-config mute_emails 0
```

### 6.6 Test assignment email

1. Ensure Mailjet env vars are set and `ensure_mailjet_outgoing` succeeded
2. Log in as an agent in a workspace with project membership
3. Create or open a ticket → assign to another agent
4. Check recipient inbox; link should use `{slug}.helpdesk.cortexcraft.com/ticket_hub/tickets/{id}`
5. Check Mailjet dashboard → Statistics for delivery/bounce

**Skip email in dev:** `bench set-config mute_emails 1` or **HD Settings → Skip email workflow**.

More detail: [mailjet-outbound-email.md](./mailjet-outbound-email.md).

---

## 7. Workspace subdomains

Each **CC Organization** can be reached at `{slug}.helpdesk.cortexcraft.com`.

| Feature | Behaviour |
|---------|-----------|
| Branded login | Org `logo`, `login_accent_color` on `/login` |
| Session | After login, `cc_active_organization` matches host slug |
| TicketHub access | User must be member of that org (or Frappe Administrator) |
| Agent email links | Same subdomain pattern |

**Local dev without wildcard DNS:**  
`/login?workspace=cortexcraft&redirect-to=/ticket_hub/`

**Production infra checklist:**

- [ ] Wildcard DNS `*.helpdesk.cortexcraft.com` → Apache public server
- [ ] Wildcard SSL certificate (or SAN covering workspace hosts)
- [ ] Apache proxy rules same as main vhost (`:8881` / `:9000` split)
- [ ] `workspace_host_suffix` + `ticket_hub_use_workspace_hosts=1` on site

See [cc-organization-tenancy.md § Workspace subdomain login](./cc-organization-tenancy.md#workspace-subdomain-login-phase-b).

---

## 8. Every code release

On the Docker host:

```bash
cd /path/to/cc-tickets
git pull origin cc-tickets
bash docker/scripts/sync-local-to-production.sh
```

**Migrate only** (no image rebuild):

```bash
SKIP_BUILD=1 bash docker/scripts/sync-local-to-production.sh
```

**Skip email/Mailjet re-run:**

```bash
SKIP_EMAIL_SETUP=1 bash docker/scripts/sync-local-to-production.sh
```

### What `full-deploy.sh` does

1. `docker build` (desk + TicketHub assets in image)
2. `docker compose up -d` (project `cc-tickets-prod`)
3. `bench migrate`
4. Tenancy field safety net (idempotent patches)
5. `bench build --production` + asset sync (`cp -aL` — nginx cannot follow symlinks)
6. `deploy_asset_version` cache-bust stamp
7. `clear-cache` + restart backend / websocket / workers / frontend
8. `verify_local_deploy`

**Never deploy code without `bench migrate` on the production site.**

---

## 9. Application URLs (production)

| URL | Audience |
|-----|----------|
| `https://tickets.cortexcraft.com/ticket_hub/` | Agents (main TicketHub) |
| `https://{slug}.helpdesk.cortexcraft.com/ticket_hub/` | Agents (workspace-scoped) |
| `https://tickets.cortexcraft.com/helpdesk/` | Legacy desk SPA |
| `https://tickets.cortexcraft.com/portal/tickets` | Customer portal |
| `https://tickets.cortexcraft.com/portal/kb` | Customer KB |
| `https://tickets.cortexcraft.com/login` | Frappe login |
| `https://{slug}.helpdesk.cortexcraft.com/login` | Branded workspace login |

---

## 10. Roles and tenancy (production)

| Role | Production notes |
|------|------------------|
| **Frappe Administrator** | Organisations nav; CortexCraft-scoped ticket lists; enter any workspace |
| **HD Platform Admin** | Workspace via membership; no global Organisations page |
| **Org agent** | Project membership required to create tickets; org from workspace |
| **Customer** | Portal `/portal/tickets`; parent org from membership |

Production bootstrap org: **CortexCraft** (not Fire Control demo). Invite members via **Members** after deploy.

Full rules: [cc-organization-tenancy.md](./cc-organization-tenancy.md).

---

## 11. Post-deploy verification

### Automated

```bash
COMPOSE="docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod"

$COMPOSE exec -T backend bench --site tickets.cortexcraft.com \
  execute helpdesk.setup.verify_local_deploy.execute
```

Expected: all lines `OK` (`user_cc_default_organization`, `ticket_cc_organization`, `ticket_cc_project`, `notification_cc_organization`, `get_workspace_context`, `get_dashboard_data`).

### Manual checklist

| Check | Expected |
|-------|----------|
| `curl -I https://tickets.cortexcraft.com/helpdesk/` | HTTP 200 |
| `curl -s 'https://tickets.cortexcraft.com/socket.io/?EIO=4&transport=polling'` | JSON with `"sid"` |
| Login page CSS/JS | No 404 on `frappe-web.bundle.*.js` |
| Browser console on Settings | No WebSocket / Invalid origin errors |
| CortexCraft workspace → Tickets | List loads |
| TicketHub dashboard | No 500 |
| Create ticket with priority | Saves without false validation |
| Assign ticket | Assignment email delivered; link uses workspace subdomain |
| Email Account | TicketHub Mailjet, not awaiting password |

Hard-refresh browser after deploy (`Ctrl+Shift+R`).

---

## 12. Troubleshooting (quick reference)

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `Invalid origin` (Socket.IO) | Missing Origin on polling | Restart `frontend`; check nginx `socketio_origin` map |
| WebSocket failed | WS routed through nginx | Apache: WS → `:9000` direct |
| Login `$ is not defined` | Asset 404 / broken symlinks | Re-run `full-deploy.sh` asset sync |
| No tickets (Administrator) | Wrong workspace | Enter **CortexCraft** workspace |
| `cc_organization` errors | Migrate not run | `bench migrate` |
| No assignment email | Mailjet unset / mute_emails | Set `MAILJET_*`, run `ensure_mailjet_outgoing` |
| Email link wrong host | Workspace config | `ticket_hub_use_workspace_hosts=1`, `workspace_host_suffix` |
| Mailjet auth failed | Wrong key/secret or unverified domain | Mailjet dashboard + Email Account password |

Full runbook: [production-deployment-recovery.md](./production-deployment-recovery.md).

---

## 13. Local → production parity

Validate locally before syncing production:

```bash
cd docker && docker compose up -d
docker compose exec frappe bash /workspace/setup-local-tenancy.sh
docker compose exec frappe bash -c "
  cd /home/frappe/frappe-bench &&
  bench --site helpdesk.localhost execute helpdesk.setup.verify_local_deploy.execute
"
```

| | Local | Production |
|---|-------|------------|
| Site | `helpdesk.localhost` | `tickets.cortexcraft.com` |
| Compose project | `docker` | `cc-tickets-prod` |
| SSL | None | Apache |
| Demo org | Fire Control (seed) | CortexCraft |
| Workspace hosts | `*.helpdesk.localhost` or `?workspace=` | `*.helpdesk.cortexcraft.com` |
| Email | Often muted | Mailjet SMTP |

---

## 14. Copy-paste commands

**Every release (Docker host):**

```bash
cd /path/to/cc-tickets && git pull origin cc-tickets && bash docker/scripts/sync-local-to-production.sh
```

**First-time only:**

```bash
cp docker/.env.production.template docker/.env.production
# edit file
FIRST_SITE=1 bash docker/scripts/sync-local-to-production.sh
```

More one-liners: [production-copy-paste.md](./production-copy-paste.md).

---

## 15. Related documentation

| Document | Use when |
|----------|----------|
| [production-deployment.md](./production-deployment.md) | Architecture diagrams, Apache rules, SSH |
| [production-deployment-recovery.md](./production-deployment-recovery.md) | Production broken after deploy |
| [production-copy-paste.md](./production-copy-paste.md) | Operator / AI runbook one-liners |
| [mailjet-outbound-email.md](./mailjet-outbound-email.md) | Mailjet + ticket URL implementation detail |
| [cc-organization-tenancy.md](./cc-organization-tenancy.md) | Roles, APIs, tenancy rules |
| [local-docker.md](./local-docker.md) | Local Docker stack |
| [user-manual.md](./user-manual.md) | HD Settings, email notification toggles |
| `docker/README.md` | Quick command cheat sheet |

---

## 16. Config file manifest

| File | Location | Purpose |
|------|----------|---------|
| `docker/.env.production` | Docker host (gitignored) | Secrets + Mailjet + ports |
| `docker/.env.production.template` | Repo | Template (no real secrets) |
| `docker/docker-compose.production.yml` | Repo | Production stack |
| `docker/Containerfile` | Repo | Production image build |
| `docker/nginx/frappe.conf` | Repo → frontend container | Internal nginx |
| `docker/apache/tickets.cortexcraft.com*.conf` | Public server | SSL + reverse proxy |
| `docker/scripts/sync-local-to-production.sh` | Repo | **Recommended** deploy script |
| `docker/scripts/full-deploy.sh` | Repo | Build + migrate + assets |
| `helpdesk/setup/ensure_mailjet_outgoing.py` | Repo | Mailjet Email Account bootstrap |
