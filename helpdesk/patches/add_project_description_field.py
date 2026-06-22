"""Add optional description field to CC Project (skip when DocType already has it)."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def execute():
    if frappe.get_meta("CC Project").has_field("description"):
        return
    create_custom_fields(get_project_description_fields())


def get_project_description_fields():
    return {
        "CC Project": [
            {
                "fieldname": "description",
                "fieldtype": "Small Text",
                "insert_after": "project_name",
                "label": "Description",
            }
        ],
    }
