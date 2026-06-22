"""Inspect organisation access per user. bench --site SITE execute helpdesk.setup.inspect_org_access.execute"""


def execute():
    import frappe

    from helpdesk.tenant.membership import (
        get_accessible_organizations,
        get_user_member_organizations,
        is_platform_admin,
    )

    for user in (
        "Administrator",
        "platform@firecontrol.com",
        "agent@firecontrol.com",
    ):
        if not frappe.db.exists("User", user):
            continue
        print(f"\n=== {user} ===")
        print("  platform_admin:", is_platform_admin(user))
        print("  member_orgs:", get_user_member_organizations(user))
        print("  accessible:", get_accessible_organizations(user))
        print("  cc_default:", frappe.db.get_value("User", user, "cc_default_organization"))
