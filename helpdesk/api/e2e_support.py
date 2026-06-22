"""Whitelisted helpers for Playwright E2E tests (developer / staging only)."""

from __future__ import annotations

from unittest.mock import patch

import frappe
from frappe.utils import add_to_date, get_datetime, now_datetime

from helpdesk.helpdesk.doctype.hd_ticket.sla_escalation import process_sla_escalations
from helpdesk.test_utils import make_ticket


def _require_e2e():
    if not (
        frappe.conf.developer_mode or frappe.conf.get("allow_e2e_helpers")
    ):
        frappe.throw(
            "E2E helpers are disabled. Enable developer_mode or allow_e2e_helpers.",
            frappe.PermissionError,
        )
    if frappe.session.user in ("Guest", ""):
        frappe.throw("Login required", frappe.PermissionError)


@frappe.whitelist()
def run_sla_escalation_job(mock_now: str | None = None):
    """Run the SLA escalation batch, optionally with a fixed server clock."""
    _require_e2e()
    if mock_now:
        fixed = get_datetime(mock_now)
        with patch(
            "helpdesk.helpdesk.doctype.hd_ticket.sla_escalation.now_datetime",
            return_value=fixed,
        ):
            process_sla_escalations()
    else:
        process_sla_escalations()
    return {"ok": True}


@frappe.whitelist()
def seed_escalation_ticket(
    subject: str = "E2E SLA Ticket",
    deadline_minutes_from_now: int = 180,
    status_category: str = "Open",
    mark_addressed: int = 0,
    base_now: str | None = None,
):
    """Create a ticket and pin response_by relative to server or mocked now."""
    _require_e2e()
    ticket = make_ticket(subject=subject)
    anchor = get_datetime(base_now) if base_now else now_datetime()
    deadline = add_to_date(
        anchor, minutes=int(deadline_minutes_from_now), as_datetime=True
    )
    sla_name = frappe.db.get_value(
        "HD Service Level Agreement", {"default_sla": 1}, "name"
    ) or frappe.db.get_value("HD Service Level Agreement", {}, "name")

    updates = {
        "sla": sla_name,
        "response_by": deadline,
        "status_category": status_category,
        "sla_escalation_email_sent": 0,
        "sla_escalation_sent_on": None,
    }
    if mark_addressed:
        updates["first_responded_on"] = anchor
    else:
        updates["first_responded_on"] = None

    frappe.db.set_value("HD Ticket", ticket.name, updates, update_modified=False)
    frappe.db.commit()

    return {
        "name": ticket.name,
        "response_by": str(deadline),
        "status_category": status_category,
        "sla_escalation_email_sent": 0,
    }


@frappe.whitelist()
def get_ticket_sla_state(ticket_name: str):
    _require_e2e()
    fields = [
        "name",
        "subject",
        "status",
        "status_category",
        "response_by",
        "first_responded_on",
        "sla_escalation_email_sent",
        "sla_escalation_sent_on",
        "priority",
        "is_merged",
        "merged_with",
    ]
    return frappe.db.get_value("HD Ticket", ticket_name, fields, as_dict=True)


@frappe.whitelist()
def count_queued_emails(
    reference_doctype: str = "HD Ticket",
    reference_name: str | None = None,
    subject_contains: str = "",
):
    _require_e2e()
    filters = {"reference_doctype": reference_doctype}
    if reference_name:
        filters["reference_name"] = reference_name
    rows = frappe.get_all(
        "Email Queue",
        filters=filters,
        fields=["name", "message", "status", "creation"],
        order_by="creation desc",
        limit=50,
    )
    if subject_contains:
        rows = [
            r
            for r in rows
            if subject_contains.lower() in (r.get("message") or "").lower()
        ]
    return {"count": len(rows), "rows": rows}


@frappe.whitelist()
def mark_ticket_addressed(ticket_name: str):
    _require_e2e()
    frappe.db.set_value(
        "HD Ticket",
        ticket_name,
        {"first_responded_on": now_datetime()},
        update_modified=True,
    )
    frappe.db.commit()
    return {"ok": True}


@frappe.whitelist()
def cleanup_e2e_ticket(ticket_name: str):
    _require_e2e()
    if frappe.db.exists("HD Ticket", ticket_name):
        frappe.delete_doc("HD Ticket", ticket_name, force=True)
        frappe.db.commit()
    return {"ok": True}


@frappe.whitelist()
def snapshot_sla_escalation_settings():
    _require_e2e()
    doc = frappe.get_cached_doc("HD Settings", "HD Settings")
    return {
        "enable_sla_escalation": bool(doc.get("enable_sla_escalation")),
        "sla_escalation_lead_time_minutes": int(
            doc.get("sla_escalation_lead_time_minutes") or 120
        ),
        "recipients": [
            {"email": r.email, "recipient_name": r.recipient_name or ""}
            for r in doc.get("sla_escalation_recipients") or []
        ],
    }


@frappe.whitelist()
def restore_sla_escalation_settings(snapshot: str | dict | None = None):
    """Restore HD Settings SLA escalation fields from a JSON snapshot."""
    _require_e2e()
    if isinstance(snapshot, str):
        snapshot = frappe.parse_json(snapshot)
    if not snapshot:
        return {"ok": True, "skipped": True}

    doc = frappe.get_doc("HD Settings", "HD Settings")
    doc.enable_sla_escalation = 1 if snapshot.get("enable_sla_escalation") else 0
    doc.sla_escalation_lead_time_minutes = int(
        snapshot.get("sla_escalation_lead_time_minutes") or 120
    )
    doc.set("sla_escalation_recipients", [])
    for row in snapshot.get("recipients") or []:
        doc.append(
            "sla_escalation_recipients",
            {
                "email": row.get("email"),
                "recipient_name": row.get("recipient_name") or "",
            },
        )
    doc.save(ignore_permissions=True)
    return {"ok": True}
