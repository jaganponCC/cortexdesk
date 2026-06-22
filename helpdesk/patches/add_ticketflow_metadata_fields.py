import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import ensure_link_column


def execute():
    create_custom_fields(
        {
            "HD Ticket": [
                {
                    "fieldname": "location",
                    "fieldtype": "Data",
                    "label": "Location",
                    "insert_after": "ticket_type",
                }
            ],
            "HD Ticket Status": [
                {
                    "fieldname": "cc_organization",
                    "fieldtype": "Link",
                    "label": "Organization",
                    "options": "CC Organization",
                    "insert_after": "enabled",
                    "read_only": 1,
                }
            ],
            "HD Ticket Priority": [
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
    ensure_link_column("HD Ticket", "location")
    ensure_link_column("HD Ticket Status", "cc_organization")
    ensure_link_column("HD Ticket Priority", "cc_organization")
    frappe.db.commit()
    frappe.clear_cache(doctype="HD Ticket")
    frappe.clear_cache(doctype="HD Ticket Status")
    frappe.clear_cache(doctype="HD Ticket Priority")
