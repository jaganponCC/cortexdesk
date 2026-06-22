# CortexDesk — README & Setup Guide

**CortexDesk** is the CortexCraft multi-tenant helpdesk product. Agents use the Vue 3 SPA at `/ticket_hub`. The backend is Frappe Helpdesk with **CC Organization** tenancy (one site, many organisations).

This document is the primary entry point for developers and operators. For deep tenancy rules see [cc-organization-tenancy.md](../cc-organization-tenancy.md). For production deploy see [production-setup-guide.md](../production-setup-guide.md).

---

## 1. What you get

| Surface | URL (local) | URL (production) | Users |
|---------|-------------|------------------|--------|
| **CortexDesk agent app** | http://cortexdesk.localhost:8000/ticket_hub/ | https://cortexdesk.cortexcraft.com/ticket_hub/ | Agents, admins |
| **Workspace (org subdomain)** | http://{slug}.cortexdesk.localhost:8000/ticket_hub/ | https://{slug}.cortexdesk.cortexcraft.com/ticket_hub/ | Org-scoped agents |
| **Login** | http://cortexdesk.localhost:8000/login | https://cortexdesk.cortexcraft.com/login | All |
| **Legacy desk SPA** | http://helpdesk.localhost:8000/helpdesk | https://cortexdesk.cortexcraft.com/helpdesk | Legacy / embed |
| **Customer portal** | http://helpdesk.localhost:8000/helpdesk/my-tickets | (same host) | Customers |

**Legacy hosts** (`helpdesk.localhost`, `tickets.cortexcraft.com`, `*.helpdesk.cortexcraft.com`) remain supported during migration.

**Frappe site name** (internal): `helpdesk.localhost` (local) or your production site name (e.g. `tickets.cortexcraft.com`). The browser hostname can be `cortexdesk.*` via Frappe domain aliases.

---

## 2. Repository layout

```
cc-tickets/
├── helpdesk/              # Frappe app (Python, APIs, hooks, www)
│   ├── api/               # Whitelisted REST endpoints
│   ├── tenant/            # CC org tenancy, host, session
│   ├── www/ticket_hub/    # SPA shell (Jinja + hub-manifest)
│   └── public/ticket_hub/ # Built Vue assets
├── ticket-hub/            # CortexDesk Vue 3 + Vuetify source
│   ├── src/               # Components, views, stores, router
│   └── e2e/               # Playwright tests
├── desk/                  # Legacy Helpdesk desk SPA (Frappe UI)
├── docker/                # Local + production Docker / Apache
└── docs/
    ├── cortexdesk/        # This documentation set
    └── cc-organization-tenancy.md
```

---

## 3. Prerequisites

| Requirement | Version / notes |
|-------------|-----------------|
| Docker Desktop | Windows / Mac, or Docker Engine + Compose on Linux |
| Git | Clone `cc-tickets` |
| Hosts file | See §4 |
| Node.js | 18+ (only if building `ticket-hub` outside Docker) |

---

## 4. Hosts file (local)

Add to `C:\Windows\System32\drivers\etc\hosts` (Windows) or `/etc/hosts` (Mac/Linux):

```
127.0.0.1 helpdesk.localhost
127.0.0.1 cortexdesk.localhost
127.0.0.1 firecontrol.cortexdesk.localhost
127.0.0.1 cortexcraft.cortexdesk.localhost
```

`helpdesk.localhost` is the Frappe site name. `cortexdesk.localhost` is the branded app hostname (registered via `helpdesk.setup.ensure_cortexdesk_hosts`).

---

## 5. First-time local setup

### 5.1 Start Docker stack

```bash
cd docker
docker compose up
```

First run (~10–15 minutes): `docker/init.sh` creates the bench, overlays source from `/mnt/cc-tickets-src`, creates site `helpdesk.localhost`, builds assets, starts `bench start`.

### 5.2 Seed tenancy + demo data

```bash
docker compose exec frappe bash /workspace/setup-local-tenancy.sh
```

Runs migrate, FireControl demo seed, and asset build.

### 5.3 Demo users (password: `admin`)

| Email | Role |
|-------|------|
| `Administrator` | Frappe Administrator |
| `platform@firecontrol.com` | HD Platform Admin |
| `agent@firecontrol.com` | Org agent |
| `customer@firecontrol.com` | Customer (portal) |

Demo organisation: **Fire Control Services Limited** (`FireControl`). Production admin org: **CortexCraft** (`cortexcraft`).

### 5.4 Open CortexDesk

http://cortexdesk.localhost:8000/ticket_hub/

Login: http://cortexdesk.localhost:8000/login?redirect-to=/ticket_hub/

---

## 6. Deploy after code changes

### 6.1 Ticket Hub only (fast — UI + static assets)

```bash
docker compose -f docker/docker-compose.yml exec frappe bash /workspace/ticket-hub-deploy.sh
```

This script:

1. Syncs `ticket-hub/` and `helpdesk/` source into the bench
2. Runs `yarn build` / `npm run build` for CortexDesk
3. Runs `bench migrate` and `bench build --app helpdesk`
4. Sets `workspace_host_suffix=cortexdesk.localhost`
5. Registers `cortexdesk.localhost` domain on the site
6. Clears cache

### 6.2 Full local sync (desk + helpdesk)

```bash
docker compose exec frappe bash /workspace/sync-local-deploy.sh
```

### 6.3 Build CortexDesk on the host (without Docker rebuild)

```bash
cd ticket-hub
npm install
npm run build
```

Output: `helpdesk/public/ticket_hub/` and `helpdesk/www/ticket_hub/index.html`.

Then clear Frappe cache:

```bash
docker compose exec frappe bash -c "cd /home/frappe/frappe-bench && bench --site helpdesk.localhost clear-cache"
```

### 6.4 Production

See [production-setup-guide.md](../production-setup-guide.md) and [production-deployment.md](../production-deployment.md).

Key production values:

```bash
bench --site <site> set-config workspace_host_suffix cortexdesk.cortexcraft.com
bench --site <site> execute helpdesk.setup.ensure_cortexdesk_hosts.execute
```

Apache vhosts: `docker/apache/cortexdesk.cortexcraft.com*.conf` (includes alias for legacy `tickets.cortexcraft.com`).

---

## 7. Verify deployment

```bash
docker compose exec frappe bash -c "
  cd /home/frappe/frappe-bench &&
  bench --site helpdesk.localhost execute helpdesk.setup.verify_local_deploy.execute
"
```

Expected: `ticket_cc_organization: OK`, `ticket_hub_assets: OK`, `frappe_login_assets: OK`.

**Browser checks:**

- Page title: **CortexDesk**
- DevTools → Network: JS bundle under `/assets/helpdesk/ticket_hub/assets/index-*.js`
- Hard refresh: Ctrl+Shift+R

**HTTP smoke:**

```bash
curl -I http://helpdesk.localhost:8000/ticket_hub/
# HTTP 200
```

---

## 8. Automated tests

```bash
cd ticket-hub
npm install
cp e2e/.env.example e2e/.env   # edit if needed

# Auth setup + navigation + smoke
npx playwright test e2e/tests/navigation.spec.ts e2e/tests/smoke.spec.ts --project=chromium

# Broader smoke suite
npm run test:smoke

# Unit tests
npm run test:unit
```

Default E2E base URL: `http://cortexdesk.localhost:8000/ticket_hub/` (see `playwright.config.ts`).

Backend tests (inside Docker):

```bash
docker compose exec frappe bash -c "
  cd /home/frappe/frappe-bench &&
  bench --site helpdesk.localhost run-tests --module helpdesk.test_workspace_host
"
```

---

## 9. Configuration reference

| Setting | Local default | Production default |
|---------|---------------|-------------------|
| `workspace_host_suffix` | `cortexdesk.localhost` | `cortexdesk.cortexcraft.com` |
| `ticket_hub_use_workspace_hosts` | `0` (dev) / `1` (prod) | `1` |
| `developer_mode` | `1` | `0` |

Workspace URL pattern: `https://{org-slug}.{workspace_host_suffix}/ticket_hub/`

Ticket deep link: `https://{org-slug}.cortexdesk.cortexcraft.com/ticket_hub/tickets/{id}`

---

## 10. Common issues

| Symptom | Fix |
|---------|-----|
| Blank sidebar / only “Main” heading | Hard refresh; redeploy with `ticket-hub-deploy.sh`; confirm latest JS hash in Network tab |
| `cortexdesk.localhost` does not resolve | Add hosts file entry (§4) |
| `Field not permitted: cc_organization` | `bench --site helpdesk.localhost migrate` + `clear-cache` |
| `/ticket_hub/` 404 | Use port **8000**; ensure Docker stack is running |
| Stale UI after pull | Run `ticket-hub-deploy.sh`; Ctrl+Shift+R |
| Socket.IO console warning about `Origin` header | Harmless in dev; fixed in current `ticket-hub/src/api/socket.ts` |

---

## 11. Related documentation

| Document | Purpose |
|----------|---------|
| [functional-specification.md](./functional-specification.md) | What CortexDesk does (features, roles, rules) |
| [design-specification.md](./design-specification.md) | UI architecture, Adminrevamp design system, technical design |
| [cc-organization-tenancy.md](../cc-organization-tenancy.md) | Tenancy model (source of truth) |
| [local-docker.md](../local-docker.md) | Docker stack details |
| [production-setup-guide.md](../production-setup-guide.md) | Production deploy |
| [architecture.md](../architecture.md) | Full system architecture |
| [ticket-hub/e2e/README.md](../../ticket-hub/e2e/README.md) | Playwright test guide |

---

## 12. Branch & contribution notes

- **Main product branch:** `cc-tickets`
- **UI / theme work:** `ux/blue-white-redesign` (Adminrevamp design system)
- **Change control:** Do not remove backend org/ticket fields for UI visibility requests — use role/org-scoped visibility only (see `.cursor/rules/strict-change-control.mdc`).
