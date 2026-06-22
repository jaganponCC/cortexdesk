import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def execute():
    create_custom_fields(
        {
            "Contact": [
                {
                    "fieldname": "cc_organization",
                    "fieldtype": "Link",
                    "insert_after": "company_name",
                    "label": "Organization",
                    "options": "CC Organization",
                    "in_standard_filter": 1,
                }
            ]
        }
    )
    backfill_contact_organizations()


def backfill_contact_organizations():
    for org_name in frappe.get_all("CC Organization", pluck="name"):
        org = frappe.get_doc("CC Organization", org_name)
        for row in org.members or []:
            if not row.user:
                continue
            email = (row.email or row.user).strip().lower()
            if not email:
                continue
            _set_contact_org_for_email(email, org_name, row.user)

    for user_row in frappe.get_all(
        "User",
        filters={"cc_default_organization": ["is", "set"]},
        fields=["name", "email", "cc_default_organization"],
    ):
        email = (user_row.email or user_row.name).strip().lower()
        if email:
            _set_contact_org_for_email(
                email, user_row.cc_default_organization, user_row.name
            )


def _set_contact_org_for_email(email: str, organization: str, user: str):
    contact_name = frappe.db.get_value("Contact", {"email_id": email}, "name")
    if contact_name:
        frappe.db.set_value(
            "Contact",
            contact_name,
            "cc_organization",
            organization,
            update_modified=False,
        )
        return

    first_name = frappe.db.get_value("User", user, "first_name") or email.split("@")[0]
    last_name = frappe.db.get_value("User", user, "last_name") or ""
    doc = frappe.get_doc(
        {
            "doctype": "Contact",
            "first_name": first_name,
            "last_name": last_name,
            "cc_organization": organization,
            "email_ids": [{"email_id": email, "is_primary": 1}],
        }
    )
    doc.insert(ignore_permissions=True)
