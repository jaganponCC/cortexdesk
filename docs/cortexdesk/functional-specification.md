# CortexDesk — Functional Specification (FSD)

**Product name:** CortexDesk  
**Application path:** `/ticket_hub`  
**Backend:** Frappe Helpdesk + CC Organization tenancy  
**Version:** Living document — reflects `cc-tickets` / `ux/blue-white-redesign` as of 2026.

---

## 1. Purpose & scope

CortexDesk is the primary **agent and organisation admin** interface for CortexCraft’s multi-tenant helpdesk. It replaces the legacy desk SPA for day-to-day ticket operations while preserving Frappe DocTypes, permissions, and APIs.

### In scope

- Ticket lifecycle (list, detail, create, assign, resolve)
- Organisation workspace, projects, members
- Dashboard and reporting (org-scoped)
- In-app settings (profile, org profile, SLA, email, telephony, etc.)
- Knowledge base (agent)
- Notifications (in-app + email templates)
- Host-scoped workspace via subdomain

### Out of scope (separate surfaces)

| Surface | Path | Notes |
|---------|------|--------|
| Legacy desk SPA | `/helpdesk` | Frappe UI; redirects agents to CortexDesk on login |
| Frappe Desk | `/app` | DocType forms, Email Account admin |
| Customer portal | `/helpdesk/my-tickets`, `/portal/*` | Website users / customers |
| ERPNext sync UI | Desk only | Optional integration |

---

## 2. User roles & access

| Persona | Identification | CortexDesk access |
|---------|----------------|-----------------|
| **Frappe Administrator** | `userId === "Administrator"` | All orgs via **Organisations** nav; ticket lists scoped to **CortexCraft** org for isolation |
| **HD Platform Admin** | `is_platform_admin` | Assigned workspaces only; must **Enter workspace**; no global Organisations page |
| **Org Admin** | `member_role` = Agent (Admin tier) | Full settings, members, projects in active workspace |
| **Technician** | `member_role` = Developer | Tickets, assigned projects, scoped dashboard |
| **Customer (agent portal)** | `member_role` = Customer | Limited ticket/dashboard scope |
| **Website Customer** | Portal user | **No** CortexDesk — uses customer portal |
| **Unauthorized** | No active project membership | Cannot create tickets |

Settings visibility is driven by `useOrgAccess()` composable flags (`canOpenSettings`, `canManageMembers`, `canAccessWorkspacePage`, etc.) — never by removing backend permissions.

---

## 3. Functional modules

### 3.1 Authentication & session

- Login at `/login` with optional `redirect-to=/ticket_hub/`
- Branded login when host matches `{slug}.cortexdesk.*` (org logo, accent colour)
- Post-login redirect: agents → `/ticket_hub/`; customers → portal
- Session: HTTP-only cookies + CSRF token on API mutations
- Logout clears session and returns to login

### 3.2 Workspace & host scoping

- **Active organisation** stored in session (`cc_active_organization`)
- **Subdomain workspace:** `{slug}.cortexdesk.localhost` (local) or `{slug}.cortexdesk.cortexcraft.com` (prod)
- Host slug overrides `?workspace=` query when both present
- Users without membership on a workspace host see `workspace_host_denied` banner; APIs return scoped errors
- **Organisation switcher:** Frappe Administrator only (sidebar **Organisations** or workspace page)
- Platform admin enters workspace explicitly before tenant operations

### 3.3 Navigation (sidebar)

**Main** (all agents):

- Tickets (home)
- Dashboard
- Projects
- Knowledge base

**Workspace section** (role-dependent):

- Workspace / Organisations
- Members
- Archive
- Settings

**Footer:** Profile link, Log out

### 3.4 Tickets

| Function | Description |
|----------|-------------|
| List | Table and kanban; filters, saved views, columns |
| Detail | Status, priority, assignee, comments, attachments, custom fields |
| Create | Project required for org-scoped agents; org from workspace (no org dropdown) |
| Assign | Agents in ticket’s organisation only |
| Route to Administration | Platform/global admin moves ticket to CortexCraft org |
| Return to origin org | Restore routed ticket to source organisation |

Tickets are filtered by `cc_organization` + `cc_project` and membership. Tickets without org are hidden from scoped users.

### 3.5 Dashboard

- KPI cards: open, resolved, SLA, CSAT (where configured)
- Charts: trend, category, donut (org-scoped data)
- Toggle: organisation-wide vs assigned-to-me (role-dependent)
- Saved reports accordion

### 3.6 Members & projects

- **Members:** org roster, roles, active flag, profile fields, invite
- **Projects:** CRUD for admins; project member roster; agents see assigned projects only
- **Archive:** archived projects/tickets per permission

### 3.7 Settings (in-app)

| Area | Capability |
|------|------------|
| Profile | Name, phone, languages, password, avatar |
| General | Branding, ticket defaults, workflow |
| Organisation profile | Legal/billing fields, logo, slug |
| Member roles | Custom role labels → permission tiers |
| Member profile fields | Org-scoped optional fields |
| Admins | Scoped helpdesk admins, per-org active toggles |
| Ticket statuses / priorities / types | Org-scoped metadata CRUD |
| Custom ticket form | CC Ticket Form Field definitions |
| Broadcast | Saved replies |
| SLA / escalation / holidays | Policy management |
| Assignment rules | Auto-assignment |
| Webhooks / automations | Ticket integrations |
| Field dependencies | Conditional field visibility |
| Email accounts / notifications | IMAP + template toggles |
| Telephony | Twilio / Exotel settings |

### 3.8 Knowledge base

- Category sidebar, search, article CRUD
- Version history, publish workflow
- GitLab-style layout in ticket-hub (`/kb`)

### 3.9 Notifications

- In-app panel (HD Notification), filtered by workspace org
- Real-time updates via Socket.IO
- Email templates: new ticket, assignment, acknowledgement, etc.

### 3.10 Contacts & search

- Contacts scoped to active organisation
- Global search across tickets (permission-filtered)

---

## 4. Business rules (summary)

1. **Tenancy:** Access via **CC Project Member**, not email domain.
2. **Ticket create:** Requires active project membership; `resolve_scope_for_new_ticket()` sets org/project server-side.
3. **Org picker on create:** Frappe Administrator only; org-scoped agents use workspace context.
4. **HD Customer:** Backend retained; desk Customers nav hidden; not primary tenancy model.
5. **Member disable:** Removing all active memberships disables login (exempt roles: Administrator, System Manager, etc.).
6. **Email links:** Agent notifications use workspace subdomain URLs when `ticket_hub_use_workspace_hosts=1`.
7. **CortexCraft admin org:** System/admin tickets isolated from tenant orgs for Frappe Administrator list views.

Full rule set: [cc-organization-tenancy.md](../cc-organization-tenancy.md).

---

## 5. URLs & environments

| Environment | Main app | Workspace example |
|-------------|----------|-------------------|
| Local | `http://cortexdesk.localhost:8000/ticket_hub/` | `http://firecontrol.cortexdesk.localhost:8000/ticket_hub/` |
| Production | `https://cortexdesk.cortexcraft.com/ticket_hub/` | `https://firecontrol.cortexdesk.cortexcraft.com/ticket_hub/` |

Legacy hosts (`helpdesk.localhost`, `*.helpdesk.cortexcraft.com`, `tickets.cortexcraft.com`) continue to resolve during migration.

---

## 6. Integrations

| Integration | Function |
|-------------|----------|
| Mailjet | Outbound email (production) |
| IMAP | Inbound email → HD Ticket |
| Socket.IO | Live ticket/notification updates |
| Twilio / Exotel | Telephony (optional) |
| ERPNext | Customer sync (desk; optional) |

---

## 7. Non-functional requirements

| Area | Requirement |
|------|-------------|
| Responsiveness | Desktop-first; collapsible sidebar on small screens |
| Accessibility | `aria-label` on nav; keyboard-focusable list items |
| Security | CSRF on writes; server-side permission_query on lists |
| Performance | Static SPA assets; API pagination on lists |
| Deploy | `bench migrate` before serving new code; rebuild `ticket-hub` after UI changes |

---

## 8. Acceptance criteria (release checklist)

- [ ] Login → CortexDesk without asset 404s
- [ ] Sidebar shows all Main + Workspace links for entitled roles
- [ ] Workspace subdomain enters correct org session
- [ ] Ticket create/list/detail respect org/project scope per role
- [ ] Settings pages load without `Field not permitted` errors
- [ ] `verify_local_deploy` all OK
- [ ] Playwright: navigation + smoke pass
- [ ] Page title and shell brand: **CortexDesk**

---

## 9. Document history

| Date | Change |
|------|--------|
| 2026-06 | Product renamed TicketHub → **CortexDesk**; host suffix `cortexdesk.*` |
| 2026-06 | Adminrevamp UI theme on `ux/blue-white-redesign` |

Supersedes naming in [ticketflow-fsd.md](../ticketflow-fsd.md) for product-facing terminology; technical module names (`ticket-hub/`, `/ticket_hub`) unchanged.
