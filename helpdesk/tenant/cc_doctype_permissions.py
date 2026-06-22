from __future__ import annotations

import frappe

from helpdesk.tenant.membership import get_user_member_organizations, get_user_projects
from helpdesk.tenant.session import get_session_organization, is_global_administrator


def _is_cc_workspace_manager(user: str) -> bool:
    roles = frappe.get_roles(user)
    return "HD Platform Admin" in roles or "Agent Manager" in roles


def _member_project_sql(user: str) -> str:
    projects = get_user_projects(user)
    if not projects:
        return "1=0"
    in_list = ", ".join(frappe.db.escape(p) for p in projects)
    return f"`tabCC Project`.name IN ({in_list})"


def _member_organization_sql(user: str) -> str:
    orgs = get_user_member_organizations(user)
    if not orgs:
        return "1=0"
    in_list = ", ".join(frappe.db.escape(o) for o in orgs)
    return f"`tabCC Organization`.name IN ({in_list})"


def _workspace_organization_sql(user: str, *, table: str, org_column: str) -> str:
    session_org = get_session_organization(user)
    if session_org:
        return f"`{table}`.{org_column} = {frappe.db.escape(session_org)}"
    return _member_organization_sql(user) if org_column == "name" else _member_project_sql(user)


def cc_project_permission_query(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    if is_global_administrator(user) or "System Manager" in frappe.get_roles(user):
        return None
    if _is_cc_workspace_manager(user):
        return _workspace_organization_sql(
            user, table="tabCC Project", org_column="cc_organization"
        )
    return _member_project_sql(user)


def cc_project_has_permission(doc, ptype: str | None = None, user: str | None = None) -> bool:
    user = user or frappe.session.user
    if is_global_administrator(user) or "System Manager" in frappe.get_roles(user):
        return True
    if _is_cc_workspace_manager(user):
        session_org = get_session_organization(user)
        if session_org:
            return doc.cc_organization == session_org
        return doc.name in get_user_projects(user)
    return doc.name in get_user_projects(user)


def cc_organization_permission_query(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    if is_global_administrator(user) or "System Manager" in frappe.get_roles(user):
        return None
    if _is_cc_workspace_manager(user):
        return _workspace_organization_sql(
            user, table="tabCC Organization", org_column="name"
        )
    return _member_organization_sql(user)


def cc_organization_has_permission(doc, ptype: str | None = None, user: str | None = None) -> bool:
    user = user or frappe.session.user
    if is_global_administrator(user) or "System Manager" in frappe.get_roles(user):
        return True
    if _is_cc_workspace_manager(user):
        session_org = get_session_organization(user)
        if session_org:
            return doc.name == session_org
        return doc.name in get_user_member_organizations(user)
    return doc.name in get_user_member_organizations(user)
