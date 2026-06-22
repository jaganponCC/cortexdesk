# TicketFlow — Functional Specification (FSD)

## 1. Purpose

TicketFlow (`/ticket_hub`) is the CortexCraft multi-tenant ticket management UI for agents, technicians, and org admins. It replaces desk for day-to-day operations while preserving Frappe Helpdesk backend DocTypes and APIs.

## 2. Users and roles

| UI role | Backend `member_role` | Capabilities |
|---------|----------------------|--------------|
| Admin | `Agent` | Full settings, members, projects, org-wide dashboard |
| Technician | `Developer` | Tickets, scoped dashboard, assigned projects |
| User (Customer) | `Customer` | Own tickets, limited dashboard |
| Frappe Administrator | `userId === Administrator` | Organisations nav, CortexCraft workspace |
| HD Platform Admin | `is_platform_admin` | Scoped workspace, no `/organisations` |

Settings access: `canOpenSettings` (org admin / platform admin / global administrator).

## 3. Functional modules

### 3.1 Authentication

- Frappe login at `/login` with redirect to `/ticket_hub/`
- Session via cookies; CSRF on API calls
- Logout returns to login with redirect

### 3.2 Workspace

- Active organisation from session / membership
- Switch workspace (Administrator: all orgs; others: assigned)
- Tenancy gate: `tenancy_ready` before `cc_organization` filters

### 3.3 Tickets

- List (table/kanban), detail, create, assign, status/priority, comments, attachments
- Scoped to org/project per membership
- Create: project required for org-scoped agents

### 3.4 Dashboard

- Same layout for Admin, Technician, Customer
- Data scoped: assigned + created + contact/customer + project membership
- Org-wide metrics for admins with `can_view_org_wide_dashboard`

### 3.5 Settings (in-app)

| Page | Function |
|------|----------|
| Profile | User name, language |
| General | Branding (logo/favicon), ticket defaults, workflow, signup, auto-close |
| Admins | HD Agent list, roles, active flag |
| Invite | User invitation |
| Members | CC Project Member management (`/members`) |
| Ticket statuses | Org-scoped status CRUD |
| Broadcast | HD Saved Reply CRUD |
| SLA policies | HD Service Level Agreement CRUD |
| SLA escalation | Authority recipients, lead time, enable flag |
| Holidays | HD Service Holiday List |
| Assignment rules | HD Assignment Rule CRUD |
| Field dependencies | List, create/edit mapping via `field_dependency` API |
| Email accounts | Create/list via `create_email_account` (IMAP → HD Ticket) |
| Email notifications | 7 template types, Jinja content, share-feedback status |
| Telephony | Twilio, Exotel, default medium (`TP *` DocTypes) |
| Teams | HD Team CRUD with member picker |

### 3.6 Notifications

- In-app HD Notification list, org-filtered when tenancy ready
- Socket updates for new tickets and comments

### 3.7 Other pages

- Projects, Contacts, Knowledge base, Search, Call logs (when telephony enabled)

## 4. Business rules

1. `cc_organization` / `cc_project` stored on tickets; not shown as org dropdown to org-scoped agents on create.
2. Email notification APIs require Agent Manager or System Manager (backend); UI may show settings to org admins — permission errors must surface clearly.
3. SLA escalation requires ≥1 recipient when enabled.
4. Email accounts created through TicketFlow must append incoming mail to **HD Ticket**.

## 5. Non-functional

- Responsive Vuetify layout
- Accessible nav (`aria-label` on menu toggle)
- API errors shown in-page, not silent failures
- Deploy must run `bench migrate` before serving TicketFlow

## 6. Out of scope (this FSD)

- Desk SPA (`/helpdesk`) feature parity for every settings sub-editor
- ERPNext integration UI (desk only today)
- Customer portal (`/portal`)

## 7. Acceptance criteria (release)

- [ ] Login → TicketFlow without asset 404s
- [ ] All settings routes load without `Field not permitted` or HTTP method errors
- [ ] Email notifications load and save (GET/PUT)
- [ ] Email account create uses validated API
- [ ] SLA escalation recipients persist as child table
- [ ] `verify_local_deploy` all OK
- [ ] `ticket-hub` smoke + settings e2e pass
