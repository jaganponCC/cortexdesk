"""Milestone and parent ticket fields for planning hierarchy."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import physical_column_exists


def execute():
    create_custom_fields(
        {
            "HD Ticket": [
                {
                    "fieldname": "milestone",
                    "fieldtype": "Data",
                    "label": "Milestone",
                    "insert_after": "time_estimate",
                    "in_standard_filter": 1,
                },
                {
                    "fieldname": "parent_ticket",
                    "fieldtype": "Link",
                    "label": "Parent Ticket",
                    "options": "HD Ticket",
                    "insert_after": "milestone",
                },
            ],
        },
        ignore_validate=True,
    )

    if not physical_column_exists("HD Ticket", "milestone"):
        frappe.db.add_column("HD Ticket", "milestone", "varchar(140)")
    if not physical_column_exists("HD Ticket", "parent_ticket"):
        frappe.db.add_column("HD Ticket", "parent_ticket", "varchar(140)")
