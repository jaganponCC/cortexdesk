"""Set cc_default_organization and project access for demo users."""

import frappe

from helpdesk.api.ticket_builtin_fields import ensure_org_builtin_fields
from helpdesk.tenant.organizations import (
    resolve_cortexcraft_organization,
    resolve_firecontrol_organization,
)
from helpdesk.test_utils import make_cc_organization_member, make_cc_project_member


def execute():
    org = resolve_firecontrol_organization()
    if not org:
        org = resolve_cortexcraft_organization() or ""
    if not org:
        print("No demo organisation found — skip demo workspace defaults.")
        return

    project = frappe.db.get_value(
        "CC Project",
        {"cc_organization": org, "project_name": "General"},
        "name",
    ) or frappe.db.get_value("CC Project", {"cc_organization": org}, "name")
    if not project:
        print(f"No project for {org} — skip demo workspace defaults.")
        return

    for email in (
        "platform@firecontrol.com",
        "agent@firecontrol.com",
        "customer@firecontrol.com",
    ):
        if not frappe.db.exists("User", email):
            continue
        frappe.db.set_value("User", email, "cc_default_organization", org)
        role = "Customer" if "customer@" in email else "Agent"
        make_cc_organization_member(org, email, role)
        make_cc_project_member(project, email, role)

    if frappe.db.exists("DocType", "CC Ticket Builtin Field"):
        for org_name in frappe.get_all(
            "CC Organization", filters={"active": 1}, pluck="name"
        ):
            ensure_org_builtin_fields(org_name)
            doc_name = f"{org_name}-watchers"
            if frappe.db.exists("CC Ticket Builtin Field", doc_name):
                frappe.db.set_value(
                    "CC Ticket Builtin Field",
                    doc_name,
                    "show_on_create",
                    1,
                    update_modified=False,
                )

    frappe.db.commit()
    print(f"Ensured workspace and project membership for demo users on {org}.")
