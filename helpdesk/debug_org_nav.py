import frappe

from helpdesk.api.auth import get_user


def execute():
    for u in ["Administrator", "platform@firecontrol.com", "agent@firecontrol.com"]:
        frappe.set_user(u)
        d = get_user()
        print(
            u,
            "can_access_organisations_nav=",
            d.get("can_access_organisations_nav"),
            "is_platform_admin=",
            d.get("is_platform_admin"),
        )
