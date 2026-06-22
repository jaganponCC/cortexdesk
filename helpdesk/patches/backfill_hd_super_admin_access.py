"""Assign HD Super Admin to org Admins and grant metadata DocPerms."""

import frappe

from helpdesk.setup.install import add_ticket_metadata_permissions
from helpdesk.tenant.membership import ensure_user_role


def execute():
    if not frappe.db.exists("Role", "HD Super Admin"):
        frappe.get_doc({"doctype": "Role", "role_name": "HD Super Admin"}).insert(
            ignore_permissions=True
        )

    add_ticket_metadata_permissions()

    for row in frappe.get_all("Has Role", filters={"role": "HD Platform Admin"}, pluck="parent"):
        if row in ("Guest", "Administrator"):
            continue
        ensure_user_role(row, "HD Super Admin")

    for row in frappe.get_all(
        "CC Project Member",
        filters={"member_role": "Agent", "active": 1},
        fields=["user"],
    ):
        user = row.get("user")
        if not user or user in ("Guest", "Administrator"):
            continue
        ensure_user_role(user, "HD Super Admin")

    frappe.db.commit()
