# Helpdesk E2E (Playwright)

## Quick start

```bash
cp e2e/.env.example e2e/.env
# edit credentials + base URL

yarn install
npx playwright install chromium
yarn test:e2e
```

## Layout

- `auth/` — login setup project (`agent.setup.ts`)
- `fixtures/` — SLA settings, ticket, and email payloads
- `helpers/` — Frappe API client, Mailpit client, time utilities
- `pages/` — Page Object Models
- `tests/` — spec files

## Site configuration

E2E helpers call `helpdesk.api.e2e_support.*`. Enable on non-production sites:

```json
{ "developer_mode": 1 }
```

or

```json
{ "allow_e2e_helpers": 1 }
```

## Optional Mailpit

Set `E2E_MAILPIT_URL` in `.env` to assert real SMTP delivery for SLA escalation emails.
