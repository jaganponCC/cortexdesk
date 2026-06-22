"""Seed Cortexcraft agent + support email for jagan.pon@cortexcraft.ai.

Run:
  bench --site <site> execute helpdesk.setup.seed_cortexcraft_jagan.execute

Optional (real Gmail / Google Workspace IMAP):
  set CORTEXCRAFT_EMAIL_APP_PASSWORD=<16-char app password>
  bench --site <site> execute helpdesk.setup.seed_cortexcraft_jagan.execute

Without CORTEXCRAFT_EMAIL_APP_PASSWORD the Email Account is created with
awaiting_password=1 so you can paste a Google App Password in Desk later.
"""

from __future__ import annotations

import os

import frappe
from frappe.utils.password import update_password

from helpdesk.patches.ensure_cortexcraft_admin_org import (
    ensure_cortexcraft_default_project,
    ensure_cortexcraft_organization,
)
from helpdesk.test_utils import make_cc_organization_member, make_cc_project_member

EMAIL = "jagan.pon@cortexcraft.ai"
DEMO_PASSWORD = "admin"
EMAIL_ACCOUNT_NAME = "CortexCraft Support"


def execute():
    from helpdesk.setup.configure_demo_site import execute as configure_demo_site

    configure_demo_site()

    organization = ensure_cortexcraft_organization()
    project = ensure_cortexcraft_default_project(organization)

    ensure_user()
    ensure_roles(["Agent", "Agent Manager"])
    ensure_hd_agent()
    make_cc_organization_member(organization, EMAIL, "Agent")
    make_cc_project_member(project, EMAIL, "Agent")
    frappe.db.set_value("User", EMAIL, "cc_default_organization", organization)

    email_name = ensure_email_account()
    frappe.db.commit()

    print("\n--- CortexCraft setup (jagan.pon@cortexcraft.ai) ---")
    print(f"  Login: {EMAIL}")
    print(f"  Password: {DEMO_PASSWORD}")
    print(f"  Organisation: {organization}")
    print(f"  Project: {project}")
    print(f"  Email Account: {email_name}")
    if frappe.db.get_value("Email Account", email_name, "awaiting_password"):
        print(
            "  Email: awaiting_password=1 — set Google App Password in "
            "Settings → Email Accounts or re-run with CORTEXCRAFT_EMAIL_APP_PASSWORD"
        )
    print("  Desk: /helpdesk")
    print("----------------------------------------------------\n")


def ensure_user() -> None:
    if frappe.db.exists("User", EMAIL):
        frappe.db.set_value("User", EMAIL, "user_type", "System User", update_modified=False)
        update_password(EMAIL, DEMO_PASSWORD, logout_all_sessions=False)
        return
    doc = frappe.get_doc(
        {
            "doctype": "User",
            "email": EMAIL,
            "first_name": "Jagan",
            "last_name": "Pon",
            "send_welcome_email": 0,
            "user_type": "System User",
        }
    )
    doc.insert(ignore_permissions=True)
    update_password(EMAIL, DEMO_PASSWORD, logout_all_sessions=False)


def ensure_roles(roles: list[str]) -> None:
    for role in roles:
        if frappe.db.exists("Has Role", {"parent": EMAIL, "role": role}):
            continue
        frappe.get_doc(
            {
                "doctype": "Has Role",
                "parent": EMAIL,
                "parenttype": "User",
                "parentfield": "roles",
                "role": role,
            }
        ).insert(ignore_permissions=True)


def ensure_hd_agent() -> None:
    if frappe.db.exists("HD Agent", {"user": EMAIL}):
        return
    frappe.get_doc(
        {
            "doctype": "HD Agent",
            "user": EMAIL,
            "agent_name": "Jagan Pon",
            "is_active": 1,
        }
    ).insert(ignore_permissions=True)


def ensure_email_account() -> str:
    existing = frappe.db.get_value("Email Account", {"email_id": EMAIL}, "name")
    if existing:
        return existing

    app_password = (os.environ.get("CORTEXCRAFT_EMAIL_APP_PASSWORD") or "").replace(" ", "")
    awaiting = not app_password

    doc = frappe.get_doc(
        {
            "doctype": "Email Account",
            "email_account_name": EMAIL_ACCOUNT_NAME,
            "email_id": EMAIL,
            "service": "GMail",
            "enable_incoming": 1,
            "enable_outgoing": 1,
            "default_incoming": 1,
            "default_outgoing": 1,
            "email_sync_option": "ALL",
            "initial_sync_count": 100,
            "create_contact": 1,
            "track_email_status": 1,
            "use_imap": 1,
            "use_ssl": 1,
            "use_tls": 1,
            "email_server": "imap.gmail.com",
            "incoming_port": 993,
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "awaiting_password": 1 if awaiting else 0,
        }
    )
    doc.append("imap_folder", {"append_to": "HD Ticket", "folder_name": "INBOX"})
    if app_password:
        doc.password = app_password

    frappe.local.flags.in_test = True
    try:
        doc.insert(ignore_permissions=True)
    finally:
        frappe.local.flags.in_test = False

    return doc.name
