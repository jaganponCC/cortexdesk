"""Ensure an org agent user exists with HD Agent + Cortexcraft project membership."""

from __future__ import annotations

import os

import frappe
from frappe.utils.password import update_password

from helpdesk.patches.ensure_cortexcraft_admin_org import (
    ensure_cortexcraft_default_project,
    ensure_cortexcraft_organization,
)
from helpdesk.test_utils import make_cc_organization_member, make_cc_project_member

DEFAULT_EMAIL = "kr.venkatesh@cortexcraft.ai"
DEFAULT_PASSWORD = "admin"


def execute(
    email: str = DEFAULT_EMAIL,
    first_name: str = "Venkatesh",
    last_name: str = "KR",
    password: str | None = None,
):
    email = (email or DEFAULT_EMAIL).strip().lower()
    pwd = password or os.environ.get("AGENT_PASSWORD") or DEFAULT_PASSWORD

    organization = ensure_cortexcraft_organization()
    project = ensure_cortexcraft_default_project(organization)

    if not frappe.db.exists("User", email):
        doc = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "send_welcome_email": 0,
                "user_type": "System User",
            }
        )
        doc.flags.ignore_password_policy = True
        doc.insert(ignore_permissions=True)
        update_password(email, pwd, logout_all_sessions=False)
    else:
        frappe.db.set_value("User", email, "user_type", "System User", update_modified=False)
        update_password(email, pwd, logout_all_sessions=False)

    if not frappe.db.exists("Has Role", {"parent": email, "role": "Agent"}):
        frappe.get_doc(
            {
                "doctype": "Has Role",
                "parent": email,
                "parenttype": "User",
                "parentfield": "roles",
                "role": "Agent",
            }
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("HD Agent", {"user": email}):
        frappe.get_doc(
            {
                "doctype": "HD Agent",
                "user": email,
                "agent_name": f"{first_name} {last_name}".strip(),
                "is_active": 1,
            }
        ).insert(ignore_permissions=True)
    else:
        frappe.db.set_value(
            "HD Agent",
            {"user": email},
            "agent_name",
            f"{first_name} {last_name}".strip(),
        )

    make_cc_organization_member(organization, email, "Agent")
    make_cc_project_member(project, email, "Agent")
    frappe.db.set_value("User", email, "cc_default_organization", organization)

    from helpdesk.tenant.contact import ensure_org_contact

    ensure_org_contact(email, email, first_name, last_name, organization)
    frappe.db.commit()

    print(f"Agent ready: {email}")
    print(f"  Password: {pwd}")
    print(f"  Organisation: {organization}")
    print(f"  Project: {project}")
    print(f"  HD Agent: {frappe.db.exists('HD Agent', {'user': email})}")
