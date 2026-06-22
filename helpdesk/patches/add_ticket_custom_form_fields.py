import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import ensure_long_text_column


def execute():
    create_custom_fields(
        {
            "HD Ticket": [
                {
                    "fieldname": "cc_custom_field_values",
                    "fieldtype": "Long Text",
                    "label": "Custom Field Values",
                    "insert_after": "location",
                    "read_only": 1,
                    "hidden": 1,
                }
            ],
        },
        ignore_validate=True,
    )
    ensure_long_text_column("HD Ticket", "cc_custom_field_values")
    frappe.db.commit()
    frappe.clear_cache(doctype="HD Ticket")
