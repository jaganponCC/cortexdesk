from __future__ import annotations

import operator
from functools import reduce

import frappe
from frappe.query_builder.functions import Function

from helpdesk.tenant.membership import (
    get_user_member_organizations,
    get_user_projects,
    is_platform_admin,
    user_can_manage_organization,
)
from helpdesk.tenant.session import is_global_administrator
from helpdesk.utils import get_customer


def can_access_dashboard(user: str | None = None) -> bool:
    """Any tenancy member who may view ticket metrics."""
    user = user or frappe.session.user
    if user in ("Guest",):
        return False
    if is_global_administrator(user) or is_platform_admin(user):
        return True
    from helpdesk.tenant.admin_access import is_super_admin

    if is_super_admin(user):
        return True
    roles = frappe.get_roles(user)
    if "Agent Manager" in roles or "System Manager" in roles:
        return True
    if get_user_projects(user):
        return True
    from helpdesk.tenant.customer import is_portal_customer

    return is_portal_customer(user) and bool(get_user_member_organizations(user))


def user_views_org_wide_dashboard(user: str | None = None, org: str | None = None) -> bool:
    """Org admins and desk managers see all tickets in the workspace org."""
    user = user or frappe.session.user
    if not org:
        return False
    if is_global_administrator(user) or is_platform_admin(user):
        return True
    roles = frappe.get_roles(user)
    if "Agent Manager" in roles or "System Manager" in roles:
        return org in get_user_member_organizations(user)
    return user_can_manage_organization(user, org)


def get_user_dashboard_ticket_qb_condition(ticket, user: str, org: str):
    """
    Tickets included in a scoped dashboard:
    assigned to the user, created/raised by them, linked as contact/customer,
    or belonging to a project they are a member of.
    """
    parts = [
        Function("JSON_SEARCH", ticket._assign, "one", user).isnotnull(),
        ticket.owner == user,
        ticket.raised_by == user,
        ticket.contact == user,
    ]
    for cust in get_customer(user):
        parts.append(ticket.customer == cust)

    projects = get_user_projects(user, org)
    if projects:
        parts.append(
            (ticket.cc_project.isin(projects)) & (ticket.cc_organization == org)
        )

    return reduce(operator.or_, parts)
