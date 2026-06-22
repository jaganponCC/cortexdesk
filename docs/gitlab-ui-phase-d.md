# GitLab-first agent UI (Phase D)

**Branch:** `phase-2`  
**Status:** ✅ Core complete (2026-06-05)  
**Scope:** Agent ticket flows — list, board, detail, create. Dashboard and portal keep existing styling.

## Goal

GitLab-inspired layout and density for core issue tracker views without a pixel-perfect full-app clone. Reuses existing `parent_ticket` / sub-task APIs; no new Epic DocType in this phase.

## Delivered

| Item | Status | Notes |
|------|--------|-------|
| Design tokens (`gitlab-theme.scss`) | ✅ | Borders, sidebar blocks, issue header, list, board, create |
| `IssueSidebarBlock` component | ✅ | GitLab-style right-rail sections |
| Ticket detail header | ✅ | Breadcrumb, `#id` badge, meta chips |
| `TicketEpicPanel` | ✅ | Parent link, child list, progress, milestone chip |
| Lifecycle API enrichment | ✅ | `parent_info`, `hierarchy` on `get_lifecycle_context` |
| Issue list reskin | ✅ | “Issues” title, view tabs, filter bar, muted table |
| Issue board reskin | ✅ | Muted columns, link-style IDs, status chips on cards |
| New issue form | ✅ | Two-column layout; metadata in sidebar |
| Context / lifecycle / KB panels | ✅ | Sidebar blocks; hierarchy in epic panel |

## Not in Phase D

- Comment reactions, swimlanes, Slack (P3 backlog)
- `CC Epic` DocType (optional long-term)
- Dashboard / portal / settings visual changes
- App navbar / global shell reskin

## Files

- `ticket-hub/src/styles/gitlab-theme.scss`
- `ticket-hub/src/components/IssueSidebarBlock.vue`
- `ticket-hub/src/components/TicketEpicPanel.vue`
- `ticket-hub/src/components/TicketKanbanView.vue`
- `ticket-hub/src/views/TicketDetailView.vue`
- `ticket-hub/src/views/TicketListView.vue`
- `ticket-hub/src/views/TicketCreateView.vue`
- `ticket-hub/src/components/TicketContextPanel.vue`
- `ticket-hub/src/components/TicketLifecyclePanel.vue`
- `ticket-hub/src/components/TicketSuggestedArticles.vue`
- `helpdesk/api/ticket_lifecycle.py` — `parent_info`, `hierarchy`

## Validation

1. `/ticket_hub/tickets` — dense “Issues” list or “Board” kanban  
2. `/ticket_hub/tickets/new` — two-column new issue form  
3. Ticket detail — GitLab header + sidebar blocks + epic panel  
4. Parent/child tickets — epic panel progress and links  
