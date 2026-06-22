from __future__ import annotations

import json

import frappe

from helpdesk.tenant.db_schema import physical_column_exists
from helpdesk.tenant.membership import (
    get_user_member_organizations,
    get_user_projects,
    is_platform_admin,
    user_belongs_to_organization,
    user_belongs_to_project,
)
from helpdesk.tenant.organizations import resolve_cortexcraft_organization
from helpdesk.tenant.session import (
    get_session_organization,
    is_global_administrator,
    ticket_tenancy_ready,
)
from helpdesk.utils import is_agent

READ_PTYPES = frozenset({"read", "select", "print", "email", "report", None})
ROUTED_FROM_ORG_FIELD = "cc_routed_from_organization"


def _ticket_table_has_column(fieldname: str) -> bool:
    return physical_column_exists("HD Ticket", fieldname)


def get_scope_organization(user: str | None = None) -> str | None:
    """Host subdomain workspace, then session, else sole membership; None if ambiguous."""
    user = user or frappe.session.user
    from helpdesk.tenant.host import (
        get_host_workspace_organization,
        user_may_access_workspace_host,
    )

    host_org = get_host_workspace_organization()
    if host_org and user_may_access_workspace_host(user, host_org.name):
        return host_org.name

    session_org = get_session_organization(user)
    if session_org:
        return session_org
    memberships = get_user_member_organizations(user)
    if len(memberships) == 1:
        return memberships[0]
    return None


def get_organization_filter_sql(user: str | None = None) -> str | None:
    """
    SQL fragment value for cc_organization filtering on ticket lists.
    None = no filter (only Frappe Administrator without an active workspace).
    __no_org__ = match nothing until user enters a workspace.
    """
    user = user or frappe.session.user

    if not ticket_tenancy_ready():
        return "__no_org__"

    if is_global_administrator(user):
        cortexcraft_org = resolve_cortexcraft_organization()
        if not cortexcraft_org:
            return "__no_org__"
        return frappe.db.escape(cortexcraft_org)

    scope_org = get_scope_organization(user)
    if not scope_org:
        return "__no_org__"

    if scope_org not in get_user_member_organizations(user):
        return "__no_org__"

    return frappe.db.escape(scope_org)


def get_tenant_ticket_scope_sql(user: str | None = None) -> str:
    """Tickets in the workspace org or routed to Administration from that org."""
    if not ticket_tenancy_ready():
        return "1=0"
    scope_org = get_scope_organization(user)
    if not scope_org:
        return "1=0"
    esc = frappe.db.escape(scope_org)
    if not _ticket_table_has_column(ROUTED_FROM_ORG_FIELD):
        return f"`tabHD Ticket`.cc_organization = {esc}"
    return (
        f"(`tabHD Ticket`.cc_organization = {esc} "
        f"OR `tabHD Ticket`.{ROUTED_FROM_ORG_FIELD} = {esc})"
    )


def append_organization_filter(query: str, user: str | None = None) -> str:
    user = user or frappe.session.user
    if is_global_administrator(user):
        org = get_organization_filter_sql(user)
        if not org or org == "__no_org__":
            return f"({query}) AND 1=0"
        return f"({query}) AND `tabHD Ticket`.cc_organization = {org}"

    scope_sql = get_tenant_ticket_scope_sql(user)
    if scope_sql == "1=0":
        return f"({query}) AND 1=0"
    return f"({query}) AND {scope_sql}"


def is_ticket_assigned_to_user(doc, user: str) -> bool:
    assign = doc.get("_assign")
    if not assign:
        return False
    try:
        assignees = json.loads(assign) if isinstance(assign, str) else assign
        return user in assignees
    except (TypeError, ValueError):
        return False


def _ticket_routed_from_scope(doc, user: str) -> bool:
    if not _ticket_table_has_column(ROUTED_FROM_ORG_FIELD):
        return False
    routed_from = doc.get(ROUTED_FROM_ORG_FIELD)
    if not routed_from:
        return False
    scope_org = get_scope_organization(user)
    if not scope_org or routed_from != scope_org:
        return False
    return user_belongs_to_organization(user, routed_from)


def _platform_admin_workspace_ticket_access(
    doc, user: str, ptype: str | None = "read"
) -> bool | None:
    """Platform admins may manage tickets in their active workspace organisation."""
    from helpdesk.tenant.membership import is_platform_admin, user_can_manage_organization
    from helpdesk.tenant.organizations import get_projects_for_admin_organization

    if not is_platform_admin(user) or is_global_administrator(user):
        return None

    org = doc.get("cc_organization")
    if not org or not user_can_manage_organization(user, org):
        return None

    scope_org = get_scope_organization(user)
    if not scope_org or scope_org != org:
        return None

    project = doc.get("cc_project")
    if project:
        allowed_names = {p["name"] for p in get_projects_for_admin_organization(org)}
        if project not in allowed_names:
            return None

    return True


def _platform_admin_routed_ticket_access(
    doc, user: str, ptype: str | None = "read"
) -> bool | None:
    from helpdesk.tenant.membership import is_platform_admin, user_can_manage_organization

    if not _ticket_table_has_column(ROUTED_FROM_ORG_FIELD):
        return None
    if not is_platform_admin(user) or is_global_administrator(user):
        return None

    cortexcraft = resolve_cortexcraft_organization()
    if not (cortexcraft and doc.get("cc_organization") == cortexcraft):
        return None
    if not _ticket_routed_from_scope(doc, user):
        return None
    if not user_can_manage_organization(user, doc.get(ROUTED_FROM_ORG_FIELD)):
        return None
    return True


def _ticket_matches_agent_scope(doc, user: str) -> bool:
    org = doc.get("cc_organization")
    if not org:
        return False
    if not user_belongs_to_organization(user, org):
        return False
    scope_org = get_scope_organization(user)
    if not scope_org or scope_org != org:
        return False
    project = doc.get("cc_project")
    if project and not user_belongs_to_project(user, project):
        return False
    return True


def _agent_ticket_organization_access(
    doc, user: str, ptype: str | None = "read"
) -> bool:
    if is_ticket_assigned_to_user(doc, user):
        return True

    if _ticket_matches_agent_scope(doc, user):
        return True

    cortexcraft_org = resolve_cortexcraft_organization()
    org = doc.get("cc_organization")
    if (
        cortexcraft_org
        and org == cortexcraft_org
        and _ticket_routed_from_scope(doc, user)
        and _ticket_table_has_column(ROUTED_FROM_ORG_FIELD)
    ):
        return ptype in READ_PTYPES

    return False


def can_create_ticket(user: str | None = None, doc=None) -> bool:
    """True when the user may create a ticket (scope resolved in before_validate)."""
    user = user or frappe.session.user
    if user in ("Guest",):
        return False
    if is_global_administrator(user):
        return bool(resolve_cortexcraft_organization())

    from helpdesk.tenant.membership import get_projects_for_ticket_creation

    explicit_org = doc.get("cc_organization") if doc else None
    return bool(get_projects_for_ticket_creation(user, organization=explicit_org))


def ticket_organization_access(
    doc, user: str | None = None, ptype: str | None = "read"
) -> bool:
    user = user or frappe.session.user
    org = doc.get("cc_organization")

    if is_global_administrator(user):
        cortexcraft_org = resolve_cortexcraft_organization()
        if not cortexcraft_org:
            return False
        return org == cortexcraft_org

    platform_workspace = _platform_admin_workspace_ticket_access(doc, user, ptype)
    if platform_workspace is not None:
        return platform_workspace

    platform_routed = _platform_admin_routed_ticket_access(doc, user, ptype)
    if platform_routed is not None:
        return platform_routed

    if is_agent(user):
        return _agent_ticket_organization_access(doc, user, ptype)

    if not org:
        return False

    if not user_belongs_to_organization(user, org):
        return False

    scope_org = get_scope_organization(user)
    if not scope_org or scope_org != org:
        return False

    project = doc.get("cc_project")
    if project and not user_belongs_to_project(user, project):
        return False

    return True


def user_has_project_ticket_access(doc, user: str) -> bool:
    """True when the ticket is scoped to a project the user belongs to."""
    project = doc.get("cc_project")
    org = doc.get("cc_organization")
    if not project or not org:
        return False
    if not user_belongs_to_project(user, project):
        return False
    if not user_belongs_to_organization(user, org):
        return False
    scope_org = get_scope_organization(user)
    return bool(scope_org and scope_org == org)


def get_agent_ticket_list_sql(user: str | None = None) -> str:
    """
    List-query fragment for agents.

    - Assigned tickets are always visible.
    - Platform admins in a workspace see all tickets in that org (and routed).
    - Other agents see tickets for their projects, unassigned org tickets, and
      tickets routed to Administration from their org.
    """
    user = user or frappe.session.user
    user_sql = frappe.db.escape(user)
    parts: list[str] = [
        f"JSON_SEARCH(`tabHD Ticket`._assign, 'all', {user_sql}) IS NOT NULL"
    ]

    scope_org = get_scope_organization(user)
    if not scope_org:
        return "(" + " OR ".join(parts) + ")" if parts else "1=0"

    if is_platform_admin(user) and not is_global_administrator(user):
        scope_sql = get_tenant_ticket_scope_sql(user)
        if scope_sql != "1=0":
            parts.append(scope_sql)
        return "(" + " OR ".join(parts) + ")"

    org_esc = frappe.db.escape(scope_org)

    if _ticket_table_has_column(ROUTED_FROM_ORG_FIELD):
        parts.append(f"`tabHD Ticket`.{ROUTED_FROM_ORG_FIELD} = {org_esc}")

    if _ticket_table_has_column("cc_project"):
        parts.append(
            f"(`tabHD Ticket`.cc_organization = {org_esc} "
            f"AND COALESCE(`tabHD Ticket`.cc_project, '') = '')"
        )
        projects = get_user_projects(user, scope_org)
        if projects:
            in_list = ", ".join(frappe.db.escape(p) for p in projects)
            parts.append(
                f"(`tabHD Ticket`.cc_project IN ({in_list}) "
                f"AND `tabHD Ticket`.cc_organization = {org_esc})"
            )
    else:
        scope_sql = get_tenant_ticket_scope_sql(user)
        if scope_sql != "1=0":
            parts.append(scope_sql)

    return "(" + " OR ".join(parts) + ")"


def append_agent_ticket_scope(query: str, user: str | None = None) -> str:
    scope = get_agent_ticket_list_sql(user)
    if scope == "1=0":
        return query
    return f"(({query}) OR ({scope}))"
