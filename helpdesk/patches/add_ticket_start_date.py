"""Start date field for GitLab-style issue planning."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import physical_column_exists


def execute():
    create_custom_fields(
        {
            "HD Ticket": [
                {
                    "fieldname": "start_date",
                    "fieldtype": "Date",
                    "label": "Start date",
                    "insert_after": "due_date",
                },
            ],
        },
        ignore_validate=True,
    )

    if not physical_column_exists("HD Ticket", "start_date"):
        frappe.db.add_column("HD Ticket", "start_date", "date")
