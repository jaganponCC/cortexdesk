# TicketFlow E2E coverage matrix

Full application automation for **ticket-hub** (excludes desk `/helpdesk` except portal iframe smoke).

## Run

```bash
cd ticket-hub
npm run test:unit    # Vitest — API gateway + helpers + memberRoles
npm run test:smoke   # Fast smoke subset
npm run test:e2e     # Full Playwright suite
npx playwright show-report
```

## Suites (by area)

| Spec | Flows |
|------|--------|
| `login.spec.ts` | Valid login → TicketFlow |
| `auth-session.spec.ts` | Invalid login error, logout → `/login` |
| `smoke.spec.ts` | Shell, workspace API, all critical routes |
| `role-access.spec.ts` | Administrator workspace/ticket-creation API flags |
| `role-access-multi.spec.ts` | Platform admin + org-scoped agent API/UI (multi-role fixtures) |
| `ticket-form-fields.spec.ts` | Custom ticket form settings CRUD + field on create (platform admin) |
| `roles.setup.ts` | Auth storage for `platform@firecontrol.com` and `agent@firecontrol.com` |
| `navigation.spec.ts` | Main + admin sidebar routes |
| `navbar.spec.ts` | Refresh, workspace chip |
| `full-application.spec.ts` | Every module URL including portal + all settings |
| `tickets.spec.ts` | List, create form, dashboard title |
| `ticket-lifecycle.spec.ts` | Create, edit, notes, assign, close, API delete |
| `ticket-phase1-parity.spec.ts` | §1/§8 parity: lifecycle fields, tags, links, time logs, bulk API, UI smoke |
| `ticket-phase2-p0.spec.ts` | §2 P0: saved views picker, advanced filter dialog |
| `ticket-gaps.spec.ts` | List→detail click, attachment upload, project edit |
| `members.spec.ts` | Create user, password reset, API create/remove |
| `members-extended.spec.ts` | Role change, deactivate, remove via UI |
| `contacts.spec.ts` | Create contact |
| `projects.spec.ts` | List, members dialog |
| `projects-crud.spec.ts` | Create + edit project |
| `kb.spec.ts` | Category + article create |
| `call-logs.spec.ts` | Call logs page |
| `portal.spec.ts` | Portal iframe routes |
| `workspace.spec.ts` | Workspace page load |
| `workspace-extended.spec.ts` | Enter workspace, new org form |
| `dashboard.spec.ts` | Metrics + period controls |
| `search.spec.ts` | Search UI + API |
| `search-navigation.spec.ts` | Search result → ticket detail |
| `notifications.spec.ts` | Page + bell menu |
| `notifications-extended.spec.ts` | Mark all read |
| `settings.spec.ts` | Settings spot checks (email, SLA, teams, telephony, general) |
| `settings-crud.spec.ts` | Teams, broadcasts, field dependency dialog |
| `settings-complete.spec.ts` | **All** settings tabs load + profile/invite/CRUD/saves |
| `api-settings.spec.ts` | Email notifications + SLA API contracts |

## Unit tests

| File | Scope |
|------|--------|
| `src/api/frappe.test.ts` | frappeCall, GET, PUT, errors |
| `src/utils/memberRoles.test.ts` | Role labels and options |
| `e2e/helpers/test-data.test.ts` | Unique suffix/email helpers |

## Intentionally limited

| Area | Note |
|------|------|
| Desk `/helpdesk` | Out of scope; portal embed smoke only |
| Ticket delete UI | No UI control; API cleanup in lifecycle tests |
| Portal customer E2E | `customer@firecontrol.com` uses desk portal, not ticket-hub agent UI |
| Contacts edit/delete | No UI in ticket-hub (create only) |

## Role configuration

| Role | Default user | Storage file |
|------|--------------|--------------|
| Frappe Administrator | `Administrator` / `admin` | `e2e/.auth/agent.json` |
| HD Platform Admin | `platform@firecontrol.com` / `admin` | `e2e/.auth/platform-admin.json` |
| Org-scoped agent | `agent@firecontrol.com` / `admin` | `e2e/.auth/org-agent.json` |

Provision role users: `bench --site helpdesk.localhost execute helpdesk.setup.e2e_provision_role_users.execute`

Override credentials in `e2e/.env` (see `.env.example`).
