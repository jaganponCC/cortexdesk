from __future__ import annotations

import frappe

from helpdesk.tenant.membership import get_user_member_organizations
from helpdesk.tenant.organizations import resolve_cortexcraft_organization
from helpdesk.tenant.session import get_user_default_organization


def is_portal_customer(user: str | None = None) -> bool:
    """Desk-external user (customer portal): not an agent or system admin."""
    user = user or frappe.session.user
    if user in ("Guest", "Administrator"):
        return False

    from helpdesk.utils import is_agent

    if is_agent(user):
        return False

    roles = frappe.get_roles(user)
    if "System Manager" in roles:
        return False
    if "HD Platform Admin" in roles:
        return False

    if frappe.db.get_value("User", user, "user_type") == "Website User":
        return True
    if "Customer" in roles:
        return True
    if "Developer" in roles:
        return True

    return False


def get_customer_parent_organization(user: str | None = None) -> str | None:
    """
    The customer's home organisation (project membership).
    Excludes the Cortexcraft admin org when the user also belongs elsewhere.
    """
    user = user or frappe.session.user
    orgs = get_user_member_organizations(user)
    if not orgs:
        return None

    cortexcraft = resolve_cortexcraft_organization()
    tenant_orgs = [o for o in orgs if o != cortexcraft] or list(orgs)

    default = get_user_default_organization(user)
    if default and default in tenant_orgs:
        return default
    if len(tenant_orgs) == 1:
        return tenant_orgs[0]
    return tenant_orgs[0]
