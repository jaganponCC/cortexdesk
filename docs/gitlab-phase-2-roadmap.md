# GitLab parity — Phase 2 roadmap

**Branch:** `phase-2`  
**Status:** P0 ✅ · P1 ✅ · P2 ✅ · Phase C dashboard ✅ · **Phase D GitLab UI** ✅ (2026-06-05) · P3 open

Phase 1 (`cc-tickets`) implements **§1 Work items & ticket lifecycle** and **§8 Time tracking & reporting**.

Phase 2 covers all remaining comparison sections on branch `phase-2`.

---

## Phase 2 scope by section

### §2 Boards & views

| Feature | Priority | Status |
|---------|----------|--------|
| Multiple kanban boards per org | P2 | ✅ status / priority boards |
| Board columns by assignee / priority / label | P2 | ✅ status / priority / assignee kanban |
| Swimlanes | P3 | — |
| Saved views / pinned filters (Desk parity) | P0 | ✅ |
| Group-by assignee on list | P1 | ✅ |
| Advanced filter builder | P0 | ✅ |
| Milestone filter on board | P2 | ✅ list milestone picker |

### §3 Comments & collaboration

| Feature | Priority | Status |
|---------|----------|--------|
| @mention agents in internal notes | P0 | ✅ |
| Realtime ticket list (Socket.IO) | P0 | ✅ |
| Comment reactions in TicketHub | P3 | — |
| To-do checkboxes in description | P3 | — |

### §4 Planning hierarchy

| Feature | Priority | Status |
|---------|----------|--------|
| Milestones / release grouping | P2 | ✅ `milestone` field |
| Epics / parent initiatives | P2 | partial — GitLab epic panel on `parent_ticket` |
| Sub-tasks / parent ticket | P2 | ✅ `parent_ticket` + sub-task list |
| Iterations / roadmaps | P3 | — |

### §5 Organization & permissions (gaps)

| Feature | Priority | Status |
|---------|----------|--------|
| SSO (SAML/OIDC) for enterprise | P1 | deferred (Frappe auth) |
| Audit log export | P2 | ✅ dashboard export |
| Custom Frappe roles per org | P3 | — |

### §6 Customer experience (gaps)

| Feature | Priority | Status |
|---------|----------|--------|
| Native Vue customer portal (drop iframe) | P1 | ✅ tickets + KB |
| CSAT dashboard | P1 | ✅ rating cards + distribution |
| Enhanced feedback analytics | P2 | ✅ team/type breakdown, response rate, low scores |

### §7 SLA & automation (gaps)

| Feature | Priority | Status |
|---------|----------|--------|
| Complete assignment rules UI in TicketHub | P1 | ✅ |
| User-facing automation rules (if-this-then-that) | P2 | ✅ create / update / status / priority / assign |

### §8 Time tracking (remaining after Phase 1)

| Feature | Priority | Status |
|---------|----------|--------|
| Custom saved report widgets | P2 | ✅ dashboard saved reports |
| DORA / value stream analytics | ➖ N/A | — |

### §9 Knowledge

| Feature | Priority | Status |
|---------|----------|--------|
| Suggested KB articles on ticket detail | P1 | ✅ |
| Project wiki | Low | — |

### §10 Notifications

| Feature | Priority | Status |
|---------|----------|--------|
| Outbound webhooks on ticket events | P1 | ✅ |
| Slack integration | P3 | — |
| Email digest | P3 | — |

### §11 Integrations

| Feature | Priority | Status |
|---------|----------|--------|
| Click-to-call from TicketHub ticket | P1 | ✅ tel: link on contact |
| Jira sync | Only if customer-driven | — |
| AI suggested replies | P3 | — |

### §12 Search & admin

| Feature | Priority | Status |
|---------|----------|--------|
| Advanced filter builder | P0 | ✅ |
| Field dependencies on create/detail forms | P0 | ✅ |

---

## Delivery summary

1. **P0 bundle** — saved views, advanced filters, field dependencies, @mentions, realtime list ✅  
2. **P1 bundle** — webhooks, KB suggest, assignment UI, group-by assignee, CSAT dashboard, native portal (tickets), click-to-call ✅  
3. **P2 bundle** — milestones, sub-tasks, multi-board kanban, audit export, automation rules, saved reports ✅  
4. **Phase C** — Freshdesk-style dashboard (KPI row, donut/bar charts, navy Create CTA) ✅  
5. **Phase D** — GitLab-first agent UI (issue list/board/detail/create, epic sidebar) ✅ — see [gitlab-ui-phase-d.md](./gitlab-ui-phase-d.md)

---

## Remaining backlog (P3 + partials)

| # | Feature | Priority | Notes |
|---|---------|----------|-------|
| 1 | Swimlanes | P3 | Kanban enhancement |
| 2 | Comment reactions in TicketHub | P3 | Desk/API exists |
| 3 | To-do checkboxes in description | P3 | TipTap task list |
| 4 | Epics / initiatives | P2 partial | `parent_ticket` only; no Epic DocType |
| 5 | Enhanced CSAT analytics | P2 | ✅ team/type, response rate, low scores |
| 6 | Issue-style templates | P2 | ✅ template picker + `/tickets/new/:templateId` |
| 7 | Type-specific status workflows | P2 partial | Types exist; shared workflow |
| 8 | Slack integration | P3 | |
| 9 | Email digest | P3 | |
| 10 | AI suggested replies | P3 | |
| 11 | Project wiki | Low | |
| 12 | Custom Frappe roles per org | P3 | |
| 13 | SSO (SAML/OIDC) | P1 deferred | Frappe auth |
| 14 | Jira sync | customer-driven | |

**Count:** 12 tracked items — **10 P3/low**, **1 P2 partial**, **1 deferred**, **1 customer-driven**.  
**Merge:** `phase-2` → `cc-tickets` still pending after validation.

---

## Branch workflow

```bash
git checkout phase-2
git pull origin phase-2
# After validation, merge to cc-tickets when ready for main
```

Update [gitlab-vs-tickethub-comparison.md](./gitlab-vs-tickethub-comparison.md) as items ship.
