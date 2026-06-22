# Mailjet outbound email (TicketHub)

**Last updated:** 2026-06-05

**Production setup:** see [production-setup-guide.md](./production-setup-guide.md) (Mailjet, workspace URLs, full deploy workflow).

Agent notification emails (assignment, ticket updates, SLA escalation, etc.) are sent through Frappe’s **Email Account** SMTP integration using **Mailjet** as the provider. This is outbound-only: no inbound parsing or reply-by-email to customers.

## Ticket links in emails

Agent-facing emails use **workspace subdomain URLs**, not the legacy flat host:

| Environment | Example ticket link |
|-------------|---------------------|
| Production | `https://firecontrol.helpdesk.cortexcraft.com/ticket_hub/tickets/1234` |
| Local (subdomain) | `http://cortexcraft.helpdesk.localhost:8000/ticket_hub/tickets/1234` |
| Local (no wildcard DNS) | `http://helpdesk.localhost:8000/ticket_hub/tickets/1234?workspace=cortexcraft` |

URL builder: `helpdesk/helpdesk/ticket_urls.py` (`get_ticket_hub_ticket_url`).

Site config (production):

```bash
bench --site <site> set-config workspace_host_suffix helpdesk.cortexcraft.com
bench --site <site> set-config ticket_hub_use_workspace_hosts 1
```

Customer acknowledgement emails still link to the **customer portal** (`/helpdesk/my-tickets/...`), not TicketHub.

## Mailjet SMTP setup

Credentials are read from environment variables or site config — **never commit secrets**.

| Variable | Site config key | Required |
|----------|-----------------|----------|
| `MAILJET_API_KEY` | `mailjet_api_key` | Yes |
| `MAILJET_SECRET_KEY` | `mailjet_secret_key` | Yes |
| `MAILJET_FROM_EMAIL` | `mailjet_from_email` | Yes (e.g. `noreply@yourdomain.com`) |
| `MAILJET_FROM_NAME` | `mailjet_from_name` | No (default: TicketHub) |
| `MAILJET_REPLY_TO` | `mailjet_reply_to` | No (defaults to FROM) |

Provision the Email Account:

```bash
bench --site <site> execute helpdesk.setup.ensure_mailjet_outgoing.execute
```

Creates/updates **TicketHub Mailjet** (`in-v3.mailjet.com:587`, TLS). Sets `default_outgoing=1`, disables incoming.

Enable notification templates:

```bash
bench --site <site> execute helpdesk.setup.enable_email_notifications.execute
```

HD Settings → **Assignment To Agent → Enabled** controls assignment emails (hook: `helpdesk/extends/todo.py` → `notify_agent(..., "Assignment")`).

## Production (Docker)

1. Copy `docker/.env.production.template` → `docker/.env.production`.
2. Set `MAILJET_*` vars and `WORKSPACE_HOST_SUFFIX=helpdesk.cortexcraft.com`.
3. Run `bash docker/scripts/sync-local-to-production.sh` (applies site config + Mailjet setup).

Compose passes `MAILJET_*` env vars to backend, workers, and scheduler.

## Reply-To behaviour

Agent emails set Reply-To to `MAILJET_REPLY_TO` / Email Account `reply_to_email` (noreply). Customers should not reply to assignment notifications; use TicketHub or portal for follow-up.

## Related files

| File | Purpose |
|------|---------|
| `helpdesk/setup/ensure_mailjet_outgoing.py` | SMTP Email Account bootstrap |
| `helpdesk/helpdesk/email_utils.py` | `get_agent_notification_reply_to()` |
| `helpdesk/helpdesk/ticket_urls.py` | Workspace subdomain ticket URLs |
| `helpdesk/helpdesk/doctype/hd_ticket/hd_ticket.py` | Agent email templates + sendmail |
| `helpdesk/helpdesk/doctype/hd_ticket/sla_escalation.py` | SLA warning emails |
| `docs/cc-organization-tenancy.md` | Workspace subdomain login (Phase B) |
