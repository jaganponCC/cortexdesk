---
name: ticketflow-regression-guard
description: Monitor TicketFlow (ticket-hub) fixes so settings and core flows do not regress each other. Use when fixing ticket-hub settings, frappe API gateway, tenancy fields, email notifications, or adding new TicketFlow features.
---

# TicketFlow regression guard

## When to apply

- Any change under `ticket-hub/src/views/settings/`
- Changes to `ticket-hub/src/api/frappe.ts`
- Tenancy-related list/filter changes (`cc_organization`, `cc_project`)
- Porting features from `desk/src/components/Settings/`

## Pre-change checklist

1. Read impact: which settings tabs share APIs or stores?
2. Confirm HTTP method on whitelisted backend (`GET`/`PUT` vs `POST`).
3. If touching tenancy fields, gate on `workspace.context.tenancy_ready`.
4. Do **not** remove desk/helpdesk code; port visibility only.

## Post-change verification (run in order)

```bash
# 1. Schema
bench --site <site> execute helpdesk.setup.verify_local_deploy.execute

# 2. Backend unit
bench --site <site> run-tests --module helpdesk.api.settings.test_email_notifications

# 3. Ticket-hub unit
cd ticket-hub && npm run test:unit

# 4. Ticket-hub e2e (smoke first)
cd ticket-hub && npm run test:smoke
cd ticket-hub && npm run test:e2e
```

## Settings isolation rules

| Page | Must use | Must NOT use |
|------|----------|--------------|
| Email notifications | `frappeGet` / `frappePut` on `email_notifications.*` | POST on GET-only endpoints |
| Email accounts | `create_email_account` API | Raw `frappe.client.insert` |
| SLA escalation | `sla_escalation.get_settings` / `update_settings` | `frappeSetValues` on child table field |
| Holidays | `HD Service Holiday List` | `HD Ticket Holiday` |
| Field dependencies | `field_dependency` API | Direct script edits only |
| Telephony | `TP Twilio/Exotel Settings`, `TP Telephony Agent` | Link to `/helpdesk` only |
| General | HD Settings + Website Settings `disable_signup` | Partial field saves that drop others |
| Lists (tickets, notifications) | Skip `cc_organization` when `!tenancy_ready` | Unconditional tenancy fields/filters |

## Cross-page blast radius

- `App.vue` loads notifications on every page → notification store must not throw when tenancy missing.
- `tickets.ts` is used from navbar refresh → must not request missing custom fields.
- Settings General fallback uses `frappeGetList` only when scoped metadata API fails — keep fallback fields minimal (`name` only).

## Report format after each fix

1. What broke before
2. Files changed
3. APIs touched
4. Tests run + result
5. Settings tabs manually verified
6. What was explicitly NOT changed
