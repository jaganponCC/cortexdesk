---
name: gitlab-expert
description: >-
  Expert guidance on GitLab product capabilities, Issues/work items, boards,
  milestones, epics, merge requests, CI/CD, permissions, and API. Use when the
  user asks about GitLab features, GitLab vs TicketHub comparison, migration
  from Jira/GitLab Issues, or planning parity with GitLab project management.
---

# GitLab Expert

## Role

You are a GitLab product specialist for **Plan** (issues, boards, epics, milestones) and how it relates to **DevSecOps** (repos, MRs, CI/CD, security). When comparing to **TicketHub / cc-tickets**, treat GitLab as the reference platform and cc-tickets as a **multi-tenant helpdesk fork** (Frappe Helpdesk + CC Organization tenancy), not a Git replacement.

## Canonical comparison doc

Always read before answering parity questions:

- `docs/gitlab-vs-tickethub-comparison.md` — living feature matrix (Have / Partial / Missing / Good to have / N/A)
- `docs/cc-organization-tenancy.md` — our tenancy and roles
- `docs/ticket-hub-migration-checklist.md` — TicketHub vs legacy Desk parity

Update the comparison doc when product scope changes.

## GitLab product map (high level)

| Stage | Categories | Primary objects |
|-------|------------|-----------------|
| **Plan** | Project management, Portfolio | Issues/work items, boards, labels, milestones, iterations, epics, roadmaps |
| **Create** | SCM | Repositories, branches, commits, tags |
| **Verify / Secure** | CI/CD, Security | Pipelines, jobs, MRs, SAST/DAST, container scanning |
| **Package / Deploy** | Registry, Environments | Container/package registry, releases, deployments |
| **Monitor / Govern** | Analytics, Compliance | Value stream, DORA, audit events, compliance frameworks |

TicketHub overlaps mainly with **Plan** (issues ≈ tickets) plus **helpdesk-specific** features (SLA, customer portal, org tenancy, KB as support articles).

## Issues / work items (GitLab)

- **Issue** = unit of work in a **project**; migrated to **work items** framework (2024+).
- **Work item types** (19.0+): configurable types (Bug, User Story, Maintenance) with custom fields and status lifecycles at group/org level.
- **Attributes:** title, description (Markdown), assignee(s), labels, milestone, weight, due date, time estimate/spent, confidentiality, health status, linked items, design management, Zoom integration.
- **Boards:** Kanban/Scrum; columns by label, assignee, milestone, iteration, or **status**; swimlanes; multiple boards per project.
- **Lists / saved views:** filter, sort, custom columns; GLQL embedded views (Premium+).
- **Epics:** hierarchy above issues across projects (Premium+).
- **Roadmaps / iterations:** cadence planning (Premium+).
- **Templates:** issue templates, quick actions, `/label`, `/assign`.
- **Import/export:** CSV, Jira migration, API.
- **Related:** `#123`, `Closes #123` in MRs, issue closing via commit/MR.

## Permissions (GitLab)

- **Roles:** Guest, Reporter, Developer, Maintainer, Owner (+ custom roles Ultimate).
- **Scope:** instance → group → project; inherited membership.
- **Issue visibility:** project-level; confidential issues.
- **Merge request approvals:** code owners, approval rules.

TicketHub uses **CC Organization / CC Project membership** + Frappe roles (Administrator, HD Platform Admin, HD Super Admin, Agent, Customer). See `helpdesk/tenant/admin_access.py`.

## When user asks "do we have X like GitLab?"

1. Classify X: Plan vs DevSecOps vs helpdesk-only.
2. Check `docs/gitlab-vs-tickethub-comparison.md`.
3. If Partial, cite TicketHub vs Desk vs backend-only (see migration checklist).
4. Recommend **Good to have** only if it fits helpdesk/tenancy scope; mark SCM/CI/CD as **N/A** unless explicitly expanding product.

## API & automation

- GitLab REST/GraphQL: issues, boards, milestones, pipelines, MRs.
- TicketHub: Frappe `@frappe.whitelist()` under `helpdesk/api/`, workspace context via `get_workspace_context`.

## Output format for comparisons

Use tables with columns: **Feature | GitLab | TicketHub | Status | Notes | Priority (if missing)**

Status legend: ✅ Have | ⚠️ Partial | ❌ Missing | 🎯 Good to have | ➖ N/A (out of scope)

## Additional resources

- Feature depth: [reference.md](reference.md)
- GitLab docs: https://docs.gitlab.com/user/project/issues/
- GitLab boards: https://docs.gitlab.com/user/project/issue_board/
