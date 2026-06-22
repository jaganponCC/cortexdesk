import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.constants import (
    FIRECONTROL_ORG_DISPLAY_NAME,
    FIRECONTROL_ORG_SLUG,
)


def execute():
    create_custom_fields(get_tenancy_custom_fields())
    ensure_platform_admin_role()
    ensure_firecontrol_organization()
    backfill_ticket_organizations()


def get_tenancy_custom_fields():
    return {
        "HD Ticket": [
            {
                "fieldname": "cc_organization",
                "fieldtype": "Link",
                "insert_after": "customer",
                "label": "Organization",
                "options": "CC Organization",
                "in_standard_filter": 1,
                "in_list_view": 1,
            }
        ],
        "HD Notification": [
            {
                "fieldname": "cc_organization",
                "fieldtype": "Link",
                "insert_after": "reference_ticket",
                "label": "Organization",
                "options": "CC Organization",
                "read_only": 1,
                "in_standard_filter": 1,
            }
        ],
        "User": [
            {
                "fieldname": "cc_default_organization",
                "fieldtype": "Link",
                "insert_after": "language",
                "label": "Default CC Organization",
                "options": "CC Organization",
            }
        ],
    }


def ensure_platform_admin_role():
    if frappe.db.exists("Role", "HD Platform Admin"):
        return
    frappe.get_doc({"doctype": "Role", "role_name": "HD Platform Admin"}).insert(
        ignore_permissions=True
    )


def ensure_firecontrol_organization():
    if frappe.db.exists("CC Organization", {"slug": FIRECONTROL_ORG_SLUG, "active": 1}):
        return
    frappe.get_doc(
        {
            "doctype": "CC Organization",
            "organization_name": FIRECONTROL_ORG_DISPLAY_NAME,
            "slug": "firecontrol",
            "active": 1,
            "email_domains": "firecontrol.com",
        }
    ).insert(ignore_permissions=True)
    frappe.db.commit()


def backfill_ticket_organizations():
    if not frappe.db.has_column("HD Ticket", "cc_organization"):
        return
    from helpdesk.tenant.organizations import resolve_firecontrol_organization

    org = resolve_firecontrol_organization()
    if not org:
        return
    frappe.db.sql(
        """
        UPDATE `tabHD Ticket`
        SET cc_organization = %s
        WHERE IFNULL(cc_organization, '') = ''
        """,
        (org,),
    )
