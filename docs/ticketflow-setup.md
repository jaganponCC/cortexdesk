# TicketFlow setup and deployment

TicketFlow is the Vue 3 + Vuetify SPA served at `/ticket_hub`. It shares the Frappe Helpdesk backend but does **not** use the desk (`/helpdesk`) UI.

## Prerequisites

- Frappe bench with `helpdesk` app installed
- MariaDB, Redis
- Node 18+ for building `ticket-hub`
- Docker (optional, recommended for production)

## Local development

```bash
# Backend (from bench)
bench start

# Migrate tenancy (required — prevents cc_organization errors)
bench --site helpdesk.localhost migrate
bench --site helpdesk.localhost execute helpdesk.setup.verify_local_deploy.execute
bench --site helpdesk.localhost clear-cache

# Frontend
cd apps/helpdesk/ticket-hub   # or repo path ticket-hub
npm install
npm run dev
```

Open `http://helpdesk.localhost:8000/ticket_hub/` (production build) or Vite dev proxy if configured.

Login: `http://helpdesk.localhost:8000/login?redirect-to=/ticket_hub/`

## Production deploy (Docker)

```bash
# From repo root on Docker host
cp docker/.env.production.template docker/.env.production
# Edit SITE_NAME, secrets, IMAGE

bash docker/scripts/ticketflow-deploy.sh
```

This runs:

1. Image build (desk + ticket-hub + `bench build --production`)
2. `bench migrate` + idempotent tenancy patches
3. Asset sync (`cp -aL` for nginx)
4. `verify_local_deploy`
5. HTTP smoke hints

Skip rebuild when image is current:

```bash
SKIP_BUILD=1 bash docker/scripts/ticketflow-deploy.sh
```

## Post-deploy verification

```bash
bench --site <site> execute helpdesk.setup.verify_local_deploy.execute
```

Expected: `ticket_cc_organization: OK`, `ticket_hub_assets: OK`, `frappe_login_assets: OK`.

## Testing

```bash
cd ticket-hub
npm run test:unit      # frappe API gateway
npm run test:smoke     # login + shell
npm run test:e2e       # full settings + tickets regression
```

See `ticket-hub/e2e/README.md` and `docs/ticketflow-testing-checklist.md`.

## Common failures

| Symptom | Cause | Fix |
|---------|-------|-----|
| `Field not permitted: cc_organization` | Migrate not run | `bench migrate` + `clear-cache` |
| Settings email pages empty / method error | GET/PUT APIs called with POST | Use `frappeGet`/`frappePut` (fixed in ticket-hub) |
| Login CSS 404 | Stale assets | `ticketflow-deploy.sh` or `bench build --production` |
| Blank `/ticket_hub` | Missing bundle | Rebuild image; check `hub-manifest.json` |

## Related docs

- [Functional spec (FSD)](ticketflow-fsd.md)
- [Design spec (DSD)](ticketflow-dsd.md)
- [Production recovery](production-deployment-recovery.md)
- [CC tenancy](cc-organization-tenancy.md)
