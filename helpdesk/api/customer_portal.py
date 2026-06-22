"""Customer portal APIs for native TicketHub portal views."""

from __future__ import annotations

import frappe
from frappe import _

from helpdesk.tenant.customer import get_customer_parent_organization, is_portal_customer
from helpdesk.tenant.membership import resolve_scope_for_new_ticket


def _ensure_portal_customer():
    if not is_portal_customer():
        frappe.throw(_("Only portal customers can access this resource."), frappe.PermissionError)


@frappe.whitelist()
def list_my_tickets(limit: int = 50):
    _ensure_portal_customer()
    org = get_customer_parent_organization()
    filters: dict = {"raised_by": frappe.session.user}
    if org:
        filters["cc_organization"] = org
    return frappe.get_all(
        "HD Ticket",
        filters=filters,
        fields=["name", "subject", "status", "priority", "modified", "creation"],
        order_by="modified desc",
        limit=min(int(limit or 50), 100),
    )


@frappe.whitelist()
def get_my_ticket(name: str):
    _ensure_portal_customer()
    doc = frappe.get_doc("HD Ticket", name)
    if doc.raised_by != frappe.session.user:
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return {
        "name": doc.name,
        "subject": doc.subject,
        "status": doc.status,
        "priority": doc.priority,
        "description": doc.description,
        "modified": doc.modified,
        "creation": doc.creation,
    }


@frappe.whitelist()
def create_my_ticket(subject: str, description: str | None = None, priority: str | None = None):
    _ensure_portal_customer()
    subject = (subject or "").strip()
    if not subject:
        frappe.throw(_("Subject is required"))
    org, project = resolve_scope_for_new_ticket(frappe.session.user)
    doc = frappe.get_doc(
        {
            "doctype": "HD Ticket",
            "subject": subject,
            "description": description or "",
            "priority": priority or "Medium",
            "raised_by": frappe.session.user,
            "via_customer_portal": 1,
            "cc_organization": org,
            "cc_project": project,
        }
    )
    doc.insert(ignore_permissions=True)
    return {"name": doc.name}


@frappe.whitelist()
def reply_to_my_ticket(ticket: str, message: str):
    _ensure_portal_customer()
    message = (message or "").strip()
    if not message:
        frappe.throw(_("Message is required"))
    doc = frappe.get_doc("HD Ticket", ticket)
    if doc.raised_by != frappe.session.user:
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    doc.create_communication_via_contact(message)
    return {"ok": True}
