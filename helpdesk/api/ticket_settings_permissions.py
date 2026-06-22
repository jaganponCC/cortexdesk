"""Shared permission gates for org-scoped ticket settings APIs."""

from __future__ import annotations

from contextlib import contextmanager

import frappe
from frappe import _

from helpdesk.tenant.admin_access import (
    can_manage_org_ticket_settings,
    is_frappe_administrator,
)


@contextmanager
def bypass_document_permissions():
    prev = bool(getattr(frappe.flags, "ignore_permissions", False))
    frappe.flags.ignore_permissions = True
    try:
        yield
    finally:
        frappe.flags.ignore_permissions = prev


def require_org_ticket_settings_admin(user: str | None = None) -> str:
    user = user or frappe.session.user
    if not can_manage_org_ticket_settings(user):
        frappe.throw(
            _("You do not have permission to manage ticket settings."),
            frappe.PermissionError,
        )
    return user


def assert_org_scoped_metadata_doc(doc, *, org_field: str = "cc_organization") -> None:
    """Ensure org-scoped metadata belongs to the active workspace (or global + Frappe admin)."""
    org_value = doc.get(org_field)
    if not org_value:
        if not is_frappe_administrator():
            frappe.throw(
                _("Global records can only be changed by the system administrator."),
                frappe.PermissionError,
            )
        return

    from helpdesk.tenant.list_filters import get_dashboard_organization
    from helpdesk.tenant.session import get_active_organization

    user = frappe.session.user
    workspace_org = get_active_organization(user) or get_dashboard_organization()
    if workspace_org and org_value != workspace_org:
        frappe.throw(_("You cannot modify records from another organisation."))
