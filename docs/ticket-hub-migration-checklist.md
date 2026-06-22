# Ticket Hub — full Helpdesk migration checklist

Track parity with legacy `/helpdesk` (`desk/`). **Status:** `Done` | `Partial` | `Missing` | `Embed` (iframe bridge)

## Agent navigation

| Feature | Desk route | Ticket Hub | Status |
|---------|------------|------------|--------|
| Home widgets | `/home` | `/home` | Done |
| Ticket list | `/tickets` | `/` | Partial — filters/views/kanban pending |
| Ticket detail | `/tickets/:id` | `/tickets/:id` | Partial — rich editor, merge, SLA panel |
| New ticket | `/tickets/new` | `/tickets/new` | Partial — templates, rich text |
| Dashboard | `/dashboard` | `/dashboard` | Done |
| Search | `/search` | `/search` | Done |
| Notifications | `/notifications` | `/notifications` | Done |
| Contacts | `/contacts` | `/contacts` | Done |
| Knowledge base | `/kb` | `/kb` | Done |
| Article | `/kb/articles/:id` | `/kb/articles/:id` | Done |
| New article | `/articles/new/:id` | `/kb/new/:id` | Partial — opens article editor |
| Call logs | `/call-logs` | `/call-logs` | Done |
| Organisations | `/organisations` | `/workspace` | Done |
| Org members | `/organisations/members` | `/members` | Done |
| Projects | `/projects` | `/projects` | Done |
| Logout | auth store | navbar menu | Done |

## Settings (desk modal → `/settings/*`)

| Tab | Ticket Hub route | Status |
|-----|------------------|--------|
| Profile | `/settings/profile` | Done |
| General | `/settings/general` | Done |
| Admin (Agents) | `/settings/agents` | Done |
| Invite Agents | `/settings/invite` | Done |
| Organisation members | `/members` | Done |
| Ticket statuses | `/settings/statuses` | Done |
| Saved Replies | `/settings/saved-replies` | Done |
| Teams | `/settings/teams` | Done |
| SLA Policies | `/settings/sla` | Partial — list + core fields |
| SLA Escalation | `/settings/sla-escalation` | Done |
| Business Holidays | `/settings/holidays` | Done |
| Assignment Rules | `/settings/assignment-rules` | Partial |
| Field Dependencies | `/settings/field-dependencies` | Partial — list + enable toggle |
| Email Accounts | `/settings/email-accounts` | Partial — list + open in Desk |
| Email Notifications | `/settings/email-notifications` | Done |
| Telephony | `/settings/telephony` | Partial — HD Settings telephony fields |

## Customer portal

| Feature | Desk route | Ticket Hub | Status |
|---------|------------|------------|--------|
| My tickets | `/my-tickets` | `/portal/tickets` | Embed |
| Ticket detail | `/my-tickets/:id` | `/portal/tickets/:id` | Embed |
| New ticket | `/my-tickets/new` | `/portal/tickets/new` | Embed |
| Public KB | `/kb-public` | `/portal/kb` | Embed |

## Ticket workflow depth (post-route)

| Feature | Status |
|---------|--------|
| List saved views / kanban | Missing |
| Bulk reply / export | Missing |
| Rich text composer + attachments on reply | Partial |
| Saved replies in composer | Done |
| Custom fields / field dependencies on ticket | Missing |
| SLA panel on detail | Partial |
| Merge / split / delete ticket | Partial — delete done |
| Realtime socket updates | Missing |
| Telephony on ticket | Missing |

## Deploy

```bash
docker compose exec frappe bash /workspace/ticket-hub-deploy.sh
```

Hard refresh: `Ctrl+Shift+R` at `/ticket_hub`.
