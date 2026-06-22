"""Post-login home for helpdesk agents — TicketFlow, not legacy desk."""

from __future__ import annotations

import frappe

from helpdesk.tenant.customer import is_portal_customer
from helpdesk.tenant.login_access import should_allow_helpdesk_login

AGENT_HOME_PATH = "ticket_hub"
AGENT_HOME_URL = "/ticket_hub/"


def get_agent_home_page(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    if not user or user == "Guest" or is_portal_customer(user):
        return None
    if should_allow_helpdesk_login(user):
        return AGENT_HOME_PATH
    return None


def clear_agent_home_page_cache(user: str) -> None:
    frappe.cache().hdel("home_page", user)


def apply_agent_login_redirect(user: str) -> None:
    """Set login response home page for agents."""
    home = get_agent_home_page(user)
    if not home:
        return
    clear_agent_home_page_cache(user)
    frappe.local.flags.home_page = home
    if getattr(frappe.local, "response", None) is not None:
        frappe.local.response["home_page"] = AGENT_HOME_URL
