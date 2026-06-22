from __future__ import annotations

import frappe

from helpdesk.tenant.constants import SESSION_ORG_KEY
from helpdesk.tenant.membership import get_user_member_organizations

_column_checked = False
_has_default_org_column = False


def _session_data() -> dict:
    """Session payload may be None during early on_login hooks."""
    data = getattr(frappe.session, "data", None)
    if data is None:
        data = {}
        frappe.session.data = data
    return data


def user_default_org_column_exists() -> bool:
    """True when the CC tenancy migration has added User.cc_default_organization."""
    global _column_checked, _has_default_org_column
    if not _column_checked:
        _has_default_org_column = frappe.db.has_column(
            "User", "cc_default_organization"
        )
        _column_checked = True
    return _has_default_org_column


def ticket_tenancy_ready() -> bool:
    """True when CC tenancy migrations have added HD Ticket.cc_organization."""
    return frappe.db.has_column("HD Ticket", "cc_organization")


def get_user_default_organization(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    if not user_default_org_column_exists():
        return None
    return frappe.db.get_value("User", user, "cc_default_organization")


def set_user_default_organization(
    user: str, organization_id: str | None
) -> None:
    if not user_default_org_column_exists():
        return
    frappe.db.set_value("User", user, "cc_default_organization", organization_id)


def organization_is_active(organization_id: str | None) -> bool:
    return bool(
        organization_id
        and frappe.db.exists(
            "CC Organization",
            {"name": organization_id, "active": 1, "archived": 0},
        )
    )


def clear_stale_workspace(user: str | None = None) -> None:
    """Drop session/default workspace when the org was deleted or deactivated."""
    user = user or frappe.session.user
    session_data = _session_data()
    session_org = session_data.get(SESSION_ORG_KEY)
    if session_org and not organization_is_active(session_org):
        session_data[SESSION_ORG_KEY] = None
        frappe.session.update()
    persisted = get_user_default_organization(user)
    if persisted and not organization_is_active(persisted):
        set_user_default_organization(user, None)


def set_active_organization(organization_id: str | None) -> None:
    if organization_id and not organization_is_active(organization_id):
        frappe.throw("Invalid or inactive organisation", frappe.ValidationError)
    user = frappe.session.user
    _session_data()[SESSION_ORG_KEY] = organization_id
    set_user_default_organization(user, organization_id)
    frappe.session.update()


def get_session_organization(user: str | None = None) -> str | None:
    """Active workspace: session first, then persisted User.cc_default_organization."""
    user = user or frappe.session.user
    clear_stale_workspace(user)
    active = _session_data().get(SESSION_ORG_KEY)
    if active:
        return active
    persisted = get_user_default_organization(user)
    if persisted and organization_is_active(persisted):
        return persisted
    return None


def sync_session_organization_from_user(user: str | None = None) -> str | None:
    """Copy persisted workspace into session when session is empty."""
    user = user or frappe.session.user
    clear_stale_workspace(user)
    session_data = _session_data()
    active = session_data.get(SESSION_ORG_KEY)
    if active:
        return active
    persisted = get_user_default_organization(user)
    if persisted and organization_is_active(persisted):
        session_data[SESSION_ORG_KEY] = persisted
        frappe.session.update()
        return persisted
    return None


def get_active_organization(user: str | None = None) -> str | None:
    """Resolved org for ticket creation defaults (session → single membership → user default)."""
    user = user or frappe.session.user
    active = get_session_organization(user)
    if active:
        return active
    memberships = get_user_member_organizations(user)
    if len(memberships) == 1:
        return memberships[0]
    return get_user_default_organization(user)


def is_in_workspace(user: str | None = None) -> bool:
    """True when the user has a resolved organisation workspace (session, default, or sole membership)."""
    return bool(get_active_organization(user))


def is_global_administrator(user: str | None = None) -> bool:
    return (user or frappe.session.user) == "Administrator"


def ensure_global_administrator_workspace(user: str | None = None) -> str | None:
    """
    Enter the Cortexcraft workspace for Frappe Administrator when none is active.
    Avoids desk deadlock (empty lists, Members permission denied) on fresh sites.
    """
    user = user or frappe.session.user
    if not is_global_administrator(user):
        return None
    clear_stale_workspace(user)
    existing = get_session_organization(user)
    if existing:
        return existing

    from helpdesk.tenant.organizations import resolve_cortexcraft_organization

    cortexcraft = resolve_cortexcraft_organization()
    if not cortexcraft:
        return None

    set_active_organization(cortexcraft)
    return cortexcraft


def ensure_agent_workspace(user: str | None = None) -> str | None:
    """Restore workspace session so ticket lists are not empty after login."""
    user = user or frappe.session.user
    if user in ("Guest",):
        return None

    clear_stale_workspace(user)

    from helpdesk.tenant.host import (
        get_host_workspace_organization,
        user_may_access_workspace_host,
    )

    host_org = get_host_workspace_organization()
    if host_org and user_may_access_workspace_host(user, host_org.name):
        if get_session_organization(user) != host_org.name:
            set_active_organization(host_org.name)
        return host_org.name

    existing = get_session_organization(user)
    if existing:
        return existing

    admin_org = ensure_global_administrator_workspace(user)
    if admin_org:
        return admin_org

    default = get_user_default_organization(user)
    memberships = get_user_member_organizations(user)
    if default and default in memberships:
        set_active_organization(default)
        return default

    if len(memberships) == 1:
        set_active_organization(memberships[0])
        return memberships[0]

    return None
