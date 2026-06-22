import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import ensure_link_column


def execute():
    create_custom_fields(
        {
            "HD Ticket Type": [
                {
                    "fieldname": "cc_organization",
                    "fieldtype": "Link",
                    "label": "Organization",
                    "options": "CC Organization",
                    "insert_after": "disabled",
                    "read_only": 1,
                }
            ],
        },
        ignore_validate=True,
    )
    ensure_link_column("HD Ticket Type", "cc_organization")
    frappe.db.commit()
    frappe.clear_cache(doctype="HD Ticket Type")
