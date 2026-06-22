import frappe


def execute():
    if frappe.db.exists("Role", "Developer"):
        return
    frappe.get_doc(
        {
            "doctype": "Role",
            "role_name": "Developer",
            "desk_access": 0,
        }
    ).insert(ignore_permissions=True)
