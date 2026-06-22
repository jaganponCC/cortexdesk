"""Run: bench --site <site> execute helpdesk.setup.seed_firecontrol_demo.execute"""

import frappe
from frappe.utils.password import update_password

from helpdesk.tenant.login_access import sync_user_login_access
from helpdesk.tenant.constants import FIRECONTROL_ORG_DISPLAY_NAME
from helpdesk.tenant.organizations import (
    resolve_firecontrol_general_project,
    resolve_firecontrol_organization,
)
from helpdesk.test_utils import make_cc_organization_member, make_cc_project_member

DEMO_PASSWORD = "admin"
CUSTOMER_PORTAL = "/helpdesk/my-tickets"

USERS = [
    {
        "email": "platform@firecontrol.com",
        "first_name": "Platform",
        "roles": ["HD Platform Admin", "Agent"],
        "member_role": "Agent",
        "user_type": "System User",
    },
    {
        "email": "agent@firecontrol.com",
        "first_name": "FireControl",
        "last_name": "Agent",
        "roles": ["Agent"],
        "member_role": "Agent",
        "user_type": "System User",
    },
    {
        "email": "customer@firecontrol.com",
        "first_name": "FireControl",
        "last_name": "Customer",
        "roles": [],
        "member_role": "Customer",
        "user_type": "Website User",
    },
]


def execute():
    from helpdesk.patches.add_cc_project_tenancy import ensure_firecontrol_default_project
    from helpdesk.setup.configure_demo_site import execute as configure_demo_site

    configure_demo_site()

    org = resolve_firecontrol_organization()
    if not org:
        frappe.throw("Fire Control organisation not found. Run bench migrate first.")
    ensure_firecontrol_default_project()
    project = resolve_firecontrol_general_project(org)
    created = []
    for spec in USERS:
        user = ensure_user(spec)
        ensure_roles(user, spec.get("roles") or [])
        make_cc_organization_member(org, user, spec["member_role"])
        if project:
            make_cc_project_member(project, user, spec["member_role"])
        sync_user_login_access(user)
        created.append(user)
    for email in (
        "agent@firecontrol.com",
        "customer@firecontrol.com",
        "platform@firecontrol.com",
        "Administrator",
    ):
        if frappe.db.exists("User", email):
            frappe.db.set_value("User", email, "cc_default_organization", org)
    frappe.db.commit()
    print(f"\n--- {FIRECONTROL_ORG_DISPLAY_NAME} demo users (password: admin) ---")
    for email in created:
        print(f"  {email}")
    print(f"Customer portal: {CUSTOMER_PORTAL}")
    print("------------------------------------------------\n")


def ensure_user(spec: dict) -> str:
    email = spec["email"]
    user_type = spec.get("user_type") or "System User"
    if frappe.db.exists("User", email):
        frappe.db.set_value("User", email, "user_type", user_type, update_modified=False)
        frappe.db.set_value("User", email, "enabled", 1, update_modified=False)
        set_demo_password(email)
        return email
    doc = frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": spec.get("first_name", "User"),
            "last_name": spec.get("last_name", ""),
            "send_welcome_email": 0,
            "user_type": user_type,
        }
    )
    doc.insert(ignore_permissions=True)
    set_demo_password(email)
    return email


def set_demo_password(email: str) -> None:
    update_password(email, DEMO_PASSWORD, logout_all_sessions=False)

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
