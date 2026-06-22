import frappe

from helpdesk.tenant.admin_access import is_super_admin
from helpdesk.tenant.membership import user_can_manage_organization
from helpdesk.tenant.session import get_active_organization, get_session_organization


def test_org_admin_is_super_admin():
    frappe.set_user("Administrator")
    org = frappe.db.get_value("CC Organization", {"slug": "cortexcraft"}, "name")
    if not org:
        return
    user = frappe.db.get_value(
        "CC Organization Member",
        {"parent": org, "member_role": "Agent", "active": 1},
        "user",
    )
    if not user:
        return
    assert user_can_manage_organization(user, org)
    assert is_super_admin(user)


def test_frappe_administrator_has_org_nav_only():
    from helpdesk.tenant.admin_access import can_access_organisations_nav

    assert can_access_organisations_nav("Administrator")
    frappe.set_user("Administrator")
    assert is_super_admin("Administrator")
