import frappe
from frappe.permissions import add_permission, update_permission_property


def execute():
    """Read access on CC Project / CC Organization for portal users and agents."""
    roles = ("All", "Agent", "Customer", "HD Platform Admin", "Agent Manager")
    for doctype in ("CC Project", "CC Organization"):
        for role in roles:
            if not frappe.db.exists("Role", role):
                continue
            add_permission(doctype, role, 0)
            update_permission_property(doctype, role, 0, "read", 1)
            update_permission_property(doctype, role, 0, "write", 0)
            update_permission_property(doctype, role, 0, "create", 0)
            update_permission_property(doctype, role, 0, "delete", 0)
