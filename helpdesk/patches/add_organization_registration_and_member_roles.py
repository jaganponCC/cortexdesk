"""Registration profile fields and member-role bootstrap for CC Organization."""

import frappe

from helpdesk.tenant.constants import FIRECONTROL_ORG_DISPLAY_NAME, FIRECONTROL_ORG_SLUG
from helpdesk.tenant.member_roles import seed_default_member_roles

FIRECONTROL_REGISTRATION = {
    "organization_name": FIRECONTROL_ORG_DISPLAY_NAME,
    "slug": FIRECONTROL_ORG_SLUG,
    "company_address": "Unit O, 4 Edinburgh Street, Onehunga, Auckland 1061",
    "billing_address": "PO Box 87122, Meadowbank, Auckland",
    "nzbn": "9429039700506",
    "gst_number": "063-237-752",
    "invoicing_contact_name": "FCSL Accounts Payable",
    "invoicing_contact_email": "AP@FIRECONTROL.CO.NZ",
    "invoicing_contact_phone": "(+64) 9 634 0994",
    "email_domains": "firecontrol.com",
}


def execute():
    backfill_member_roles()
    update_firecontrol_registration()


def backfill_member_roles():
    for org in frappe.get_all("CC Organization", pluck="name"):
        seed_default_member_roles(org)
        _link_members_to_default_roles(org)
    frappe.db.commit()


def _link_members_to_default_roles(organization: str) -> None:
    org = frappe.get_doc("CC Organization", organization)
    changed = False
    for row in org.members:
        if row.get("cc_member_role"):
            continue
        from helpdesk.tenant.member_roles import get_member_role_for_tier

        linked = get_member_role_for_tier(organization, row.member_role or "Customer")
        if linked:
            row.cc_member_role = linked
            changed = True
    if changed:
        org.save(ignore_permissions=True)


def update_firecontrol_registration():
    org_name = frappe.db.get_value(
        "CC Organization",
        {"slug": FIRECONTROL_ORG_SLUG},
        "name",
    )
    if not org_name:
        return
    updates = {k: v for k, v in FIRECONTROL_REGISTRATION.items() if k != "slug"}
    for field, value in updates.items():
        frappe.db.set_value("CC Organization", org_name, field, value, update_modified=False)
    frappe.db.commit()
