import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import ensure_link_column


def execute():
    create_custom_fields(get_routed_from_custom_fields())
    ensure_link_column("HD Ticket", "cc_routed_from_organization")
    ensure_link_column("HD Ticket", "cc_routed_from_project")
    frappe.db.commit()


def get_routed_from_custom_fields():
    return {
        "HD Ticket": [
            {
                "fieldname": "cc_routed_from_organization",
                "fieldtype": "Link",
                "insert_after": "cc_project",
                "label": "Routed From Organisation",
                "options": "CC Organization",
                "read_only": 1,
                "hidden": 1,
            },
            {
                "fieldname": "cc_routed_from_project",
                "fieldtype": "Link",
                "insert_after": "cc_routed_from_organization",
                "label": "Routed From Project",
                "options": "CC Project",
                "read_only": 1,
                "hidden": 1,
            },
        ],
    }
