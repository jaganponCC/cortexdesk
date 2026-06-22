# CortexDesk — Design Specification (DSD)

**Product name:** CortexDesk  
**UI stack:** Vue 3, TypeScript, Vuetify 3, Pinia  
**Design system:** Adminrevamp (blue-white) + GitLab-issue bridge for list/detail views  
**Build output:** `helpdesk/public/ticket_hub/`

---

## 1. System architecture

```
Browser
  ├── /login                    → Frappe Jinja (branded per workspace host)
  └── /ticket_hub/*             → Vue 3 SPA (history base: /ticket_hub/)

Vue SPA (ticket-hub/)
  ├── Pinia stores              → workspace, session, tickets, notifications, …
  ├── api/frappe.ts             → CSRF-aware REST gateway
  ├── router/index.ts           → Routes + guards
  └── components/ + views/      → Vuetify UI

Frappe backend (helpdesk/)
  ├── api/tenant.py             → Workspace context, org CRUD
  ├── api/ticket_*              → Ticket operations
  ├── tenant/host.py            → Subdomain → org slug
  ├── helpdesk/ticket_urls.py   → Email deep links
  └── hooks.py                  → Routes, permissions, doc_events
```

### 1.1 Route registration

Frappe `website_route_rules` maps `/ticket_hub/<path>` → `helpdesk/www/ticket_hub/index.html`, which loads `hub-manifest.json` for hashed JS/CSS.

### 1.2 Real-time

Socket.IO connects to site socket port (9000 in local Docker). Credentials via cookies; do not set forbidden `Origin` header manually.

---

## 2. Application shell (Adminrevamp)

The root `App.vue` applies `class="adminrevamp-theme"` on `<v-app>`.

### 2.1 Layout structure

```
┌─────────────────────────────────────────────────────────────┐
│ Top bar (48px) — breadcrumb, create, notifications, user  │
├──────────────┬──────────────────────────────────────────────┤
│ Sidebar      │ Main canvas (#f9fafb)                        │
│ 220px        │  padding: 24px × 32px                        │
│ white        │  router-view                                 │
│              │                                              │
│ Main nav     │                                              │
│ Workspace nav│                                              │
│ ─────────    │                                              │
│ User footer  │                                              │
└──────────────┴──────────────────────────────────────────────┘
```

| Region | Component | Key classes |
|--------|-----------|-------------|
| Sidebar | `AppSidebar.vue` | `adminrevamp-sidebar`, `ticketflow-sidebar` |
| Top bar | `AppNavbar.vue` | `adminrevamp-topbar`, `ticketflow-appbar` |
| Content | `v-main.hub-main` | `hub-container` |

Sidebar uses Vuetify `#append` slot for user footer (profile + logout). Nav items are **direct** `v-list-item` children (required for Vuetify list rendering).

### 2.2 Design tokens

Defined in `ticket-hub/src/styles/adminrevamp-tokens.scss` on `.v-application.adminrevamp-theme`:

| Token | Value | Usage |
|-------|-------|--------|
| `--ar-blue` | `#1a56db` | Brand, links, active nav, KPI numbers |
| `--ar-green` | `#22c55e` | Primary actions (Create, Save) |
| `--ar-canvas` | `#f9fafb` | Page background |
| `--ar-surface` | `#ffffff` | Sidebar, cards, top bar |
| `--ar-border` | `#e5e7eb` | Dividers, card borders |
| `--ar-text` | `#374151` | Body text |
| `--ar-text-strong` | `#111827` | Headings |
| `--ar-text-muted` | `#6b7280` | Subtitles |
| `--ar-sidebar-width` | `220px` | Navigation drawer |
| `--ar-topbar-height` | `48px` | App bar |
| `--ar-radius` | `6px` | Buttons, inputs, nav items |
| `--ar-nav-active-bg` | `#eff6ff` | Selected sidebar item |
| `--ar-nav-active-bar` | `3px #1a56db` | Right edge accent on active nav |

Vuetify theme (`plugins/vuetify.ts`): `brand` → AR blue, `primary` → AR green, `glSidebar` → white.

### 2.3 Typography

- Font stack: Inter, system-ui, sans-serif
- Page title: `.ar-page-title` — 22px, weight 700
- Page subtitle: `.ar-page-subtitle` — 13px, muted
- Sidebar section labels: `.v-list-subheader` — 10px uppercase, letter-spacing 0.08em

### 2.4 Buttons

| Class / pattern | Use |
|-----------------|-----|
| `.ar-btn-primary` / green Vuetify primary | Save, Create issue |
| `.ar-btn-outlined` | Secondary actions |
| `.ar-btn-ghost` | Icon buttons (bell, menu) |

### 2.5 Info banner

`.ar-info-banner` — blue left border, `#eff6ff` background (settings intros).

### 2.6 Charts

Palette via `ticket-hub/src/utils/chartPalette.ts` — blue, amber, gray, purple aligned to tokens.

---

## 3. Page patterns

### 3.1 Issue / ticket list (GitLab bridge)

Classes: `.gitlab-issue-list`, `.gitlab-issue-list__header`, `.ticket-data-table`

- White card on gray canvas
- Gray table header row (not brand-coloured header in Adminrevamp mode)
- Toolbar: search, filters, **+ New Issue** green CTA
- Count badge next to page title

Bridge styles: `adminrevamp-gitlab-bridge.scss` (no `:deep()` in global SCSS — use plain selectors).

### 3.2 Organisation cards (workspace page)

`.ar-org-card` — white card, dashed upload zone, green **Enter** / grey **Current** buttons.

### 3.3 Settings layout

`SettingsLayout.vue`:

- Left inner nav: `.adminrevamp-settings-sidebar` (200px)
- Right content: intro banner + `router-view`
- Nested settings items: `.adminrevamp-settings-subitem`

### 3.4 Dashboard

`.ar-stat-grid` — responsive KPI cards; metric numbers use `--ar-chart-blue`.

---

## 4. Stylesheet load order

`ticket-hub/src/main.ts`:

1. `a11y.scss`
2. `theme.scss` — legacy accents scoped to `.v-application:not(.adminrevamp-theme)`
3. `status-badges.css`
4. `gitlab-theme.scss` — issue list/detail density
5. `adminrevamp-theme.scss` — shell, buttons, sidebar
6. `adminrevamp-gitlab-bridge.scss` — list page mapping

**Rule:** Never use Vue `:deep()` in global SCSS files — it compiles to invalid CSS.

---

## 5. Frontend module map

| Path | Responsibility |
|------|----------------|
| `src/constants/product.ts` | `PRODUCT_NAME = "CortexDesk"` |
| `src/api/frappe.ts` | `frappeCall`, `frappeGet`, `frappePut`, CSRF |
| `src/stores/workspace.ts` | `get_workspace_context`, org switch |
| `src/composables/useOrgAccess.ts` | Role-based nav/settings flags |
| `src/components/AppSidebar.vue` | Main navigation |
| `src/components/AppNavbar.vue` | Top bar |
| `src/components/SearchableDataTable.vue` | Reusable data tables |
| `src/views/` | Page-level routes |
| `src/views/settings/` | Settings sub-pages |

### 5.1 API gateway

```typescript
frappeCall(method, args, { httpMethod: "POST" | "GET" | "PUT" })
frappeGet(method, args)
frappePut(method, args)
```

Some Frappe methods require GET or PUT; default POST breaks email notification settings.

### 5.2 Tenancy guards (frontend)

When `tenancy_ready` is false (migrate lag), stores omit `cc_organization` from queries to avoid `Field not permitted` errors.

---

## 6. Hostname & branding (backend)

| Constant | Location |
|----------|----------|
| `PRODUCT_NAME` | `helpdesk/tenant/constants.py` |
| `WORKSPACE_HOST_SUFFIXES` | `cortexdesk.cortexcraft.com`, `cortexdesk.localhost`, + legacy |
| `parse_workspace_slug_from_host()` | `helpdesk/tenant/host.py` |
| `get_ticket_hub_ticket_url()` | `helpdesk/helpdesk/ticket_urls.py` |
| `ensure_cortexdesk_hosts.execute` | Registers Frappe Domain for cortexdesk hostname |

Login branding: `get_workspace_login_branding()` → `window.boot.workspace_host` in ticket_hub shell.

---

## 7. Build & deploy pipeline

```
ticket-hub/  yarn build | npm run build
    ↓
helpdesk/public/ticket_hub/assets/index-*.js|css
helpdesk/public/ticket_hub/hub-manifest.json
helpdesk/www/ticket_hub/index.html  (generated template)
    ↓
bench build --app helpdesk  → sites/assets symlink
```

Docker: `/workspace/ticket-hub-deploy.sh` automates sync + build + migrate.

`vite.config.ts` `base`: `/assets/helpdesk/ticket_hub/`

---

## 8. Testing architecture

| Layer | Tool | Location |
|-------|------|----------|
| Unit | Vitest | `ticket-hub/src/**/*.test.ts` |
| E2E | Playwright | `ticket-hub/e2e/` |
| API | Frappe unittest | `helpdesk/test_*.py` |

Key E2E tests:

- `navigation.spec.ts` — sidebar links visible + routes load
- `smoke.spec.ts` — shell + critical routes
- `api-settings.spec.ts` — settings API contracts

---

## 9. Security design

- Session cookies; CSRF on mutations
- `permission_query` / `has_permission` on HD Ticket server-side
- Workspace host validation in `validate_ticket_hub_host_access()`
- No secrets in frontend bundle
- Role-based UI hiding only — backend permissions unchanged

---

## 10. Legacy compatibility

| Item | Strategy |
|------|----------|
| `/helpdesk` desk SPA | Kept; agent login redirects to CortexDesk |
| `theme.scss` brand headers | Disabled under `.adminrevamp-theme` |
| Old host suffixes | Parsed in `WORKSPACE_HOST_SUFFIXES` tuple |
| Path `/ticket_hub` | Unchanged (avoid breaking bookmarks/assets) |

---

## 11. Mockup reference (Adminrevamp)

Target parity pages (visual reference from design phase):

1. **Organisations / Workspace** — org cards, green Enter, archive
2. **Tickets / Issues** — underline tabs, search toolbar, grey table headers
3. **Dashboard** — 5 KPI cards, org/assigned toggle, 3 charts
4. **Settings** — blue info banner, form cards, green Save

---

## 12. Related documents

- [README.md](./README.md) — setup & deploy
- [functional-specification.md](./functional-specification.md) — features & rules
- [cc-organization-tenancy.md](../cc-organization-tenancy.md) — tenancy
- [ticketflow-dsd.md](../ticketflow-dsd.md) — earlier DSD (superseded for branding)
