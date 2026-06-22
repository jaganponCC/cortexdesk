import frappe

from helpdesk.tenant.permissions import get_organization_filter_sql
from helpdesk.tenant.session import is_global_administrator


def permission_query(user):
    if not user:
        user = frappe.session.user
    org = get_organization_filter_sql(user)
    if is_global_administrator(user) and not org:
        return
    if org and org != "__no_org__":
        return f"`tabHD Notification`.cc_organization = {org}"
    if org == "__no_org__":
        return "1=0"
    return "`tabHD Notification`.user_to = {user}".format(user=frappe.db.escape(user))
