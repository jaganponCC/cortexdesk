"""Archive flag on CC Organization and CC Project for soft-delete with restore."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import physical_column_exists


def execute():
    create_custom_fields(
        {
            "CC Organization": [
                {
                    "fieldname": "archived",
                    "fieldtype": "Check",
                    "label": "Archived",
                    "default": "0",
                    "insert_after": "active",
                    "read_only": 1,
                },
            ],
            "CC Project": [
                {
                    "fieldname": "archived",
                    "fieldtype": "Check",
                    "label": "Archived",
                    "default": "0",
                    "insert_after": "active",
                    "read_only": 1,
                },
            ],
        },
        ignore_validate=True,
    )

    if not physical_column_exists("CC Organization", "archived"):
        frappe.db.sql_ddl(
            "ALTER TABLE `tabCC Organization` ADD COLUMN `archived` int(1) NOT NULL DEFAULT 0"
        )
    if not physical_column_exists("CC Project", "archived"):
        frappe.db.sql_ddl(
            "ALTER TABLE `tabCC Project` ADD COLUMN `archived` int(1) NOT NULL DEFAULT 0"
        )

    frappe.db.commit()
    frappe.clear_cache(doctype="CC Organization")
    frappe.clear_cache(doctype="CC Project")
