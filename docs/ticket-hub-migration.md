# Ticket Hub — Sneat / Vuetify 3 migration

Parallel frontend for CC-Tickets. Replaces legacy frappe-ui + Tailwind desk UI **at cutover**, not before.

## Architecture

| Layer | Location | Stack |
|-------|----------|--------|
| **Entry (mount)** | `helpdesk/www/ticket_hub/index.html` | `<div id="ticket-app-root"></div>` |
| **Boot context** | `helpdesk/www/ticket_hub/index.py` | CSRF, session, agent |
| **SPA source** | `ticket-hub/` | Vue 3 + Vuetify 3 + Pinia + Vue Router |
| **Built assets** | `helpdesk/public/ticket_hub/` | Vite output |
| **Route** | `/ticket_hub` | `website_route_rules` in `hooks.py` |
| **Data** | `ticket-hub/src/api/frappe.ts` | `frappe.client.get_list` / `set_value` |
| **Legacy UI** | `desk/` → `/helpdesk` | **Unchanged until Phase 4 cutover** |

Reference layout: Sneat Vue 3 Admin (Vuetify 3, M3 density). No commercial Sneat assets are bundled — structure mirrors Sneat (`v-app`, drawer, app-bar, `v-data-table`).

## Build

```bash
cd ticket-hub
yarn install
yarn build
cd ..
bench build --app helpdesk
bench --site <site> clear-cache
```

Dev (proxies API to bench :8000):

```bash
cd ticket-hub && yarn dev
```

Open: `http://<site>:8000/ticket_hub`

## Relationship to `/helpdesk`

Ticket Hub is a **separate Vue SPA** that runs **alongside** the existing Helpdesk desk app — not a replacement yet.

| | **Ticket Hub** (`/ticket_hub`) | **Legacy Helpdesk** (`/helpdesk`) |
|---|---|---|
| Source | `ticket-hub/` (Vuetify 3) | `desk/` (frappe-ui + Tailwind) |
| Login | Shared Frappe `/login` (same session cookie) | Same |
| Backend | Same Frappe site, APIs, tenancy, permissions | Same |
| Default app launcher | Still `/helpdesk` until Phase 4 cutover | Current production UI |

After login, Frappe redirects using `?redirect-to=/ticket_hub/...` when Ticket Hub sends unauthenticated users to login (same pattern as desk).

**Bridged features (until migrated):** Dashboard opens `/helpdesk/dashboard`. Full SLA/email/telephony settings remain in the legacy Helpdesk settings modal.

## CSS clearance (cutover checklist — do not run until Ticket Hub feature-complete)

1. **Stop building legacy desk** — remove `desk` build from deploy scripts when ready.
2. **`hooks.py`** — no `app_include_css` / `web_include_css` for CortexCraft or custom desk overrides (none today).
3. **`desk/src/index.css`** — retire `@import` of `helpdesk-application-ui.css` and Tailwind layers.
4. **`desk/tailwind.config.js`** — remove from build pipeline.
5. **Apps screen** — point `add_to_apps_screen` route from `/helpdesk` to `/ticket_hub`.
6. **Regression** — Administrator, platform admin, org agent, multi-project agent per `docs/cc-organization-tenancy.md`.

## Phase plan

| Phase | Scope | Status |
|-------|--------|--------|
| **1** | Mount node, Vuetify shell, ticket list `v-data-table`, status chips, Frappe API store | Done |
| **2** | Ticket detail (conversation thread + context pane), row → detail navigation | Done |
| **3** | Workspace/org switch, Members, Projects, Settings shell | Done |
| **4** | Cutover: disable desk bundle, purge Tailwind/frappe-ui CSS | In progress — app launcher → `/ticket_hub` |

## Migrated in Ticket Hub (agent workflow)

- Tickets list, create, detail (reply, comment, assign, status/priority)
- Dashboard (number cards + master breakdowns via same API)
- Workspace, Members, Projects
- Settings shell: Profile, General, Ticket statuses, Agents
- Shared login (`/login`) styled with Ticket Hub primary `#0252B3`

## Migration checklist

See **`docs/ticket-hub-migration-checklist.md`** for full route/settings parity tracking.

## Remaining depth (native Vuetify polish)

- Rich text editor on ticket create/reply, template custom fields, kanban/list views
- Ticket merge/split, realtime socket, full SLA/telephony provider wizards
- Customer portal: embed bridge at `/portal/*` (legacy UI inside Ticket Hub shell)

## Files manifest

```
ticket-hub/
  index.html              # Dev entry — #ticket-app-root only
  vite.config.ts          # Builds to helpdesk/public/ticket_hub
  src/main.ts             # createApp mount
  src/App.vue             # v-app Sneat shell
  src/plugins/vuetify.ts  # M3 theme tokens
  src/api/frappe.ts       # REST gateway
  src/stores/tickets.ts   # Pinia + get_list
  src/views/TicketListView.vue | TicketDetailView.vue
  src/views/WorkspaceView.vue | MembersView.vue | ProjectsView.vue | SettingsView.vue
  src/stores/ticketDetail.ts | workspace.ts | members.ts | projects.ts
  src/components/AppSidebar.vue | AppNavbar.vue | TicketStatusChip.vue
  src/components/TicketActivityFeed.vue | TicketContextPanel.vue
  src/utils/memberRoles.ts | activities.ts
  src/styles/a11y.scss    # WCAG focus ring #FF7A00

helpdesk/www/ticket_hub/
  index.html              # Generated Jinja template (post-build)
  index.py                # Boot + hub-manifest.json
```
