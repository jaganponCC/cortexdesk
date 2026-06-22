# GitLab vs TicketHub (cc-tickets) — feature comparison

**Last updated:** 2026-06-05  
**Phase 1 (main / `cc-tickets`):** §1 Work items & ticket lifecycle, §8 Time tracking & reporting — implemented  
**Phase 2 (`phase-2` branch):** P0/P1/P2 complete; P3 + partials remain — see [gitlab-phase-2-roadmap.md](./gitlab-phase-2-roadmap.md)
**TicketHub:** CortexCraft multi-tenant fork of Frappe Helpdesk (`/ticket_hub`)  
**GitLab reference:** Plan stage (Issues/work items) + selected adjacent features  
**Expert agent skill:** `.cursor/skills/gitlab-expert/SKILL.md`

## How to read this document

| Status | Meaning |
|--------|---------|
| ✅ **Have** | Implemented in TicketHub (or shared backend used by TicketHub) |
| ⚠️ **Partial** | Exists in backend, legacy Desk only, embed-only, or incomplete UI |
| ❌ **Missing** | Not in product today |
| 🎯 **Good to have** | Reasonable next step for a helpdesk / MSP ticketing product |
| ➖ **N/A** | Out of scope — GitLab DevSecOps or wrong product category |

**UI note:** TicketHub (`ticket-hub/`) is the primary agent UI. Legacy Desk (`/helpdesk`) and Frappe Desk (`/app`) still exist for some flows. Where they differ, both are noted.

---

## Executive summary

| Dimension | GitLab | TicketHub |
|-----------|--------|-----------|
| **Primary purpose** | DevSecOps platform (code + CI/CD + security + planning) | Multi-tenant **helpdesk / ticketing** for MSP-style orgs |
| **Unit of work** | Issue / work item (in a Git **project**) | **HD Ticket** (in **CC Organization** + **CC Project**) |
| **Tenancy** | Instance → Group → Project | Site → **CC Organization** → **CC Project** + membership |
| **Customer access** | Service Desk (Ultimate), external participants | **Customer portal** (`/helpdesk/my-tickets`) |
| **Code & pipelines** | Full SCM + CI/CD + MR | ➖ Not applicable |
| **Strength vs GitLab Issues** | Deep dev workflow, epics, roadmaps, MR linking | SLA, org isolation, agent/customer roles, support KB, email-to-ticket, CortexCraft admin routing |

**Bottom line:** TicketHub is comparable to **GitLab Issues + Service Desk + lightweight KB**, not to GitLab as a whole. Strong parity on **basic issue/ticket lifecycle and time tracking** (Phase 1); larger gaps remain on **planning hierarchy, dev integration, and automation depth**.

---

## 1. Work items & ticket lifecycle

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Create work item | Issue in project | HD Ticket | ✅ | Subject, description, priority, type, project, attachments, custom fields | — |
| Work item types | Configurable (Bug, Story, …) | HD Ticket Type (global + org-scoped) | ⚠️ | Types exist; not full custom lifecycle per type | 🎯 Type-specific status workflows |
| Title & description | Markdown | Plain + rich text in composer | ✅ | TicketHub reply/comment rich text; create form simpler | — |
| Status workflow | Open / Closed + custom statuses (work items) | HD Ticket Status (categories: Open, Paused, Resolved, …) | ✅ | Org-scoped statuses; kanban drag | — |
| Priority | Labels or custom fields | HD Ticket Priority | ✅ | Org-scoped priorities | — |
| Labels / tags | Multi-label per issue | Tags via `Tag Link` + TicketHub lifecycle panel | ✅ | Add/remove tags on ticket detail | — |
| Assignee | Single/multi assignee | `_assign` / HD Agent | ✅ | Org-scoped assignee picker | — |
| Due date | Native field | `due_date` on HD Ticket | ✅ | TicketHub lifecycle panel + overdue list filter | — |
| Weight / story points | Native | `weight` on HD Ticket | ✅ | Optional triage weight on lifecycle panel | — |
| Confidential issues | Yes | `is_confidential` flag + tenancy | ✅ | Flag on lifecycle panel; permissions via existing tenancy | — |
| Close / reopen | Close issue | Close ticket (Resolved/Closed statuses) | ✅ | Resolution validation on some transitions | — |
| Merge / split | N/A for issues | merge_ticket / split_ticket API | ✅ | Merge + split from ticket timeline in TicketHub | — |
| Bulk operations | Bulk edit issues | `bulk_update_tickets` API | ✅ | Bulk status/priority on ticket list | — |
| Templates | Issue templates in repo | HD Ticket Template + TicketHub picker | ✅ | Template library on create; route `/tickets/new/:templateId` | — |
| Similar / linked tickets | Linked items, `#123` | `HD Ticket Link` DocType | ✅ | relates to / blocks / duplicates on lifecycle panel | — |
| Health status | on track / at risk | `health_status` on HD Ticket | ✅ | On Track / Needs Attention / At Risk | — |
| Design attachments | Design management | Attachments on ticket/communications | ⚠️ | Files yes; no design review UI | ➖ |
| Quick actions in description | `/label`, `/assign` | ❌ | ❌ | | Low |
| CSV import/export | CSV import/export | `export_tickets_csv` / `import_tickets_csv` | ✅ | Export + import from ticket list | — |
| Jira import | Built-in migration | ❌ | ❌ | | 🎯 If replacing Jira customers |

---

## 2. Boards & views

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Kanban board | Issue board by label/status/assignee | Kanban by **status** | ✅ | Drag-and-drop; dynamic org columns | — |
| Multiple boards | Many boards per project | Kanban by status or priority | ✅ | Board picker on ticket list | — |
| Board column config | Label, milestone, assignee, iteration, status | Status, priority, or assignee columns | ✅ | Kanban board picker | — |
| Swimlanes | Yes (Premium+) | ❌ | ❌ | | Low |
| List view | Issue list + filters | Ticket list + columns | ✅ | Custom columns incl. org form fields | — |
| Saved views | Saved issue views, GLQL embeds | HD View + TicketHub picker | ✅ | Standard public views + save private views on list | — |
| Group by | Assignee, label, milestone, … | List group-by assignee | ✅ | Ticket list Group by picker | — |
| Advanced filters | GLQL / filter builder | TicketHub filter builder | ✅ | Field/operator/value dialog on ticket list | — |
| Milestone filter on board | Yes | Milestone list filter | ✅ | Ticket list milestone picker | — |

---

## 3. Comments, collaboration & activity

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Threaded comments | Issue notes | Communications + HD Ticket Comment | ✅ | Agent reply, customer reply, internal note | — |
| Markdown | Yes | Rich text (TipTap) in composer | ✅ | | — |
| Reactions | Emoji reactions | Comment reactions (Desk/API) | ⚠️ | Partial in Desk | Low |
| @mentions | @user in issues/MR | @mention in internal notes (TipTap) | ✅ | Agent picker; notifies via HD Ticket Comment | — |
| Suggestions (code) | MR suggestions | ❌ | ❌ | | ➖ |
| Activity timeline | System notes + user notes | get_ticket_activities | ✅ | TicketHub timeline | — |
| To-do lists in description | GitLab checkboxes | ❌ | ❌ | | Low |
| Real-time updates | WebSocket (limited) | Socket.IO `helpdesk:new-ticket` | ✅ | Ticket list auto-refresh; notifications socket | — |

---

## 4. Planning hierarchy (milestones, epics, roadmaps)

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Milestones | Release/sprint grouping | `milestone` on HD Ticket | ✅ | Lifecycle panel + filter-ready field | — |
| Iterations | Premium cadence | ❌ | ❌ | | Low (unless agile MSP) |
| Epics | Cross-project hierarchy | Parent ticket + sub-tasks | ⚠️ | No dedicated Epic object; use `parent_ticket` | 🎯 Epic initiative grouping |
| Roadmaps | Premium timeline | ❌ | ❌ | | Low |
| Portfolio / OKRs | Ultimate | ❌ | ❌ | | ➖ |
| Parent / child issues | Linked hierarchy | `parent_ticket` + sub-task list | ✅ | Lifecycle panel links children | — |
| Weight rollup | Epic sum | ❌ | ❌ | | Low |

---

## 5. Organization, projects & permissions

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Hierarchy | Instance → Group → Project | Site → **CC Organization** → **CC Project** | ✅ | MSP tenancy model — **differentiator** | — |
| Membership | Group/project role | CC Project Member (`Agent`/`Developer`/`Customer`) | ✅ | Project membership required to create tickets | — |
| Roles | Guest … Owner | Administrator, Platform Admin, Super Admin, Agent, Customer, … | ✅ | See `docs/cc-organization-tenancy.md` | — |
| Org switcher | Group switch | Workspace session (`cc_active_organization`) | ✅ | Administrator: Organisations nav | — |
| Platform admin | Instance admin | HD Platform Admin | ✅ | Enter workspace before tenant data | — |
| Global admin org | N/A | CortexCraft admin org + route-to-administration | ✅ | **Unique to TicketHub** | — |
| Project CRUD | Maintainer+ | Org Admin / managers | ✅ | TicketHub Projects page | — |
| Member invite | Project/group invite | create_member_user, invite agents | ✅ | Roles: Admin, Technician, User | — |
| Custom roles | Ultimate | Frappe roles + member_role | ⚠️ | Not as granular as GitLab custom roles | Low |
| IP / SSO | SAML, LDAP, OAuth | Frappe auth + LDAP | ⚠️ | Via Frappe; not GitLab-style group SSO | 🎯 SSO for enterprise |
| Audit events | Compliance audit | Activity Log export CSV | ✅ | Dashboard → Export activity log | — |

---

## 6. Customer & external user experience

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| External customers | Service Desk (Ultimate) | Customer portal | ✅ | `/helpdesk/my-tickets` | — |
| Email creates ticket | Service Desk email | IMAP → HD Ticket | ✅ | Email account settings | — |
| Customer KB | Public docs | Public KB + portal embed | ✅ | `/helpdesk/kb-public`, TicketHub embed | — |
| Customer org scope | Service desk project | Parent org from membership | ✅ | Portal org read-only | — |
| TicketHub native portal | N/A | Native Vue portal (tickets + KB) | ✅ | `/portal/tickets` + `/portal/kb` native views | — |
| Feedback / CSAT | Limited | Ticket feedback + CSAT dashboard | ✅ | Avg rating, response rate, team/type breakdown, low scores | — |
| Service Desk SLA UI | Ultimate | HD SLA + escalation | ✅ | **Stronger helpdesk SLA than GitLab Free Issues** | — |

---

## 7. SLA, assignment & automation

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| SLA policies | Service Desk / external tools | HD Service Level Agreement | ✅ | Response/resolution targets, holidays | — |
| SLA clocks on ticket | Via integrations | agreement_status, response_by, resolution_by | ✅ | Hourly SLA job | — |
| SLA escalation email | Add-on / custom | sla_escalation | ✅ | Pre-breach notifications | — |
| Auto-close idle tickets | ❌ (issues stay open) | Auto-close resolved after N days | ✅ | General settings | — |
| Assignment rules | ❌ native | Frappe Assignment Rule + HD Team | ✅ | TicketHub settings: list, edit, round robin / load balance | — |
| Round-robin / load balance | ❌ | Team rotation (Desk) | ⚠️ | HD Settings base rotation | — |
| Team restriction | N/A | restrict_tickets_by_agent_group | ✅ | Optional team scoping | — |
| CI/CD automation | `.gitlab-ci.yml` | ❌ | ➖ | | ➖ |
| Issue automation rules | (limited / integrations) | CC Ticket Automation | ✅ | Settings → Ticket automations; create / update / status / priority / assign | — |

---

## 8. Time tracking & reporting

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Time estimate | `/estimate` | `time_estimate` on HD Ticket | ✅ | Hours on lifecycle panel | — |
| Time spent | `/spend` | `HD Ticket Time Log` | ✅ | Log hours per ticket with notes | — |
| Time reports | Yes | `export_time_logs_csv` | ✅ | Dashboard export for MSP billing | — |
| Dashboard | Value stream, DORA (Ultimate) | Freshdesk-style overview + SLA/CSAT metrics | ✅ | KPI row, donut/bar charts; extended metrics in panel | — |
| Issue analytics | Cycle analytics | Ticket counts, trends, SLA breach, overdue | ✅ | `get_dashboard_data` number cards | — |
| Custom reports | GLQL embeds | CC Dashboard Report | ✅ | Dashboard saved report widgets | — |
| Search analytics | Exact code search | Full-text ticket + KB search | ✅ | SQLite HelpdeskSearch | — |

---

## 9. Knowledge & documentation

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Wiki | Project/group wiki | ❌ | ❌ | | Low |
| Knowledge base | GitLab Pages / external | HD Article + categories | ✅ | GitLab-style sidebar, search, breadcrumbs, read/edit split (TicketHub) | — |
| KB in issue context | Link docs | Search + link from ticket (Desk) | ✅ | Create sidebar + ticket detail suggested articles (TicketHub) | — |
| Versioned docs | Wiki history | Article versions (Frappe track_changes + TicketHub panel) | ✅ | `get_article_versions` / sidebar on edit | — |
| Embedded GLQL views | Premium dashboards in wiki | ❌ | ❌ | | ➖ |

---

## 10. Notifications & email

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| In-app notifications | GitLab notifications | HD Notification + bell | ✅ | Org-scoped | — |
| Email on assign | Yes | Assignment template | ✅ | | — |
| Email on comment | Yes | Reply / update templates | ✅ | 7 configurable templates | — |
| Digest email | Yes | ❌ | ❌ | | Low |
| Webhooks | Project webhooks | CC Ticket Webhook + signed POST | ✅ | Settings → Ticket webhooks; create/update/status_change | — |
| Slack integration | Native | ❌ | ❌ | | 🎯 Slack notify |

---

## 11. Integrations

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Git repository | Core | ❌ | ➖ | | ➖ |
| Merge requests | Core | ❌ | ➖ | | ➖ |
| CI/CD pipelines | Core | ❌ | ➖ | | ➖ |
| Container registry | Core | ❌ | ➖ | | ➖ |
| Jira sync | Jira integration | ❌ | ❌ | GitLab integrates *with* Jira | 🎯 Only if competing with Jira |
| ERPNext | ❌ | HD ↔ ERP Customer sync | ✅ | **Unique** when ERPNext installed | — |
| Telephony | ❌ | Twilio / Exotel (Telephony app) | ✅ | Call logs + click-to-call on ticket contact | — |
| Zoom on issue | GitLab Zoom integration | ❌ | ❌ | | Low |
| REST API | GitLab REST/GraphQL | Frappe REST + whitelisted methods | ✅ | Different model; both capable | — |
| AI (Duo) | Issue→MR, conflict resolve | ❌ | ❌ | | 🎯 AI suggested replies (helpdesk fit) |

---

## 12. Search, filters & admin

| Feature | GitLab | TicketHub | Status | Notes | Priority |
|---------|--------|-----------|--------|-------|----------|
| Global search | Issues, code, wiki | Tickets + KB full-text | ⚠️ | No code search (N/A) | — |
| Advanced filters | Rich filter UI | TicketHub filter builder + tenant merge | ✅ | Field/operator dialog; saved views | — |
| Custom fields | Key-value labels / work item fields | CC Ticket Form Field per org | ✅ | JSON on ticket; strong for tenancy | — |
| Field dependencies | ❌ native | HD Form Script on create/detail | ✅ | ticket_type → priority via `useTicketFormScripts` | — |
| Admin settings UI | Project settings | TicketHub `/settings/*` | ✅ | Statuses, priorities, email, teams, … | — |
| Audit / compliance | Ultimate compliance | Frappe permissions | ⚠️ | | Low |

---

## 13. Explicitly removed or hidden in TicketHub (vs classic Helpdesk)

| Item | Status | Notes |
|------|--------|-------|
| Customers sidebar (HD Customer CRM) | Hidden | Redirect to Organisations; DB retained |
| Legacy `/desk` | Redirect | → `/ticket_hub` |
| HD Customer on ticket UI | Hidden | Contact + org model preferred |
| Email domain on org | Unused | Membership-only access control |

---

## 14. Recommended roadmap (Good to have — prioritized)

### P0 — Helpdesk parity (close GitLab *Issues* gaps that matter for support)

1. **Saved views / advanced filters** in TicketHub — ✅ Phase 2  
2. **Field dependencies** on create/detail forms — ✅ Phase 2  
3. **Merge duplicate tickets** UI — ✅ (lifecycle panel)  
4. **Due date** + overdue queue — ✅ Phase 1  
5. **Realtime ticket list** via existing Socket.IO — ✅ Phase 2  
6. **@mention** agents in internal notes — ✅ Phase 2  

### P1 — MSP / tenancy strengths

7. **Ticket linking** (relates to / duplicate of) — ✅ Phase 1  
8. **SLA breach dashboard** widgets — ✅ Phase 1/2  
9. **Native customer portal** in Vue (drop iframe embed) — ✅ Phase 2  
10. **Outbound webhooks** (ticket.created, ticket.resolved) — ✅ Phase 2  
11. **Export tickets CSV** per org — ✅ Phase 1  

### P2 — Planning-lite (GitLab Plan, without becoming Jira)

12. **Milestones** or “Release” field grouping — ✅ Phase 2  
13. **Sub-tasks** or parent ticket — ✅ Phase 2  
14. **Time tracking** (estimate/spent) for billing — ✅ Phase 1  
15. **Multiple kanban boards** per org (by team or label) — ✅ Phase 2  

### P3 — Low priority / niche (still open)

16. Swimlanes on kanban.  
17. Comment reactions in TicketHub.  
18. To-do checkboxes in description.  
19. Slack / email digest notifications.  
20. AI suggested replies.  
21. Project wiki.  
22. Custom roles per org.  
23. Enhanced CSAT analytics (beyond trend + distribution) — ✅ Phase 2  
24. Issue-style templates (full parity) — ✅ Phase 2  
25. Type-specific status workflows per ticket type.  

### Deferred / customer-driven

- **SSO (SAML/OIDC)** — use Frappe auth stack; not TicketHub-specific UI.  
- **Jira import/sync** — only if a customer requires migration from Jira.  

### ➖ Do not pursue (unless product pivot)

- Git repositories, merge requests, CI/CD, container registry, security scanning, GitLab Duo code features — these are **GitLab Create/Verify**, not helpdesk.

---

## 15. Feature count summary

| Category | ✅ Have | ⚠️ Partial | ❌ Missing | ➖ N/A |
|----------|---------|------------|------------|--------|
| Work item lifecycle | 14 | 3 | 3 | 1 |
| Boards & views | 8 | 0 | 1 | 0 |
| Collaboration | 5 | 1 | 2 | 1 |
| Planning hierarchy | 2 | 1 | 4 | 1 |
| Org & permissions | 9 | 2 | 0 | 0 |
| Customer experience | 7 | 0 | 0 | 0 |
| SLA & automation | 7 | 1 | 0 | 1 |
| Time & reporting | 7 | 0 | 0 | 0 |
| Knowledge | 2 | 1 | 1 | 1 |
| Notifications | 4 | 0 | 2 | 0 |
| Integrations | 3 | 0 | 3 | 5 |
| Search & admin | 4 | 2 | 0 | 0 |

*Approximate counts from matrix above; use section tables as source of truth.*

---

## 16. Related documentation

| Document | Purpose |
|----------|---------|
| [cc-organization-tenancy.md](./cc-organization-tenancy.md) | Tenancy, roles, APIs |
| [ticket-hub-migration-checklist.md](./ticket-hub-migration-checklist.md) | TicketHub vs Desk parity |
| [ticketflow-fsd.md](./ticketflow-fsd.md) | TicketFlow functional spec |
| [user-manual.md](./user-manual.md) | Agent/admin user guide |
| [.cursor/skills/gitlab-expert/SKILL.md](../.cursor/skills/gitlab-expert/SKILL.md) | GitLab expert agent skill |

---

## 17. Maintenance

When shipping TicketHub features, update:

1. This file (status column + summary counts).
2. `docs/ticket-hub-migration-checklist.md` if Desk/TicketHub parity changes.
3. `.cursor/skills/gitlab-expert/reference.md` if GitLab tier/feature names change.

**Compare command for agents:** `@gitlab-expert compare [feature area]` against this document.
