"""Remove dancesing project access from FireControl demo accounts."""

import frappe

from helpdesk.setup.seed_firecontrol_demo import ORG as FIRECONTROL

DEMO_USERS = (
    "Administrator",
    "platform@firecontrol.com",
    "agent@firecontrol.com",
    "customer@firecontrol.com",
)


def execute():
    other_orgs = [
        o
        for o in frappe.get_all("CC Organization", filters={"active": 1}, pluck="name")
        if o != FIRECONTROL
    ]
    if not other_orgs:
        print("No other organisations to revoke.")
        return

    for user in DEMO_USERS:
        if not frappe.db.exists("User", user):
            continue
        for org in other_orgs:
            for project in frappe.get_all(
                "CC Project", filters={"cc_organization": org}, pluck="name"
            ):
                frappe.db.delete(
                    "CC Project Member",
                    {"parent": project, "parenttype": "CC Project", "user": user},
                )
            org_doc = frappe.get_doc("CC Organization", org)
            org_doc.members = [m for m in org_doc.members if m.user != user]
            org_doc.save(ignore_permissions=True)

        frappe.db.set_value("User", user, "cc_default_organization", FIRECONTROL)

    frappe.db.commit()
    print(f"Revoked non-{FIRECONTROL} project membership for demo users.")
