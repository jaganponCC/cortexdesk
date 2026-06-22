import frappe
from frappe.permissions import add_permission, update_permission_property


def execute():
    """Ensure portal, agent, and platform roles can read CC tenancy DocTypes (production-safe)."""
    role_perms = {
        "CC Project": (
            "All",
            "Agent",
            "Customer",
            "HD Platform Admin",
            "Agent Manager",
        ),
        "CC Organization": (
            "All",
            "Agent",
            "Customer",
            "HD Platform Admin",
            "Agent Manager",
        ),
    }
    for doctype, roles in role_perms.items():
        if not frappe.db.exists("DocType", doctype):
            continue
        for role in roles:
            if not frappe.db.exists("Role", role):
                continue
            add_permission(doctype, role, 0)
            update_permission_property(doctype, role, 0, "read", 1)
