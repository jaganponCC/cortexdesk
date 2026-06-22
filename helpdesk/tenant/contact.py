from __future__ import annotations

import frappe

from helpdesk.tenant.list_filters import get_scoped_organization
from helpdesk.tenant.permissions import get_organization_filter_sql

CONTACT_ORG_FIELD = "cc_organization"


def set_contact_organization_on_insert(doc):
    if doc.get(CONTACT_ORG_FIELD):
        return
    org = get_scoped_organization()
    if org:
        doc.cc_organization = org


def ensure_org_contact(
    user: str,
    email: str,
    first_name: str,
    last_name: str,
    organization: str,
) -> str:
    """Ensure a Contact exists for the org member (platform-created users)."""
    email = (email or user).strip().lower()
    contact_name = frappe.db.get_value("Contact", {"email_id": email}, "name")
    if contact_name:
        updates = {
            "first_name": first_name or email.split("@")[0],
            "last_name": last_name or "",
        }
        if frappe.db.has_column("Contact", CONTACT_ORG_FIELD):
            updates[CONTACT_ORG_FIELD] = organization
        frappe.db.set_value(
            "Contact",
            contact_name,
            updates,
            update_modified=False,
        )
        return contact_name

    payload = {
        "doctype": "Contact",
        "first_name": first_name or email.split("@")[0],
        "last_name": last_name or "",
        "email_ids": [{"email_id": email, "is_primary": 1}],
    }
    if frappe.db.has_column("Contact", CONTACT_ORG_FIELD):
        payload[CONTACT_ORG_FIELD] = organization
    doc = frappe.get_doc(payload)
    doc.insert(ignore_permissions=True)
    return doc.name


def permission_query(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    org = get_organization_filter_sql(user)
    if org == "__no_org__":
        return "1=0"
    if not org:
        return None
    return f"`tabContact`.{CONTACT_ORG_FIELD} = {org}"


def has_permission(doc, ptype: str | None = None, user: str | None = None) -> bool:
    from helpdesk.tenant.session import get_session_organization, is_global_administrator

    user = user or frappe.session.user
    org = doc.get(CONTACT_ORG_FIELD)

    if is_global_administrator(user):
        session_org = get_session_organization(user)
        if not session_org:
            return False
        return bool(org) and org == session_org

    scope = get_scoped_organization(user)
    if not scope or not org:
        return False
    return org == scope
