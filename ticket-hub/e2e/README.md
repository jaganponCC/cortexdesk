# TicketFlow E2E tests (ticket-hub + login)

Excludes desk (`/helpdesk`) except portal iframe smoke checks.

## Setup

```bash
cd ticket-hub
cp e2e/.env.example e2e/.env
npm install
npx playwright install chromium
```

Ensure the site is running and migrated:

```bash
bench --site helpdesk.localhost migrate
```

Docker:

```bash
docker exec docker-frappe-1 bash /workspace/scripts/local-deploy.sh
```

## Multi-role fixtures

`roles.setup.ts` authenticates demo tenancy users (requires seed):

```bash
# Preferred for Playwright multi-role fixtures (idempotent)
bench --site helpdesk.localhost execute helpdesk.setup.e2e_provision_role_users.execute

# Or full FireControl demo seed when FIRECONTROL_ORG_NAME exists after migrate
bench --site helpdesk.localhost execute helpdesk.setup.seed_firecontrol_demo.execute
```

| Role | Env vars | Auth file |
|------|----------|-----------|
| Administrator | `E2E_AGENT_*` | `.auth/agent.json` |
| Platform admin | `E2E_PLATFORM_ADMIN_*` | `.auth/platform-admin.json` |
| Org agent | `E2E_ORG_AGENT_*` | `.auth/org-agent.json` |

## Run

```bash
# Unit tests (API gateway, helpers, member roles)
npm run test:unit

# Fast smoke (shell, routes, all role checks, auth)
npm run test:smoke

# Full regression (~117 tests)
npm run test:e2e

# CI bundle
npm run test:ci

# HTML report
npx playwright show-report
```

## Coverage

See [TEST-COVERAGE.md](./TEST-COVERAGE.md) for the full matrix.

Highlights:

- **Auth**: valid/invalid login, logout (runs last in `auth-session` project)
- **Tickets**: lifecycle, list navigation, attachments, assign, close
- **Members**: create, role change, deactivate, remove, password reset
- **Projects**: create + edit
- **Settings**: all 15 tabs load + profile/invite/status/email/telephony saves
- **KB, call logs, portal, workspace, dashboard, search, notifications**
