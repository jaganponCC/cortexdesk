"""Portal customer home page and post-login redirects."""

from __future__ import annotations

import frappe

from helpdesk.tenant.customer import is_portal_customer

# Website home path (no leading slash) for hooks and redirects.
PORTAL_HOME_PATH = "helpdesk/my-tickets"
PORTAL_HOME_URL = "/helpdesk/my-tickets"


def get_portal_home_page(user: str | None = None) -> str | None:
    """Frappe `get_website_user_home_page` hook."""
    user = user or frappe.session.user
    if user and user != "Guest" and is_portal_customer(user):
        return PORTAL_HOME_PATH
    from helpdesk.setup.agent_home import get_agent_home_page

    return get_agent_home_page(user)


def ensure_portal_user_roles(user: str) -> None:
    """Website users should have Customer role for portal defaults."""
    if not is_portal_customer(user):
        return
    from helpdesk.tenant.membership import ensure_user_role

    ensure_user_role(user, "Customer")


def clear_portal_home_page_cache(user: str) -> None:
    frappe.cache().hdel("home_page", user)


def apply_portal_login_redirect(user: str) -> None:
    """Called from on_login — API login + website home page lookup."""
    if user == "Guest" or not is_portal_customer(user):
        return
    try:
        ensure_portal_user_roles(user)
    except Exception:
        frappe.log_error(
            title=f"Portal role sync skipped for {user}",
            message=frappe.get_traceback(),
        )
    clear_portal_home_page_cache(user)
    frappe.local.flags.home_page = PORTAL_HOME_PATH
    if getattr(frappe.local, "response", None) is not None:
        frappe.local.response["home_page"] = PORTAL_HOME_URL
