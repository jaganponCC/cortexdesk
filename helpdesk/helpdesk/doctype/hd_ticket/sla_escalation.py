"""SLA pre-deadline escalation emails to configured authority recipients."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_to_date, get_datetime, now_datetime

from helpdesk.helpdesk.email_utils import get_agent_notification_reply_to
from helpdesk.helpdesk.ticket_urls import get_ticket_hub_ticket_url


def process_sla_escalations():
    """Scheduled job: warn authority recipients before SLA response deadlines."""
    settings = frappe.get_cached_doc("HD Settings", "HD Settings")
    if not settings.get("enable_sla_escalation"):
        return

    recipients = _get_recipient_emails(settings)
    if not recipients:
        frappe.logger("sla_escalation").warning(
            "SLA escalation enabled but no authority recipients configured"
        )
        return

    lead_time_minutes = int(settings.get("sla_escalation_lead_time_minutes") or 0)
    if lead_time_minutes < 0:
        lead_time_minutes = 0

    ticket_names = _find_tickets_due_for_escalation(lead_time_minutes)
    for ticket_name in ticket_names:
        try:
            _process_single_ticket(ticket_name, recipients, lead_time_minutes)
        except Exception:
            frappe.log_error(
                title=f"SLA escalation failed for ticket {ticket_name}",
                message=frappe.get_traceback(),
            )


def _get_recipient_emails(settings) -> list[str]:
    emails: list[str] = []
    for row in settings.get("sla_escalation_recipients") or []:
        email = (row.get("email") or "").strip()
        if email and email not in emails:
            emails.append(email)
    return emails


def _find_tickets_due_for_escalation(lead_time_minutes: int) -> list[str]:
    """
    Tickets not yet addressed (no first response) where:
    current time is at or past (response_by - lead_time_buffer).
    """
    now = now_datetime()
    warn_cutoff = add_to_date(now, minutes=lead_time_minutes, as_datetime=True)

    Ticket = frappe.qb.DocType("HD Ticket")
    return (
        frappe.qb.from_(Ticket)
        .select(Ticket.name)
        .where(Ticket.sla.isnotnull())
        .where(Ticket.response_by.isnotnull())
        .where(Ticket.first_responded_on.isnull())
        .where(Ticket.status_category == "Open")
        .where(Ticket.sla_escalation_email_sent == 0)
        .where(Ticket.response_by <= warn_cutoff)
        .orderby(Ticket.response_by)
        .limit(500)
        .run(pluck=True)
    )


def _process_single_ticket(
    ticket_name: str, recipients: list[str], lead_time_minutes: int
):
    if not frappe.db.exists("HD Ticket", ticket_name):
        return

    ticket = frappe.get_doc("HD Ticket", ticket_name)
    if ticket.first_responded_on or ticket.sla_escalation_email_sent:
        return
    if not ticket.response_by or ticket.status_category != "Open":
        return

    now = now_datetime()
    warn_cutoff = add_to_date(now, minutes=lead_time_minutes, as_datetime=True)
    if get_datetime(ticket.response_by) > get_datetime(warn_cutoff):
        return

    frappe.db.sql(
        """
        UPDATE `tabHD Ticket`
        SET sla_escalation_email_sent = 1,
            sla_escalation_sent_on = %s
        WHERE name = %s
            AND IFNULL(sla_escalation_email_sent, 0) = 0
            AND first_responded_on IS NULL
        """,
        (now, ticket_name),
    )
    if frappe.db.affected_rows() == 0:
        return

    try:
        _send_escalation_email(ticket, recipients, lead_time_minutes)
    except Exception:
        frappe.db.set_value(
            "HD Ticket",
            ticket_name,
            {
                "sla_escalation_email_sent": 0,
                "sla_escalation_sent_on": None,
            },
            update_modified=False,
        )
        raise


def _send_escalation_email(ticket, recipients: list[str], lead_time_minutes: int):
    if frappe.db.get_single_value("HD Settings", "skip_email_workflow"):
        return

    deadline = get_datetime(ticket.response_by)
    ticket_url = get_ticket_hub_ticket_url(ticket.name, ticket.get("cc_organization"))
    subject = _("SLA warning: Ticket #{0} requires attention").format(ticket.name)

    message = frappe.render_template(
        "helpdesk/templates/emails/sla_escalation.html",
        {
            "ticket": ticket,
            "ticket_url": ticket_url,
            "deadline_formatted": frappe.utils.format_datetime(deadline),
            "lead_time_minutes": lead_time_minutes,
            "subject_line": ticket.subject,
            "priority": ticket.priority,
            "organization": ticket.get("cc_organization"),
        },
    )

    sendmail_kwargs: dict = {}
    reply_to = get_agent_notification_reply_to()
    if reply_to:
        sendmail_kwargs["reply_to"] = reply_to

    frappe.sendmail(
        recipients=recipients,
        subject=subject,
        message=message,
        reference_doctype="HD Ticket",
        reference_name=ticket.name,
        now=True,
        **sendmail_kwargs,
    )

    frappe.logger("sla_escalation").info(
        "Sent SLA escalation for ticket %s to %s", ticket.name, ", ".join(recipients)
    )
