# Production deployment — tickets.cortexcraft.com

Living guide for the **two-server** production setup: public Apache (SSL termination) + private Docker host (Frappe Helpdesk stack).

## Architecture overview

```mermaid
flowchart TB
    subgraph Internet
        Browser[Browser / Desk SPA]
    end

    subgraph Public["Public server — 59.92.225.218"]
        Apache[Apache 2.4<br/>tickets.cortexcraft.com<br/>SSL + reverse proxy]
    end

    subgraph DockerHost["Docker host — 100.117.204.91"]
        Nginx[nginx :8881<br/>docker frontend]
        Backend[Gunicorn :8000<br/>backend]
        SocketIO[Node Socket.IO :9000<br/>websocket]
        MariaDB[(MariaDB)]
        RedisCache[(redis-cache)]
        RedisQueue[(redis-queue)]
        RedisSocket[(redis-socketio)]
        Workers[workers + scheduler]
    end

    Browser -->|HTTPS 443| Apache
    Apache -->|HTTP /api, /helpdesk, /assets| Nginx
    Apache -->|HTTP Socket.IO polling| Nginx
    Apache -->|WS Socket.IO upgrade| SocketIO
    Nginx -->|/| Backend
    Nginx -->|/socket.io polling| SocketIO
    Backend --> MariaDB
    Backend --> RedisCache
    Backend --> RedisQueue
    SocketIO --> RedisSocket
    Workers --> MariaDB
    Workers --> RedisQueue
```

### Servers and roles

| Server | Host | Role |
|--------|------|------|
| **Public proxy** | `59.92.225.218` (`cortex@`) | Apache: HTTPS, Let's Encrypt, reverse proxy to Docker host |
| **Docker host** | `100.117.204.91` | Docker Compose stack: app, DB, Redis, nginx, Socket.IO |

SSH to the public server uses key `~/.ssh/cortex-new-server` (see [SSH access](#ssh-access)).

### Traffic routing (how communication works)

| Request type | Path | Public Apache | Docker host target |
|--------------|------|---------------|-------------------|
| Desk SPA, API, assets | `/helpdesk`, `/api`, `/assets`, `/files` | `ProxyPass /` | `http://100.117.204.91:8881/` → nginx → Gunicorn `:8000` |
| Socket.IO **polling** | `/socket.io/?transport=polling` | `RewriteRule` (no Upgrade) | `http://100.117.204.91:8881/socket.io` → nginx → Socket.IO `:9000` |
| Socket.IO **WebSocket** | `/socket.io/?transport=websocket` | `RewriteRule` (Upgrade=websocket) | `ws://100.117.204.91:9000/socket.io` **direct** (Apache→nginx WS tunnel returns 400) |
| HTTP → HTTPS | `:80` | 301 redirect | — |

**Why split routing:** nginx synthesizes a missing `Origin` header for polling (Frappe auth requires it). WebSocket upgrades must bypass nginx and hit `:9000` directly — tunneling WS through Apache→nginx→Socket.IO returns HTTP 400 on upgrade.

**Headers Apache sets:** `X-Forwarded-Proto: https` so Frappe generates correct HTTPS URLs.

**Headers nginx sets:** `X-Frappe-Site-Name: tickets.cortexcraft.com` on API/HTML traffic so Frappe resolves the correct site.

---

## Config file manifest

All production configs live in the repo under `docker/`:

| File | Deployed to | Purpose |
|------|-------------|---------|
| `docker/.env.production` | Docker host (gitignored) | Secrets: DB password, site name, ports |
| `docker/.env.production.template` | Reference | Template for `.env.production` |
| `docker/docker-compose.production.yml` | Docker host | Full stack definition |
| `docker/Containerfile` | Build machine | Production image build |
| `docker/nginx/frappe.conf` | Mounted into `frontend` container | Internal nginx routing |
| `docker/apache/tickets.cortexcraft.com.conf` | Public server | HTTP → HTTPS redirect |
| `docker/apache/tickets.cortexcraft.com-le-ssl.conf` | Public server | HTTPS reverse proxy + Socket.IO |
| `docker/build-start.sh` | Docker host | Build image + restart stack |
| `docker/scripts/full-deploy.sh` | Docker host | **Recommended:** build + migrate + verify |
| `docker/scripts/deploy-production.sh` | Docker host | Redeploy existing image (pull + migrate) |

### Environment variables (`.env.production`)

```bash
IMAGE=cortexcraft/tickets:latest
HTTP_PORT=8881          # nginx exposed on Docker host
SOCKETIO_PORT=9000      # Socket.IO exposed for Apache WS proxy
MARIADB_ROOT_PASSWORD=…
SITE_NAME=tickets.cortexcraft.com
ADMIN_PASSWORD=…
```

Update `100.117.204.91` in Apache configs if the Docker host IP changes.

---

## Docker stack services

| Service | Port (internal) | Host port | Description |
|---------|-----------------|-----------|-------------|
| `frontend` | 80 | **8881** | nginx — static assets + proxy |
| `backend` | 8000 | — | Gunicorn / Frappe API |
| `websocket` | 9000 | **9000** | Frappe Socket.IO (real-time) |
| `mariadb` | 3306 | — | Site database |
| `redis-cache` | 6379 | — | Cache |
| `redis-queue` | 6379 | — | Background jobs |
| `redis-socketio` | 6379 | — | Socket.IO pub/sub |
| `worker-default/short/long` | — | — | RQ workers |
| `scheduler` | — | — | Cron-style jobs |
| `configurator` | — | — | One-shot: bench global config |
| `asset-sync` | — | — | One-shot: copy assets into sites volume |

**Persistent volumes:** `mariadb-data`, `sites`, `logs`, Redis data volumes.

---

## Standard deploy workflow

Run on the **Docker host** from the repo root after code changes.

### Option A — Full deploy (recommended)

```bash
bash docker/scripts/full-deploy.sh
```

This runs, in order:

1. `docker build` (desk `yarn build` + `bench build` baked into image)
2. `docker compose down && up -d`
3. `bench migrate` on `tickets.cortexcraft.com`
4. Re-apply tenancy custom fields if columns missing (safety net)
5. `asset-sync` + `clear-cache`
6. Restart web services
7. `verify_local_deploy` checks

### Option B — Build and start only

```bash
bash docker/build-start.sh
# Then manually:
bash docker/scripts/full-deploy.sh   # steps 3–7 only, or run migrate yourself
```

### Option C — Image already built (no source rebuild)

```bash
bash docker/scripts/deploy-production.sh
```

---

## Apache setup (public server)

One-time or when proxy rules change. On `59.92.225.218`:

```bash
# Copy configs from repo (or scp from Docker host)
sudo cp docker/apache/tickets.cortexcraft.com.conf \
        /etc/apache2/sites-enabled/
sudo cp docker/apache/tickets.cortexcraft.com-le-ssl.conf \
        /etc/apache2/sites-enabled/

sudo a2enmod proxy proxy_http proxy_wstunnel ssl headers rewrite
sudo apachectl configtest
sudo systemctl reload apache2
```

**Critical rules in the SSL vhost:**

- Socket.IO **WebSocket** → `ws://<DOCKER_HOST_IP>:9000/socket.io/...`
- Socket.IO **polling** → `http://<DOCKER_HOST_IP>:8881/socket.io/...`
- Everything else → `http://<DOCKER_HOST_IP>:8881/`
- Do **not** use `ProxyPass /socket.io ws://...:8881` — that breaks upgrades

---

## SSH access

| From | To | Command |
|------|-----|---------|
| Dev machine | Public server | `ssh -i ~/.ssh/cortex-new-server cortex@59.92.225.218` |
| Public server | Docker host | Direct (Tailscale/LAN) — IP `100.117.204.91` |

Public key for `authorized_keys` on `59.92.225.218`:

```
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEjP259baPSdQAvewnwquZi0AOuDPBdJYRkOW7Gq/X0M cortex-new-server
```

---

## Post-deploy verification

### Automated (Docker host)

```bash
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production \
  --project-name cc-tickets-prod \
  exec -T backend bench --site tickets.cortexcraft.com \
  execute helpdesk.setup.verify_local_deploy.execute
```

Expected:

```text
user_cc_default_organization: OK
ticket_cc_organization: OK
ticket_cc_project: OK
notification_cc_organization: OK
get_workspace_context: OK
get_dashboard_data: OK
```

### Manual checks

| Check | Command / action | Expected |
|-------|------------------|----------|
| Helpdesk loads | `curl -I https://tickets.cortexcraft.com/helpdesk/` | 200 |
| Socket.IO polling | `curl -s 'https://tickets.cortexcraft.com/socket.io/?EIO=4&transport=polling'` | JSON with `"sid"` |
| Login CSS | `curl -I https://tickets.cortexcraft.com/assets/frappe/dist/css/login.bundle.*.css` | 200 |
| Browser console | Login as Administrator → Settings → Organisation members | No WebSocket errors |
| Tenancy | Dashboard + ticket list in CortexCraft workspace | No `cc_organization` errors |

### WebSocket test (from Docker host)

```bash
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod \
  exec -T backend node -e "
const WebSocket = require('/home/frappe/frappe-bench/apps/frappe/node_modules/ws');
const https = require('https');
https.get('https://tickets.cortexcraft.com/socket.io/?EIO=4&transport=polling', res => {
  let d=''; res.on('data',c=>d+=c); res.on('end', () => {
    const sid = JSON.parse(d.slice(1)).sid;
    const ws = new WebSocket('wss://tickets.cortexcraft.com/socket.io/?EIO=4&transport=websocket&sid='+sid,
      { headers: { Origin: 'https://tickets.cortexcraft.com' } });
    ws.on('open', () => { console.log('OK'); process.exit(0); });
    ws.on('error', e => { console.error(e.message); process.exit(1); });
  });
});
"
```

---

## Deployment checklist (every release)

- [ ] Code merged / checked out on Docker host
- [ ] `bash docker/scripts/full-deploy.sh` (or build-start + migrate)
- [ ] `verify_local_deploy` — all columns OK
- [ ] Browser smoke test (login, dashboard, settings)
- [ ] Apache config unchanged (only if Docker host IP or ports changed)

**Never deploy code without `bench migrate` on the target site.**

---

## Frontend real-time (Socket.IO) notes

The desk SPA uses a **single** Socket.IO connection (`desk/src/socket.ts` singleton). FrappeUI’s built-in socket is disabled (`app.use(FrappeUI, { socketio: false })`) to avoid duplicate connections that caused session `400` errors.

### Production proxy chain (required)

```
Browser → Apache (59.92.225.218) → Docker host (100.117.204.91)
  polling  → :8881 nginx → websocket:9000
  WebSocket upgrade → :9000 direct (bypass nginx)
```

**Do not route WebSocket upgrades through Apache→nginx** — the tunnel returns HTTP 400. Polling must go through nginx so `docker/nginx/frappe.conf` can add a missing `Origin` header (Frappe auth rejects same-origin polling without it → `Invalid origin` → session `400`).

**Desk client** (`desk/src/socket.ts`): uses `window.location.origin`, `secure: true` on HTTPS, and sets `extraHeaders.Origin` as a belt-and-suspenders fallback.

**nginx** (`docker/nginx/frappe.conf`): `$socketio_origin` map sets `Origin` to `$forwarded_scheme://$host` when the browser omits it; `$connection_upgrade` map handles WS upgrade to the `websocket` container for internal traffic.

See [production-deployment-recovery.md § WebSocket errors](./production-deployment-recovery.md#websocket-errors-after-deploy) for symptoms and verification steps.

---

## Troubleshooting

See [production-deployment-recovery.md](./production-deployment-recovery.md) for:

- Missing `cc_organization` columns
- Login CSS 404
- Dashboard 500
- Ticket create “Priority required”

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `Invalid origin` in console | Browser omitted `Origin` on polling; Frappe auth rejected connect | nginx `socketio_origin` map + `restart frontend` |
| WebSocket failed (no Invalid origin) | Apache tunneled WS through nginx | Split Apache routing: WS → `:9000`, polling → `:8881` |
| Login CSS 404 | `assets.json` hash ≠ files on disk | `bench build --production` + sync assets in backend container (see recovery doc §1) |
| `cc_organization` permission error | Migrate not run | `full-deploy.sh` or `bench migrate` |
| Empty ticket list (Administrator) | No CortexCraft workspace | Organisations → enter CortexCraft |

---

## See also

- [Local Docker](./local-docker.md) — local dev stack reference
- [Local → production parity](./production-setup-guide.md) — match production to working local
- [CC Organization tenancy](./cc-organization-tenancy.md) — roles, org model, patches
- [Production deployment recovery](./production-deployment-recovery.md) — incident runbook
- `docker/README.md` — quick command reference
