"""Extended User profile fields for TicketFlow (phone parts, languages, gender)."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def execute():
    create_custom_fields(get_user_profile_custom_fields())


def get_user_profile_custom_fields():
    return {
        "User": [
            {
                "fieldname": "cc_phone_country_code",
                "fieldtype": "Data",
                "insert_after": "mobile_no",
                "label": "Phone Country Code",
            },
            {
                "fieldname": "cc_phone_extension",
                "fieldtype": "Data",
                "insert_after": "cc_phone_country_code",
                "label": "Phone Extension",
            },
            {
                "fieldname": "cc_languages",
                "fieldtype": "Small Text",
                "insert_after": "language",
                "label": "Languages",
            },
            {
                "fieldname": "cc_gender",
                "fieldtype": "Select",
                "insert_after": "cc_languages",
                "label": "Gender",
                "options": "\n".join(
                    ["", "Male", "Female", "Non-binary", "Prefer not to say", "Other"]
                ),
            },
        ],
    }
