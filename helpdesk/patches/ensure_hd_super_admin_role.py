import frappe

from helpdesk.tenant.membership import ensure_user_role


def execute():
    if not frappe.db.exists("Role", "HD Super Admin"):
        frappe.get_doc({"doctype": "Role", "role_name": "HD Super Admin"}).insert(
            ignore_permissions=True
        )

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