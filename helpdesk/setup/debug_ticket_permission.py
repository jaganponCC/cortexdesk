"""Debug HD Ticket write permission for a user."""

import frappe

from helpdesk.helpdesk.doctype.hd_ticket.hd_ticket import has_permission
from helpdesk.tenant.permissions import ticket_organization_access
from helpdesk.utils import is_agent


def execute(
    ticket_id: str = "0017",
    user: str = "jagan.pon@cortexcraft.ai",
):
    doc = frappe.get_doc("HD Ticket", ticket_id)
    print(f"Ticket {doc.name}: {doc.subject}")
    print(f"  org={doc.cc_organization} project={doc.cc_project}")
    print(f"  raised_by={doc.raised_by} _assign={doc.get('_assign')}")

    frappe.set_user(user)
    try:
        print(f"\nUser: {user}")
        print(f"  is_agent: {is_agent(user)}")
        print(f"  roles: {frappe.get_roles(user)}")
        print(f"  HD Agent: {frappe.db.exists('HD Agent', {'user': user, 'is_active': 1})}")

        from helpdesk.tenant.session import get_session_organization

        print(f"  session_org: {get_session_organization(user)}")
        from helpdesk.tenant.membership import get_user_projects, get_user_member_organizations

        print(f"  member_orgs: {get_user_member_organizations(user)}")
        print(f"  projects: {get_user_projects(user)}")

        for ptype in ("read", "write"):
            org_access = ticket_organization_access(doc, user, ptype=ptype)
            perm = has_permission(doc, user=user, ptype=ptype)
            print(f"  ticket_organization_access({ptype}): {org_access}")
            print(f"  has_permission({ptype}): {perm}")

        try:
            doc.check_permission("write")
            print("  check_permission(write): OK")
        except Exception as e:
            print(f"  check_permission(write): FAIL — {e}")
    finally:
        frappe.set_user("Administrator")
