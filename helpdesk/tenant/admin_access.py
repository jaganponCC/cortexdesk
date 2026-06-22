"""TicketFlow admin tiers: Frappe Administrator vs Super Admin."""

from __future__ import annotations

import frappe

from helpdesk.tenant.membership import is_platform_admin, user_can_manage_organization
from helpdesk.tenant.session import get_active_organization, get_session_organization


def is_frappe_administrator(user: str | None = None) -> bool:
    """Only the built-in Frappe user may manage organisations globally."""
    user = user or frappe.session.user
    return user == "Administrator"


def is_super_admin(user: str | None = None) -> bool:
    """Full TicketFlow admin except global organisation management."""
    user = user or frappe.session.user
    if is_frappe_administrator(user):
        return True

    roles = set(frappe.get_roles(user))
    if roles & {"HD Super Admin", "HD Platform Admin", "System Manager", "Agent Manager"}:
        return True

    if is_platform_admin(user):
        return True

    org = get_active_organization(user) or get_session_organization(user)
    if org and user_can_manage_organization(user, org):
        return True

    return False


def can_access_organisations_nav(user: str | None = None) -> bool:
    return is_frappe_administrator(user)


def can_manage_org_ticket_settings(user: str | None = None) -> bool:
    return is_super_admin(user)
