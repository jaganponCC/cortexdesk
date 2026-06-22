from __future__ import annotations

import frappe

from helpdesk.tenant.organizations import resolve_cortexcraft_organization
from helpdesk.tenant.permissions import ROUTED_FROM_ORG_FIELD, get_scope_organization
from helpdesk.tenant.session import (
    get_session_organization,
    is_global_administrator,
    ticket_tenancy_ready,
)

TICKET_ORG_FIELD = "cc_organization"


def get_ticket_list_org_filters(user: str | None = None) -> list:
    """Org filter clauses for Contact lists and legacy callers (single org equality)."""
    user = user or frappe.session.user

    if not ticket_tenancy_ready():
        return [[TICKET_ORG_FIELD, "in", []]]

    if is_global_administrator(user):
        cortexcraft_org = resolve_cortexcraft_organization()
        if not cortexcraft_org:
            return [[TICKET_ORG_FIELD, "in", []]]
        return [[TICKET_ORG_FIELD, "=", cortexcraft_org]]

    scope = get_scope_organization(user)
    if not scope:
        return [[TICKET_ORG_FIELD, "in", []]]
    return [[TICKET_ORG_FIELD, "=", scope]]


def _dict_to_filter_list(filters: dict) -> list:
    filter_list: list = []
    for key, val in filters.items():
        if isinstance(val, (list, tuple)) and len(val) == 2:
            filter_list.append([key, val[0], val[1]])
        else:
            filter_list.append([key, "=", val])
    return filter_list


def _apply_org_clause_to_dict(filters: dict, clause: list) -> list:
    filters = dict(filters)
    filters.pop(TICKET_ORG_FIELD, None)
    filters.pop(ROUTED_FROM_ORG_FIELD, None)
    filter_list = _dict_to_filter_list(filters)
    filter_list.extend(clause)
    return filter_list


def get_scoped_organization(user: str | None = None) -> str | None:
    """Active organisation for analytics; None when scope is empty."""
    user = user or frappe.session.user
    clauses = get_ticket_list_org_filters(user)
    _, op, val = clauses[0]
    if op == "in":
        return None
    return val


def get_dashboard_organization(user: str | None = None) -> str | None:
    """
    Organisation for dashboard metrics.
    Host subdomain wins for multi-org users; then session workspace for Administrator;
    otherwise get_active_organization.
    """
    from helpdesk.tenant.host import get_host_workspace_organization, user_may_access_workspace_host
    from helpdesk.tenant.session import (
        get_active_organization,
        get_session_organization,
        sync_session_organization_from_user,
    )

    user = user or frappe.session.user
    sync_session_organization_from_user(user)

    host_org = get_host_workspace_organization()
    if host_org and user_may_access_workspace_host(user, host_org.name):
        return host_org.name

    if is_global_administrator(user):
        return get_session_organization(user)
    return get_active_organization(user)


def merge_ticket_list_filters(filters, user: str | None = None, *, for_doctype: str | None = None):
    """
    Apply tenant scope on top of user/view filters (cannot be removed client-side).

    HD Ticket org scope (including routed-to-admin visibility) is enforced by
    ``permission_query`` on HD Ticket — do not add OR filters here; Frappe list
    filters do not support our routed-from OR clause reliably.
    """
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)

    if for_doctype == "HD Ticket":
        if isinstance(filters, dict):
            filters = dict(filters)
            filters.pop(TICKET_ORG_FIELD, None)
            filters.pop(ROUTED_FROM_ORG_FIELD, None)
        else:
            filters = list(filters or [])
            filters = [
                f
                for f in filters
                if not (
                    isinstance(f, dict)
                    and f.get("fieldname") in (TICKET_ORG_FIELD, ROUTED_FROM_ORG_FIELD)
                    or (
                        isinstance(f, (list, tuple))
                        and len(f) > 0
                        and f[0] in (TICKET_ORG_FIELD, ROUTED_FROM_ORG_FIELD)
                    )
                )
            ]
        return filters

    tenant_clauses = get_ticket_list_org_filters(user)

    if isinstance(filters, dict):
        return _apply_org_clause_to_dict(filters, tenant_clauses)

    filters = list(filters or [])
    filters = [
        f
        for f in filters
        if not (
            isinstance(f, dict)
            and f.get("fieldname") in (TICKET_ORG_FIELD, ROUTED_FROM_ORG_FIELD)
            or (
                isinstance(f, (list, tuple))
                and len(f) > 0
                and f[0] in (TICKET_ORG_FIELD, ROUTED_FROM_ORG_FIELD)
            )
        )
    ]
    filters.extend(tenant_clauses)
    return filters
