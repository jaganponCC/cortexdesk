# SLA escalation and automation

Automatically emails configured **authority recipients** before an open ticket breaches its **first-response SLA deadline** (`response_by`) without a first agent reply (`first_responded_on`).

## Configuration (HD Settings)

| Field | Purpose |
|-------|---------|
| `enable_sla_escalation` | Master toggle |
| `sla_escalation_lead_time_minutes` | Minutes **before** `response_by` to send the warning |
| `sla_escalation_recipients` | Child table (`HD SLA Escalation Recipient`) of authority emails |

Desk UI: **Settings → SLA Escalation** (`desk/src/components/Settings/Sla/SlaEscalation.vue`).

API:

- `helpdesk.api.settings.sla_escalation.get_settings`
- `helpdesk.api.settings.sla_escalation.update_settings`

Access: Agent Manager / System Manager.

## Ticket tracking (HD Ticket)

| Field | Purpose |
|-------|---------|
| `creation` | Existing — ticket created at |
| `response_by` | Existing — first-response SLA deadline (from SLA policy) |
| `first_responded_on` | Existing — ticket **addressed** when set |
| `sla_escalation_email_sent` | Prevents duplicate escalation emails |
| `sla_escalation_sent_on` | Audit timestamp when escalation email was sent |

There is no separate `sla_deadline` column; **`response_by`** is the SLA deadline for first response.

## Background worker

- **Function:** `helpdesk.helpdesk.doctype.hd_ticket.sla_escalation.process_sla_escalations`
- **Schedule:** cron `*/10 * * * *` (every 10 minutes) in `helpdesk/hooks.py`

### Selection criteria

A ticket is escalated when **all** of the following are true:

1. SLA escalation enabled in HD Settings with at least one recipient
2. `sla` and `response_by` are set
3. `first_responded_on` is empty (not addressed)
4. `status_category == Open`
5. `sla_escalation_email_sent == 0`
6. `now >= response_by - lead_time_minutes`

### Race conditions & errors

1. **Claim row** with conditional SQL `UPDATE … WHERE sla_escalation_email_sent = 0`
2. Send email only if claim succeeded (`affected_rows > 0`)
3. On send failure: **reset** `sla_escalation_email_sent` so the next run retries
4. Per-ticket exceptions logged via `frappe.log_error` without stopping the batch

Respects `HD Settings.skip_email_workflow` (no email sent when enabled).

## Email template

`helpdesk/templates/emails/sla_escalation.html`

## E2E automation (Playwright)

Desk UI tests live under `desk/e2e/` (Playwright + TypeScript).

| Area | Spec |
|------|------|
| Settings UI, validation, persistence | `desk/e2e/tests/sla-escalation-settings.spec.ts` |
| Time-mocked escalation trigger | `desk/e2e/tests/sla-escalation-trigger.spec.ts` |
| Ticket lifecycle + SLA interception | `desk/e2e/tests/ticket-lifecycle.spec.ts` |

**Prerequisites**

1. Copy `desk/e2e/.env.example` → `desk/e2e/.env` and set `E2E_BASE_URL`, agent credentials.
2. Enable helpers on the bench site: `developer_mode = 1` **or** `allow_e2e_helpers = 1` in `site_config.json`.
3. `cd desk && yarn install && npx playwright install chromium`
4. Run: `yarn test:e2e`

**Backend test hooks** (`helpdesk/api/e2e_support.py`): seed tickets with pinned `response_by`, run `process_sla_escalations` at a mocked `now`, inspect Email Queue, snapshot/restore HD Settings. Disabled in production unless explicitly allowed.

**Time mocking:** Browser clock (`page.clock`) validates lead-hours UI stability; server clock is mocked via `run_sla_escalation_job(mock_now)` with `seed_escalation_ticket(base_now=…)` so deadlines align with the synthetic timeline.

**Selectors:** `data-testid` on `SlaEscalation.vue`, settings nav (`settings-nav-sla-escalation`), ticket create/detail/merge controls.

## Related docs

- [architecture.md](./architecture.md) — system overview
- [cc-organization-tenancy.md](./cc-organization-tenancy.md) — org-scoped tickets
