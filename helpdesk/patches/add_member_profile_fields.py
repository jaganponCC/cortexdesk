"""Member profile JSON on org members + CC Member Profile Field DocType."""

import frappe

from helpdesk.tenant.db_schema import ensure_long_text_column
from helpdesk.tenant.member_profile import seed_default_member_profile_fields


def execute():
    ensure_long_text_column("CC Organization Member", "member_profile")
    for org in frappe.get_all("CC Organization", pluck="name"):
        seed_default_member_profile_fields(org)
    frappe.db.commit()
    frappe.clear_cache(doctype="CC Organization Member")
