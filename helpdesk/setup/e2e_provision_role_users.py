"""Provision Playwright multi-role demo users on the active tenant org.

Run:
  bench --site helpdesk.localhost execute helpdesk.setup.e2e_provision_role_users.execute

Idempotent — safe to re-run before E2E.
"""

import frappe
from frappe.utils.password import update_password

from helpdesk.tenant.constants import FIRECONTROL_ORG_DISPLAY_NAME
from helpdesk.tenant.login_access import sync_user_login_access
from helpdesk.tenant.organizations import (
    resolve_firecontrol_general_project,
    resolve_firecontrol_organization,
)
from helpdesk.test_utils import make_cc_organization_member, make_cc_project, make_cc_project_member

DEMO_PASSWORD = "admin"
DEFAULT_PROJECT = "General"

USERS = [
    {
        "email": "platform@firecontrol.com",
        "first_name": "Platform",
        "roles": ["HD Platform Admin", "Agent"],
        "member_role": "Agent",
    },
    {
        "email": "agent@firecontrol.com",
        "first_name": "FireControl",
        "last_name": "Agent",
        "roles": ["Agent"],
        "member_role": "Agent",
    },
]


def ensure_user(spec: dict) -> str:
    email = spec["email"]
    if frappe.db.exists("User", email):
        frappe.db.set_value("User", email, "enabled", 1, update_modified=False)
        frappe.db.set_value("User", email, "user_type", "System User", update_modified=False)
    else:
        frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": spec.get("first_name", "User"),
                "last_name": spec.get("last_name", ""),
                "send_welcome_email": 0,
                "user_type": "System User",
            }
        ).insert(ignore_permissions=True)

    update_password(email, DEMO_PASSWORD, logout_all_sessions=False)
    frappe.db.set_value("User", email, "user_type", "System User", update_modified=False)
    return email


def ensure_roles(user: str, roles: list[str]) -> None:
    for role in roles:
        if frappe.db.exists("Has Role", {"parent": user, "role": role}):
            continue
        frappe.get_doc(
            {
                "doctype": "Has Role",
                "parent": user,
                "parenttype": "User",
                "parentfield": "roles",
                "role": role,
            }
        ).insert(ignore_permissions=True)


def execute():
    organization = resolve_firecontrol_organization()
    if not organization:
        frappe.throw(
            "No Fire Control tenant organisation found. Run bench migrate and seed tenant data first."
        )
    project = resolve_firecontrol_general_project(organization) or make_cc_project(
        DEFAULT_PROJECT, organization
    )
    created = []

    for spec in USERS:
        user = ensure_user(spec)
        ensure_roles(user, spec.get("roles") or [])
        make_cc_organization_member(organization, user, spec["member_role"])
        make_cc_project_member(project, user, spec["member_role"])
        frappe.db.set_value("User", user, "cc_default_organization", organization)
        sync_user_login_access(user)
        created.append(user)

    frappe.db.commit()
    print(f"E2E role users ready on {organization} / {project} (password: {DEMO_PASSWORD})")
    for email in created:
        print(f"  {email}")
