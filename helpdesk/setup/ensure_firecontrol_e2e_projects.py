"""Ensure Fire Control General + Maintenance projects for E2E member scoping tests."""

import frappe
from frappe.utils.password import update_password

from helpdesk.tenant.organizations import (
    resolve_firecontrol_general_project,
    resolve_firecontrol_organization,
)
from helpdesk.test_utils import make_cc_organization_member, make_cc_project, make_cc_project_member


def execute():
    org = resolve_firecontrol_organization()
    if not org:
        print("Fire Control organisation not found — skip E2E project setup.")
        return

    general = resolve_firecontrol_general_project(org)
    if not general:
        general = make_cc_project("General", org)

    maintenance = frappe.db.get_value(
        "CC Project",
        {"cc_organization": org, "project_name": "Maintenance", "active": 1},
        "name",
    )
    if not maintenance:
        maintenance = make_cc_project("Maintenance", org)

    test_user = "test@firecontrol.com"
    if not frappe.db.exists("User", test_user):
        frappe.get_doc(
            {
                "doctype": "User",
                "email": test_user,
                "first_name": "test",
                "send_welcome_email": 0,
                "user_type": "Website User",
            }
        ).insert(ignore_permissions=True)
        update_password(test_user, "admin", logout_all_sessions=False)

    for email, role in (
        ("platform@firecontrol.com", "Agent"),
        ("agent@firecontrol.com", "Agent"),
        ("customer@firecontrol.com", "Customer"),
        ("test@firecontrol.com", "Customer"),
    ):
        if not frappe.db.exists("User", email):
            continue
        make_cc_organization_member(org, email, role)
        make_cc_project_member(general, email, role)

    make_cc_organization_member(org, "platform@firecontrol.com", "Agent")
    make_cc_organization_member(org, test_user, "Customer")
    make_cc_project_member(maintenance, "platform@firecontrol.com", "Agent")
    make_cc_project_member(maintenance, test_user, "Customer")

    frappe.db.commit()
    print(f"E2E projects ready on {org}:")
    print(f"  General: {general}")
    print(f"  Maintenance: {maintenance}")
