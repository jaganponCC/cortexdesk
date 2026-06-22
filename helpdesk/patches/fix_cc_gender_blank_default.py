"""Leave sex/gender unset by default; clear auto-filled Male values."""

import frappe


def execute():
    _fix_custom_field_options()
    frappe.db.sql(
        """
        UPDATE `tabUser`
        SET cc_gender = NULL
        WHERE cc_gender = 'Male'
        """
    )
    frappe.db.commit()


def _fix_custom_field_options():
    name = frappe.db.get_value("Custom Field", {"dt": "User", "fieldname": "cc_gender"}, "name")
    if not name:
        return
    options = "\n".join(
        ["", "Male", "Female", "Non-binary", "Prefer not to say", "Other"]
    )
    frappe.db.set_value("Custom Field", name, {"default": "", "options": options}, update_modified=False)
