"""One-off: ensure Customer role + clear cached home page for portal users."""

import frappe

from helpdesk.setup.portal_home import clear_portal_home_page_cache, ensure_portal_user_roles
from helpdesk.tenant.customer import is_portal_customer


def execute():
    updated = 0
    for user in frappe.get_all("User", filters={"enabled": 1}, pluck="name"):
        if user in ("Guest", "Administrator"):
            continue
        if is_portal_customer(user):
            ensure_portal_user_roles(user)
            clear_portal_home_page_cache(user)
            updated += 1
    frappe.db.commit()
    print(f"Prepared {updated} portal user(s) for helpdesk home redirect.")
