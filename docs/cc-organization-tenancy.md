# CC Organization tenancy (CC-Tickets)

Multi-tenant helpdesk on **one Frappe site**. Access is governed by **project membership**, not email domain.

## Model

| Concept | Implementation |
|---------|----------------|
| Organisation | **CC Organization** |
| Project | **CC Project** (`cc_organization`, `members`) |
| Project member | **CC Project Member** (child table: `user`, `member_role`, `active`) |
| Ticket scope | `HD Ticket.cc_organization` + `HD Ticket.cc_project` |
| Contact scope | `Contact.cc_organization` (active workspace) |
| Active workspace | Session `cc_active_organization` (platform admins) |

A user may belong to **multiple projects** in the same organisation. Organisations visible in the desk UI are derived from **active project memberships only** (not every `CC Organization` on the site). The sidebar **Organisations** link and org switcher page appear only for the Frappe user **Administrator** (e.g. to enter **cortexcraft** workspace). Other agents use project membership and session workspace without that nav item.

## Customers vs organisations (not the same)

| | **CC Organization** | **HD Customer** |
|---|---------------------|-----------------|
| **Purpose** | Tenant workspace (your company / MSP client org) | External **client account** in classic B2B helpdesk |
| **Examples** | Fire Control services limited, CortexCraft | “Acme Ltd”, “Globex” (companies you support) |
| **Access control** | Project membership, workspace session | Optional link on tickets; email domain → customer |
| **Desk UI today** | Organisations, Members, org-scoped tickets/contacts | List + dialog: name, domain, photo only — **no activity feed**, **not org-scoped** |
| **Your tenancy model** | **Primary** — use this | **Optional** — often redundant with Contacts |

**HD Customer** is still used when:

- A **Contact** is linked to a customer (Dynamic Link), so new tickets can set `HD Ticket.customer` automatically.
- **ERPNext** is installed (`Sync Customers with ERPNext` on the Customers page).
- You run **multi-company B2B** helpdesk (many end-customer companies under one operator).

For a single-tenant or **org-per-workspace** setup (cortexcraft agents + members + contacts), **Contacts** and **Members** cover people; **Organisations** cover the tenant. The agent desk **Customers** sidebar item is **removed**; `/customers` redirects to **Organisations**. The `HD Customer` DocType remains in the backend for ticket linking and optional ERPNext sync.

**To make Customers more valuable later (optional):** scope `HD Customer` by `cc_organization`, show related tickets/contacts/communications on the customer record, and auto-link members/contacts — that is not implemented today.

## Access rules

1. **No email domain checks** — any valid email may register and log in; domain fields on CC Organization are unused for access control.
2. **Ticket creation** — only users with at least one **active CC Project Member** row may create tickets.
3. **Project picker** — new ticket UI lists projects the user is assigned to. **Platform admins** and **Agent Managers** in an active workspace see **all projects in that workspace organisation** (not only rows where they are a member). **Frappe Administrator** also gets an **Organization** dropdown on create (`show_organization_picker`); regular org-scoped agents do not. On **ticket detail**, platform/global admins and org **Agent Managers** may change **Project** via dropdown alongside status and priority whenever the ticket’s organisation has projects; multi-project agents may also change project when they belong to more than one project in that org.
4. **Ticket validation** — `resolve_scope_for_new_ticket()` sets `cc_organization` and `cc_project` from membership, not email.
5. **List permissions** — tickets filtered by **workspace** (`cc_active_organization` session) or sole project membership; tickets without `cc_organization` are hidden from scoped users.
6. **Platform admin** — must **Enter workspace** on an organisation before listing or creating tickets for that tenant (no fallback to `cc_default_organization`).
7. **Frappe Administrator** — may switch to **any** active CC Organization (sidebar **Organisations** / user menu **Manage organisations**). **HD Super Admin** (Frappe role assigned to org **Admin** members and **HD Platform Admin** users) gets the same TicketFlow settings and workspace admin capabilities but **not** the Organisations nav or global org creation. **Ticket lists and document access** for Frappe Administrator are scoped to the **CortexCraft** CC Organization only (slug `cortexcraft`), regardless of workspace session — so system/admin tickets are isolated from tenant orgs. Members are created for the **current workspace** org, not the User’s Company field. On login, agents land on `/ticket_hub/` (not legacy `/desk` or `/helpdesk` desk SPA). When CortexCraft exists and no workspace is active, `ensure_global_administrator_workspace()` auto-enters that org so lists and Members work without a manual switch.
8. **Cross-org leakage** — HD Platform Admin and agents never bypass organisation checks when team restrictions are disabled.
9. **Contacts** — list, search, and permissions filter by `Contact.cc_organization` for the active workspace. Users created via **Members** (`create_member_user`) get a Contact row for that organisation.
10. **Member login** — disabling or removing a member from all active project memberships sets `User.enabled = 0` and clears sessions. Re-enabling active membership restores login. **System Manager**, **Agent Manager**, **HD Platform Admin**, and **Administrator** are exempt.
11. **Customer portal login** — portal customers (`Website User` / Customer role, not agents) land on `/helpdesk/my-tickets` after login (`helpdesk.setup.demo_login.on_login` + desk SPA auth redirect).
12. **Customer ticket creation** — customers may only create tickets for their **parent organisation** (project memberships excluding the CortexCraft admin org when they also belong elsewhere). The new-ticket UI shows a read-only **Organization** field and project list scoped to that org.
13. **Ticket assignee picker** — assignees are **Agents**, **Developers**, and **Customers** with project membership in the ticket’s `cc_organization` only (all projects in that org). Users from other organisations (including CortexCraft) are not listed unless the ticket belongs to that org. Assignment uses **HD Agent** records; new Developers created via **Members** get an HD Agent row automatically.
14. **Route to Administration** — platform / global admins can move a ticket’s `cc_organization` to **CortexCraft** via `route_ticket_to_cortexcraft` (desk: **Route to Administration** on the ticket). The origin org and project are stored on `cc_routed_from_organization` / `cc_routed_from_project`. **Tickets routed to Administration remain visible** in the origin organisation’s ticket list (and agents can read them for status tracking). Platform admins can **Return to {organisation}** to restore the ticket to the origin org and re-assign to their team. Patch `ensure_cortexcraft_admin_org` seeds the CortexCraft org, default project, and Administrator agent membership.
15. **CC Project / CC Organization DocPerms** — roles **All**, **Agent**, and **Customer** have **Read** on `CC Project` and `CC Organization` (patch `add_cc_tenancy_doctype_permissions`). `permission_query_conditions` in `hooks.py` limit rows to the user’s project memberships / member organisations so portal login (`get_workspace_context`) does not fail. **HD Platform Admin** and **Agent Manager** list/read/write CC records only for the **active workspace organisation** in `/app` (not every org on the site). **System Manager** and **Frappe Administrator** retain broader desk access.
16. **Agent ticket access** — `has_permission` + `permission_query` on `HD Ticket`: agents may read/write tickets in their **current organisation and project** scope, when **assigned** (`_assign`), or when **routed to Administration** from their org. Once a ticket has **`cc_project` set**, every active **CC Project Member** on that project (in the same org) can see and work the ticket — including when **Restrict tickets by team** is enabled. Tickets **without a project** remain visible to workspace agents in that org until a project is assigned. Frappe **Administrator** lists only CortexCraft org tickets but retains full write/assign on those records.
17. **Ticket notifications** — on create, agents in the ticket’s **project** receive an **HD Notification** (`New Ticket`) scoped to `cc_organization`, and optionally an email when **New ticket** is enabled under **Settings → Email Notifications**. Assignees receive **Assignment** notifications via the **ToDo** hook (covers `assign_to.add` and assignment rules), with optional **Assignment** email. Customers receive an **Acknowledgement** email when they create a ticket (portal or email channel) if that template is enabled. All outbound email respects **General → Skip email workflow** and the site’s default outgoing **Email Account**. The desk notification panel reloads on `helpdesk:notification-update` / `helpdesk:new-ticket` and filters by active workspace org + `user_to`.
18. **Custom ticket form fields** — org admins configure **CC Ticket Form Field** under **Settings → Custom ticket form** (active workspace only). Values are stored on `HD Ticket.cc_custom_field_values` as JSON (`fieldname` → value). Schema is resolved from the ticket’s `cc_organization` (active workspace or selected project on create). All agents with ticket access in that org see configured fields on create/detail/list (half-width columns by default). Mandatory fields are validated on ticket insert/update. List columns with **Show in list** are visible by default; users can hide them via the **Columns** menu (localStorage). Kanban view uses `helpdesk.api.doc.get_list_data`. Built-in **Location** is not on the create form; add it via custom fields if needed.
19. **Org-scoped ticket metadata** — **Settings → Ticket statuses**, **Ticket priorities**, and **Types of issue** mirror the same pattern: global baseline rows plus workspace-specific rows (`cc_organization`). Org admins can create, edit, and delete priorities and issue types (system types are read-only). Create ticket pickers load `get_scoped_ticket_priorities` and `get_scoped_ticket_types` for the active workspace only.
20. **Org registration profile** — **CC Organization** stores optional company/billing addresses, NZBN, GST, invoicing contact fields, and an optional **logo** (`Attach Image`). Org admins upload the logo under **Settings → Organisation profile**; it appears on the Frappe Administrator **Organisations** list cards and on workspace-branded login. **Frappe Administrator** captures registration fields on **New organisation**; org admins edit under **Settings → Organisation profile**. Only organisation name (and slug on create) is required.
21. **Custom member roles** — **Settings → Member roles** lists org-scoped **CC Member Role** rows (like ticket priorities). Each role has a display name and a permission tier (**Admin** → Agent, **Technician** → Developer, **User** → Customer). System default roles are seeded per org; admins may add custom roles (e.g. **Contractor** on Customer tier). **Members** page uses these roles; optional **phone** on each member.
22. **Member profile fields** — **Settings → Member profile fields** defines org-scoped optional fields stored as JSON on **CC Organization Member** (`member_profile`). Defaults seeded per org: **Staff type**, **Position**. Admins may add more fields and control visibility on create, members list, and profile dialog. APIs: `helpdesk.api.member_profile_fields.*`; create/update member APIs accept `member_profile`.
23. **Settings → Admins** — one row per person; **Organisations** lists each workspace they belong to. **Active** toggles `CC Organization Member.active` per organisation (separate switches when they belong to more than one). APIs: `helpdesk.api.tenant.list_scoped_helpdesk_admins`, `update_scoped_helpdesk_admin_active`.
23. **User profile** — **Settings → Profile** (also in sidebar and account menu) lets any signed-in user update name, structured phone (country code with flag, optional extension, formatted national number), sex (standard dropdown), languages (multi-select from site Language list), optional profile photo (`User.user_image`), and change password. Org admins on **Members** see avatar, phone, sex, configurable profile fields, and a **Profile** dialog with full member details.
23. **Host-scoped workspace** — On `{slug}.cortexdesk.cortexcraft.com` or `{slug}.cortexdesk.localhost` (legacy: `{slug}.helpdesk.cortexcraft.com`, `{slug}.helpdesk.localhost`), the active workspace follows the URL slug for users who belong to that org (overrides `cc_default_organization` / prior session). Multi-org users see that org’s projects, roles, and dashboard metrics on that host. The host subdomain wins over `?workspace=` when both are present. Session sync runs on `/ticket_hub` page loads and on authenticated `/api/method/` / `/api/resource/` requests so ticket lists and settings match the subdomain without a manual workspace switch. Main app hosts: `cortexdesk.cortexcraft.com` (prod), `cortexdesk.localhost` (local); legacy `tickets.cortexcraft.com` and `helpdesk.localhost` remain supported during migration.

## DocTypes

- **CC Organization** — tenant (`organization_name`, `slug`, registration/billing profile fields; legacy `email_domains` kept in DB but not used for member signup restrictions)
- **CC Organization Member** — org roster (`phone`, `member_profile` JSON, `cc_member_role`, `member_role` permission tier)
- **CC Member Profile Field** — org-scoped optional field definitions (`fieldname`, `label`, `fieldtype`, visibility flags)
- **CC Member Role** — org-scoped custom role labels mapped to Admin / Technician / User permission tiers
- **CC Project** — `format:{cc_organization}-{project_name}`
- **CC Project Member** — project roster (required for ticket create)
- **HD Ticket** — `cc_organization`, `cc_project`, `cc_custom_field_values` (JSON map of org custom field values)
- **CC Ticket Form Field** — per-org ticket form config (`fieldname`, `label`, `fieldtype`, `options`, visibility flags)
- **HD Ticket Priority** / **HD Ticket Type** — optional `cc_organization` for workspace-specific rows (global + org merge on pickers)

## APIs

- `helpdesk.api.tenant.get_workspace_context`
- `helpdesk.api.tenant.get_ticket_creation_context` — projects allowed for new tickets; `parent_organization` / `is_portal_customer` for customer UI
- `helpdesk.api.tenant.get_ticket_editable_projects` — projects allowed when editing a ticket’s `cc_project`
- `helpdesk.api.tenant.get_assignable_agents` — org-scoped assignees; CortexCraft agents for platform/global admins only
- `helpdesk.api.tenant.route_ticket_to_cortexcraft` — move ticket org to CortexCraft (platform/global admins)
- `helpdesk.api.tenant.route_ticket_from_administration` — restore ticket to `cc_routed_from_*` origin (platform/global admins)
- `helpdesk.api.ticket_form_fields.get_scoped_ticket_form_schema` — org-scoped custom ticket form fields for create/detail/list
- `helpdesk.api.ticket_metadata.get_scoped_ticket_priorities` / `get_scoped_ticket_types` — org-scoped pickers on create
- `helpdesk.api.ticket_metadata.list_ticket_priorities_for_settings` / `list_ticket_types_for_settings` — settings CRUD lists
- `helpdesk.api.ticket_metadata.create_scoped_ticket_priority` / `update_ticket_priority` / `delete_ticket_priority`
- `helpdesk.api.ticket_metadata.create_scoped_ticket_type` / `update_ticket_type` / `delete_ticket_type`
- `helpdesk.api.ticket_form_fields.list_ticket_form_fields_for_settings` — CRUD settings list for active workspace org
- `helpdesk.api.ticket_form_fields.create_scoped_ticket_form_field` / `update_ticket_form_field` / `delete_ticket_form_field` — org admins configure **CC Ticket Form Field** rows
- `helpdesk.api.ticket_form_fields.update_ticket_custom_field_values` — agents persist custom field values on ticket detail (server-side `doc.save`, not `frappe.client.set_value`)
- `helpdesk.api.doc.get_list_data` — list / group_by / **kanban** ticket views; tenant filters via `merge_ticket_list_filters`
- `helpdesk.api.doc.update_ticket_kanban_field` — drag-and-drop status updates on the Kanban board; also used for priority and `cc_project` from TicketFlow detail panel
- `helpdesk.api.knowledge_base.delete_articles` / `delete_category` — KB article and category deletion for agents (`@agent_only`); General category cannot be deleted; category delete moves articles to General first
- `helpdesk.tenant.cc_doctype_permissions` — `has_permission` / `permission_query` for `CC Project`, `CC Organization`
- `helpdesk.api.tenant.create_organization` / `get_organization_profile` / `update_organization` — org registration profile
- `helpdesk.api.member_roles.list_member_roles_for_settings` / `get_scoped_member_roles` / `create_scoped_member_role` / `update_member_role` / `delete_member_role`
- `helpdesk.api.member_profile_fields.list_member_profile_fields_for_settings` / `list_member_profile_fields` / `create_member_profile_field` / `update_member_profile_field` / `delete_member_profile_field`
- `helpdesk.api.tenant.switch_organization`
- `helpdesk.api.tenant.list_projects` / `create_project` / `add_project_member` (role copied from org roster; not editable on project UI)
- **Project list** — non-admin users see only **CC Project** rows where they are an active **CC Project Member**; org admins / platform admins see all projects in the workspace organisation. Any project member may open **Team** / **Members** to view the roster; add/remove remains admin-only (`get_project` read vs `_require_project_manage` for mutations).
- **Project CRUD** — only **Admin** members (`member_role` Agent), **HD Platform Admin**, **Frappe Administrator**, **Agent Manager**, and **System Manager** may create, edit, rename, or delete projects. **Technicians** (`Developer`) and **Customers** may view projects in their workspace but cannot modify them (`can_manage_projects` in workspace context).
- `helpdesk.api.tenant.update_organization_member` / `remove_member` / `reset_member_password` — org roster role, active, remove, password reset (syncs project memberships)
- `helpdesk.api.tenant.create_member_user` — creates user + org roster + project membership
- `helpdesk.api.user_profile.get_user_profile` / `update_user_profile` / `change_password` / `get_profile_form_options`
- `helpdesk.api.tenant.get_organization_member_profile` — org admin member profile (read)
- `helpdesk.api.tenant.update_organization_member_profile` — org admin edit member name, phone, sex, languages, org profile fields
- Dashboard metrics use `get_dashboard_organization()` (session workspace for Administrator; `get_active_organization` for agents and platform admins)

## Patches

- `helpdesk.patches.add_cc_organization_tenancy`
- `helpdesk.patches.add_cc_project_tenancy` — `cc_project` on HD Ticket, seeds **FireControl-General**
- `helpdesk.patches.add_cc_contact_tenancy` — `cc_organization` on Contact, backfill from org members
- `helpdesk.patches.add_ticket_custom_form_fields` — `cc_custom_field_values` on HD Ticket + **CC Ticket Form Field** DocType
- `helpdesk.patches.add_ticket_type_org_scoping` — `cc_organization` on **HD Ticket Type**
- `helpdesk.patches.ensure_hd_super_admin_role` — creates **HD Super Admin** role; assigns to platform admins and org **Admin** members
- `helpdesk.patches.backfill_hd_super_admin_access` — grants metadata DocPerms to **HD Super Admin** and backfills role on existing org admins
- `helpdesk.patches.add_organization_registration_and_member_roles` — org registration profile fields, **CC Member Role** DocType, Fire Control registration backfill
- `helpdesk.patches.add_member_profile_fields` — `member_profile` on **CC Organization Member**, **CC Member Profile Field** DocType, default staff type/position per org
- `helpdesk.setup.import_fcsl_staff_list.execute` — import Fire Control staff from `FCSL Staff list.xlsx` (Office → Admin, Tech/Tester → Technician, contractors → Contractor role). Passwords: Admins `admin@firecontrol`, Technicians/Contractors `firecontrol@2026`. Re-apply passwords only: `helpdesk.setup.import_fcsl_staff_list.set_passwords`
- `helpdesk.patches.add_user_profile_extended_fields` — User custom fields for phone parts, languages JSON, gender select

## Setup

```bash
bench --site <site> migrate
bench --site <site> execute helpdesk.setup.seed_firecontrol_demo.execute
```

## Production data reset

Wipe transactional or all tenant data while keeping the Frappe **Administrator** login:

```bash
# Tickets only
bench --site <site> execute helpdesk.setup.reset_production_tenant_data.execute --kwargs "{'confirm': 'RESET'}"

# Full wipe (orgs, users, contacts, E2E metadata) + CortexCraft re-seed
bench --site <site> execute helpdesk.setup.reset_production_tenant_data.preview_full_reset
bench --site <site> execute helpdesk.setup.reset_production_tenant_data.run_full_reset
```

See `docs/production-copy-paste.md` for the production Docker compose commands.

## Workspace subdomain login (Phase B)

Each active **CC Organization** may be reached at a dedicated host:

| Environment | URL pattern | Example |
|-------------|-------------|---------|
| Production | `{slug}.helpdesk.cortexcraft.com` | `firecontrol.helpdesk.cortexcraft.com` |
| Local | `{slug}.helpdesk.localhost` | `cortexcraft.helpdesk.localhost:8000` |

**Branding** — `CC Organization.logo` (Attach Image) and `login_accent_color` (Color) customize the Frappe `/login` page on that host.

**Session** — After login, `cc_active_organization` is set to the org matching the host slug when the user is a member (or **Frappe Administrator**). CortexDesk (`/ticket_hub`) rejects users who are not members of the workspace on that host.

**Local dev without wildcard DNS** — Use `?workspace={slug}` on `/login` (e.g. `/login?workspace=cortexcraft&redirect-to=/ticket_hub/`).

**APIs** — `helpdesk.api.workspace_branding.get_login_branding` (guest); `get_workspace_context` returns `workspace_host` and `workspace_branding`.

**Infra (production)** — Wildcard DNS `*.helpdesk.cortexcraft.com` and reverse-proxy vhost pointing to the Frappe site.

**Agent email links** — Assignment and other agent notifications use workspace subdomain CortexDesk URLs (`https://{slug}.cortexdesk.cortexcraft.com/ticket_hub/tickets/{id}`). Legacy `helpdesk.cortexcraft.com` suffix still resolves. See [mailjet-outbound-email.md](./mailjet-outbound-email.md).

## Demo (password: `admin`)

| User | Notes |
|------|--------|
| `platform@firecontrol.com` | Platform admin — enter Fire Control services limited workspace |
| `agent@firecontrol.com` | Agent — member of **FireControl-General** |
| `customer@firecontrol.com` | Portal `/helpdesk/my-tickets` — project member |

Add users to a **project** (not only org roster) so they can create tickets.
