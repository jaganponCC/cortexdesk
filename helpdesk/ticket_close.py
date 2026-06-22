from __future__ import annotations

from email.utils import parseaddr

import frappe
from frappe import _

from helpdesk.tenant.membership import is_platform_admin
from helpdesk.tenant.session import is_global_administrator


def is_closed_ticket_status(status: str | None) -> bool:
    if not status:
        return False
    if status == "Closed":
        return True
    category = frappe.db.get_value("HD Ticket Status", status, "category")
    return category == "Closed"


def user_can_close_ticket(user: str, doc) -> bool:
    if is_global_administrator(user) or is_platform_admin(user):
        return True
    if "Agent Manager" in frappe.get_roles(user):
        return True
    if doc.owner == user:
        return True
    raised = (doc.raised_by or "").strip()
    if raised == user:
        return True
    raised_email = parseaddr(raised)[1]
    return bool(raised_email and raised_email == user)


def validate_ticket_close_permission(doc, user: str | None = None) -> None:
    user = user or frappe.session.user
    if user_can_close_ticket(user, doc):
        return
    frappe.throw(
        _("Only an administrator or the user who created this ticket may close it."),
        frappe.PermissionError,
    )
