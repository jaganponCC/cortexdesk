# Local Docker development environment

Reference for the **local** stack. To deploy the same application behaviour to production, read **[production-setup-guide.md](./production-setup-guide.md)** and **[production-deployment.md](./production-deployment.md)**.

---

## Overview

| Item | Local Docker value |
|------|-------------------|
| **Compose file** | `docker/docker-compose.yml` |
| **Frappe site** | `helpdesk.localhost` |
| **Desk URL** | http://helpdesk.localhost:8000/helpdesk |
| **Customer portal** | http://helpdesk.localhost:8000/helpdesk/my-tickets |
| **Frappe version** | 15 (`bench init --version version-15` in `docker/init.sh`) |
| **MariaDB root password** | `123` |
| **Administrator password** | `admin` |
| **Developer mode** | `1` |
| **Emails muted** | `1` on first site create — set `0` to test mail |
| **Source mount** | Repo root → `/mnt/cc-tickets-src` (overlay into `apps/helpdesk`) |
| **Ports** | `8000` (web), `9000` (socketio in same container) |

Production differs: Frappe **16**, site **`tickets.cortexcraft.com`**, two-server Apache + Docker, deploy via **`full-deploy.sh`**. See [production-deployment.md](./production-deployment.md).

---

## Prerequisites

1. Docker Desktop (Windows/Mac) or Docker Engine + Compose.
2. Hosts file: `127.0.0.1 helpdesk.localhost`
3. Git clone of this repo.

---

## First-time start

```bash
cd docker
docker compose up
```

First run (~10–15 min): `docker/init.sh` creates bench, overlays local source, creates site, builds desk, runs `bench start`.

---

## Tenancy + demo data (required)

After the stack is up:

```bash
docker compose exec frappe bash /workspace/setup-local-tenancy.sh
```

This runs `migrate`, `seed_firecontrol_demo`, and `bench build`.

### Demo users (password: `admin`)

| Email | Role |
|-------|------|
| `Administrator` | Frappe Administrator |
| `platform@firecontrol.com` | HD Platform Admin + Agent |
| `agent@firecontrol.com` | Agent |
| `customer@firecontrol.com` | Customer (portal) |

**Organisation:** `Fire Control services limited` (ID: `FireControl`) / project `FireControl-General`.  
Production uses **CortexCraft** instead — same mechanics, different name.

---

## Deploy latest code locally (run after every pull)

From `docker/` folder:

```bash
docker compose exec frappe sed -i 's/\r$//' /workspace/sync-local-deploy.sh
docker compose exec frappe bash /workspace/sync-local-deploy.sh
```

This syncs host source, migrates, rebuilds desk, and clears cache.

**You still see old tickets/users?** That is normal — the MariaDB volume keeps database data across deploys. Only UI/code changes after sync + hard refresh (Ctrl+Shift+R). To wipe all local data: `docker compose down -v` then `docker compose up`.

---

## Sync code changes (manual)

```bash
docker compose exec frappe bash -c "
  cd /home/frappe/frappe-bench &&
  rsync -a --exclude .git --exclude node_modules --exclude desk/node_modules /mnt/cc-tickets-src/ apps/helpdesk/ &&
  ./env/bin/pip install -q -e apps/helpdesk &&
  bench --site helpdesk.localhost migrate &&
  cd apps/helpdesk/desk && yarn build &&
  cd /home/frappe/frappe-bench &&
  bench build --app helpdesk &&
  bench --site helpdesk.localhost clear-cache
"
```

---

## Verify local deploy

```bash
docker compose exec frappe bash -c "
  cd /home/frappe/frappe-bench &&
  bench --site helpdesk.localhost execute helpdesk.setup.verify_local_deploy.execute
"
```

Expected: all `OK` (columns, workspace API, dashboard).

---

## Optional: enable email locally

```bash
docker compose exec frappe bash -c "
  cd /home/frappe/frappe-bench &&
  bench --site helpdesk.localhost set-config mute_emails 0 &&
  bench --site helpdesk.localhost execute helpdesk.setup.enable_email_notifications.execute
"
```

Configure **Settings → Email Accounts** in desk. See [user-manual.md §9](./user-manual.md#9-email-notifications).

---

## Local → production

| Local step | Production equivalent (Docker host) |
|------------|-----------------------------------|
| `setup-local-tenancy.sh` | `bash docker/scripts/full-deploy.sh` |
| `helpdesk.localhost` | `tickets.cortexcraft.com` |
| Fire Control services limited workspace | **CortexCraft** workspace |
| `docker compose exec frappe` | `docker compose ... --project-name cc-tickets-prod exec backend` |
| Socket.IO in one container | Apache → `:8881` polling, `:9000` WebSocket |

Full parity checklist: **[production-setup-guide.md](./production-setup-guide.md)**.

---

## File reference

| Path | Role |
|------|------|
| `docker/docker-compose.yml` | Local stack |
| `docker/init.sh` | Bootstrap + overlay |
| `docker/setup-local-tenancy.sh` | Migrate + seed (first time) |
| `docker/sync-local-deploy.sh` | Sync code + migrate + build (every pull) |
| `helpdesk/setup/verify_local_deploy.py` | Post-deploy checks |
| `docker/scripts/full-deploy.sh` | **Production** deploy (not used locally) |

---

## See also

- [production-deployment.md](./production-deployment.md) — production architecture and deploy
- [production-setup-guide.md](./production-setup-guide.md) — local → production parity
- [production-deployment-recovery.md](./production-deployment-recovery.md) — fix broken deploys
