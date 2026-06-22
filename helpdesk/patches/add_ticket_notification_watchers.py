import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import ensure_long_text_column


def execute():
    create_custom_fields(
        {
            "HD Ticket": [
                {
                    "fieldname": "notification_watchers",
                    "fieldtype": "Long Text",
                    "insert_after": "cc_project",
                    "label": "Notification Watchers",
                    "hidden": 1,
                    "read_only": 1,
                }
            ],
        }
    )
    ensure_long_text_column("HD Ticket", "notification_watchers")
    frappe.db.commit()
    frappe.clear_cache(doctype="HD Ticket")
