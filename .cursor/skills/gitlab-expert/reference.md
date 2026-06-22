# GitLab reference — Plan & adjacent features

Quick reference for the gitlab-expert skill. Not a substitute for official docs.

## Plan stage — issue tracking

### Core issue fields

| Field | Free | Notes |
|-------|------|-------|
| Title, description | Yes | Markdown, quick actions |
| Assignee | Yes | Single assignee default; multiple with quick actions |
| Labels | Yes | Scoped colors; key-value labels for custom fields |
| Milestone | Yes | Release/sprint grouping |
| Weight | Yes | Story points |
| Due date | Yes | |
| Time tracking | Yes | Estimate + spent (`/estimate`, `/spend`) |
| Confidential | Yes | Restrict visibility |
| Health status | Yes | on track / needs attention / at risk |
| Linked items | Yes | relates to, blocks, is blocked by |
| Design management | Yes | Figma/design uploads on issue |
| Comments / threads | Yes | Markdown, suggestions, reactions |
| Reactions / emoji | Yes | |
| Todo items in description | Yes | Checkboxes |
| Issue templates | Yes | `.gitlab/issue_templates/` |
| Service Desk | Ultimate | Email → issue; external customers |

### Boards

- Default Open / Closed columns plus custom lists (label, assignee, milestone, iteration, status).
- Drag-and-drop between lists (status/label workflow).
- Board scope filters: milestone, labels, assignee, weight, iteration.
- Multiple named boards per project.
- Group-level boards (Premium+).

### Hierarchy & planning (tiered)

| Feature | Tier |
|---------|------|
| Issues | Free |
| Issue boards | Free |
| Milestones | Free |
| Iterations | Premium |
| Epics | Premium |
| Roadmaps | Premium |
| Portfolio management | Ultimate |
| Objectives & key results | Ultimate |

### Search & reporting

- Issue search, exact code search (Zoekt, limited).
- GLQL / embedded views (Premium+).
- Value stream analytics, DORA metrics (Ultimate).
- Issue analytics, cycle analytics.

## Create / Verify — DevSecOps (not helpdesk scope)

- Git repositories, branches, protected branches.
- Merge requests: review, approvals, CODEOWNERS, merge trains, conflict resolution, Duo AI MR assist.
- CI/CD: `.gitlab-ci.yml`, pipelines, jobs, artifacts, environments, deployments.
- Container/package registry, Helm, Terraform modules.
- Security: SAST, DAST, dependency scanning, secret detection, compliance pipelines.

## Integrations (GitLab)

- Webhooks, project integrations (Slack, Jira, etc.).
- Jira issue ↔ GitLab issue/MR linking.
- Email notifications, digest.
- GitLab Duo: AI chat, code suggestions, issue → MR generation (paid tiers).

## TicketHub closest equivalents

| GitLab | TicketHub |
|--------|-----------|
| Issue | HD Ticket |
| Project | CC Project (within CC Organization) |
| Group | CC Organization |
| Label | Status + Priority + Type + tags (Desk) |
| Milestone | ❌ (no release milestone object) |
| Epic | ❌ |
| Issue board | Kanban by status |
| Weight | ❌ |
| Time tracking | ❌ (no native estimate/spent on ticket) |
| MR | ❌ (no code review) |
| CI/CD | ❌ |
| Service Desk email | Email → HD Ticket (IMAP) |
| Wiki | Knowledge base (HD Article) |
| Confidential issue | ➖ (permission-scoped tickets instead) |
