"""Workspace branding APIs for subdomain login."""

from __future__ import annotations

import frappe

from helpdesk.tenant.host import get_workspace_login_branding


@frappe.whitelist(allow_guest=True)
def get_login_branding():
    """Return org branding for the current host (or ?workspace= slug)."""
    return get_workspace_login_branding()
