import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def execute():
    create_custom_fields(get_project_custom_fields())
    ensure_firecontrol_default_project()


def get_project_custom_fields():
    return {
        "HD Ticket": [
            {
                "fieldname": "cc_project",
                "fieldtype": "Link",
                "insert_after": "cc_organization",
                "label": "Project",
                "options": "CC Project",
                "in_standard_filter": 1,
                "in_list_view": 1,
            }
        ],
    }


def ensure_firecontrol_default_project():
    from helpdesk.tenant.organizations import (
        resolve_firecontrol_general_project,
        resolve_firecontrol_organization,
    )

    org = resolve_firecontrol_organization()
    if not org:
        return
    if resolve_firecontrol_general_project(org):
        return
    frappe.get_doc(
        {
            "doctype": "CC Project",
            "project_name": "General",
            "cc_organization": org,
            "active": 1,
        }
    ).insert(ignore_permissions=True)
    frappe.db.commit()
