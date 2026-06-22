"""bench --site helpdesk.localhost execute helpdesk.debug_admin_org.execute"""


def execute():
    import frappe

    from helpdesk.api.tenant import get_workspace_context
    from helpdesk.tenant.membership import (
        get_user_member_organizations,
        is_platform_admin,
        user_belongs_to_organization,
    )

    frappe.set_user("Administrator")
    print("cc_default_organization:", frappe.db.get_value("User", "Administrator", "cc_default_organization"))
    print("orgs on site:", frappe.get_all("CC Organization", fields=["name", "organization_name"]))
    print("member_orgs:", get_user_member_organizations("Administrator"))
    print("platform_admin:", is_platform_admin("Administrator"))
    print("belongs FireControl:", user_belongs_to_organization("Administrator", "FireControl"))
    for org in frappe.get_all("CC Organization", pluck="name"):
        print(f"  belongs {org}:", user_belongs_to_organization("Administrator", org))
    ctx = get_workspace_context()
    print("workspace:", {k: ctx[k] for k in ("active_organization", "session_organization", "is_platform_admin", "organizations")})
