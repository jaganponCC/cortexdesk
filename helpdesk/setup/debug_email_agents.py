"""Debug agent email notification recipients on the current site."""

import frappe

from helpdesk.tenant.organizations import (
    get_organization_agent_users,
    get_project_agent_users,
    resolve_cortexcraft_organization,
)


def execute():
    admin_email = frappe.db.get_value("User", "Administrator", "email")
    print(f"Administrator email: {admin_email!r}")

    jagan = "jagan.pon@cortexcraft.ai"
    print(f"jagan enabled: {frappe.db.get_value('User', jagan, 'enabled')}")
    print(f"jagan HD Agent exists: {frappe.db.exists('HD Agent', jagan)}")

    org = resolve_cortexcraft_organization()
    proj = frappe.db.get_value(
        "CC Project", {"cc_organization": org, "active": 1}, "name"
    )
    print(f"cortexcraft org: {org}, project: {proj}")
    print(f"project agents (SQL): {get_project_agent_users(proj)}")
    print(f"org agents (SQL): {get_organization_agent_users(org)}")

    members = frappe.get_all(
        "CC Project Member",
        filters={"parent": proj, "active": 1},
        fields=["user"],
    )
    print(f"project members: {members}")

    tickets = frappe.get_all(
        "HD Ticket",
        fields=["name", "subject", "cc_organization", "cc_project", "raised_by"],
        order_by="creation desc",
        limit=3,
    )
    print(f"recent tickets: {tickets}")

    settings = {
        "skip_email_workflow": frappe.db.get_single_value(
            "HD Settings", "skip_email_workflow"
        ),
        "enable_new_ticket_email_to_agent": frappe.db.get_single_value(
            "HD Settings", "enable_new_ticket_email_to_agent"
        ),
        "send_acknowledgement_email": frappe.db.get_single_value(
            "HD Settings", "send_acknowledgement_email"
        ),
        "mute_emails": frappe.conf.get("mute_emails"),
    }
    print(f"email settings: {settings}")

    outgoing = frappe.db.get_value(
        "Email Account",
        {"default_outgoing": 1, "enable_outgoing": 1},
        ["name", "email_id", "awaiting_password"],
        as_dict=True,
    )
    print(f"default outgoing: {outgoing}")
    if outgoing and outgoing.get("awaiting_password"):
        print(
            "BLOCKER: awaiting_password=1 on default outgoing account — "
            "no emails will send until a Google App Password is saved."
        )

    errors = frappe.get_all(
        "Error Log",
        filters={"error": ["like", "%Agent % Email%"]},
        fields=["name", "error", "creation"],
        order_by="creation desc",
        limit=5,
    )
    for row in errors:
        print(f"error log [{row.creation}]: {row.error[:300]}")
