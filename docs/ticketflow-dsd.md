# TicketFlow — Design Specification (DSD)

## 1. Architecture

```
Browser
  ├── /login          → Frappe website (Jinja)
  └── /ticket_hub/*   → Vue 3 SPA (Vite build → helpdesk/public/ticket_hub)

Vue SPA
  ├── Pinia stores    → workspace, tickets, notifications, …
  ├── frappe.ts       → REST gateway (GET/POST/PUT)
  └── Vuetify UI

Frappe backend
  ├── helpdesk/api/tenant.py        → workspace context
  ├── helpdesk/api/settings/*       → email, SLA escalation
  ├── helpdesk/api/ticket_metadata  → scoped statuses
  └── frappe.client.*               → DocType CRUD
```

## 2. Frontend structure

| Path | Responsibility |
|------|----------------|
| `ticket-hub/src/api/frappe.ts` | CSRF, `frappeCall`, `frappeGet`, `frappePut`, list/doc helpers |
| `ticket-hub/src/stores/` | Domain state; tenancy guards in tickets/notifications |
| `ticket-hub/src/views/settings/` | Settings routes |
| `ticket-hub/src/router/index.ts` | Route table + guards |
| `ticket-hub/src/composables/useOrgAccess.ts` | Role-based nav visibility |

## 3. API gateway design

### Problem

Frappe whitelists some methods with `methods=["GET"]` or `methods=["PUT"]`. A POST-only client breaks email notifications and similar endpoints.

### Solution

```typescript
frappeCall(method, args, { httpMethod: "POST" | "GET" | "PUT" })
frappeGet(method, args)   // query string
frappePut(method, args)   // JSON body
```

Default remains POST for backward compatibility with existing callers.

## 4. Settings porting pattern

For each desk settings feature:

1. Identify backend contract (HTTP method, payload shape).
2. Implement Vuetify view in `views/settings/`.
3. Add `data-testid` on save/actions for e2e.
4. Add API contract test in `e2e/tests/api-settings.spec.ts` or pytest.
5. Run regression guard skill checklist.

### Email notifications

- Load: `GET helpdesk.api.settings.email_notifications.get_data`
- Save: `PUT helpdesk.api.settings.email_notifications.update_*`
- Share feedback: requires `ticket_status: { label, value }`

### Email accounts

- List: `frappe.client.get_list` Email Account
- Create: `helpdesk.api.settings.email.create_email_account` with `data` dict
- Never raw insert (skips IMAP folder append_to HD Ticket)

### SLA escalation

- Load/save: `sla_escalation.get_settings` / `update_settings`
- Recipients: `{ email, recipient_name }[]` → child table `sla_escalation_recipients`

### Holidays

- DocType: `HD Service Holiday List` (not `HD Ticket Holiday`)

## 5. Tenancy guards

```typescript
// notifications.ts — skip org filter when !tenancy_ready
// tickets.ts — omit cc_organization/cc_project from fields when !tenancy_ready
```

Prevents `Field not permitted in query: cc_organization` when migrate lags code deploy.

## 6. Testing architecture

| Layer | Tool | Location |
|-------|------|----------|
| Unit | Vitest | `ticket-hub/src/**/*.test.ts` |
| API integration | Frappe unittest | `helpdesk/api/settings/test_*.py` |
| E2E smoke | Playwright | `ticket-hub/e2e/tests/smoke.spec.ts`, `login.spec.ts` |
| E2E regression | Playwright | `settings.spec.ts`, `tickets.spec.ts` |
| API contract | Playwright request | `api-settings.spec.ts` |

Excluded: desk Playwright (`desk/e2e/`).

## 7. Deployment pipeline

`docker/scripts/ticketflow-deploy.sh`:

1. Pre-flight (env, sources)
2. `full-deploy.sh` (build, migrate, assets, cache)
3. `verify_local_deploy`
4. HTTP checks `/ticket_hub/`, `/login`

## 8. Regression guard agent

Skill: `.cursor/skills/ticketflow-regression-guard/SKILL.md`

Enforces isolation rules and test order after any settings or API gateway change.

## 9. Security

- CSRF on all mutating requests
- Session cookies; no token in localStorage
- Settings APIs enforce `only_for_managers()` server-side
- Tenancy filters applied server-side via permission_query for HD Ticket lists

## 10. Known gaps (future DSD revisions)

- Field dependencies criteria editor (display/mandatory rules — desk has visual builder)
- SLA policy multi-section editor (work days, priorities child tables)
- Assignment rule builder (conditions, schedule)
- General settings ERPNext integration block
- Telephony TwiML app refresh / validation (desk has extra Twilio API helpers)
