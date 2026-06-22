"""Workspace host/subdomain resolution for branded login and session scoping."""

from __future__ import annotations

import frappe
from frappe import _

from helpdesk.tenant.branding import normalize_organization_display_name
from helpdesk.tenant.constants import WORKSPACE_HOST_SUFFIXES
from helpdesk.tenant.membership import user_belongs_to_organization
from helpdesk.tenant.session import (
    get_session_organization,
    is_global_administrator,
    set_active_organization,
)

def parse_workspace_slug_from_host(host: str | None = None) -> str | None:
    if host is None:
        try:
            host = frappe.get_request_header("Host")
        except RuntimeError:
            host = None
    host = (host or "").split(":")[0].strip().lower()
    if not host:
        return None
    for suffix in WORKSPACE_HOST_SUFFIXES:
        token = f".{suffix}"
        if host.endswith(token):
            slug = host[: -len(token)]
            if slug and "." not in slug:
                return slug
    return None


def resolve_workspace_slug() -> str | None:
    """Host subdomain first; ?workspace= slug for local dev without wildcard DNS."""
    try:
        host_slug = parse_workspace_slug_from_host()
    except RuntimeError:
        host_slug = None
    if host_slug:
        return host_slug
    query_slug = (frappe.form_dict.get("workspace") or "").strip().lower()
    return query_slug or None


def get_organization_by_slug(slug: str | None) -> dict | None:
    if not slug:
        return None
    return frappe.db.get_value(
        "CC Organization",
        {"slug": slug, "active": 1},
        ["name", "organization_name", "slug", "logo", "login_accent_color"],
        as_dict=True,
    )


def get_host_workspace_organization() -> dict | None:
    return get_organization_by_slug(resolve_workspace_slug())


def user_has_organization_access(user: str, organization: str) -> bool:
    """Project membership or active org roster row grants access to a workspace host."""
    if user_belongs_to_organization(user, organization):
        return True
    return bool(
        frappe.db.exists(
            "CC Organization Member",
            {"parent": organization, "user": user, "active": 1},
        )
    )


def user_may_access_workspace_host(user: str, organization: str) -> bool:
    if is_global_administrator(user):
        return True
    return user_has_organization_access(user, organization)


def sync_workspace_session_from_host(user: str | None = None) -> str | None:
    """Enter workspace matching the request host when the user is allowed."""
    user = user or frappe.session.user
    if user in ("Guest",):
        return None

    org = get_host_workspace_organization()
    if not org:
        return None

    if not user_may_access_workspace_host(user, org.name):
        frappe.local.flags.workspace_host_mismatch = org.name
        return None

    if get_session_organization(user) != org.name:
        set_active_organization(org.name)
    return org.name


def get_workspace_login_branding() -> dict:
    """Branding payload for login page and boot (guest-safe)."""
    slug = resolve_workspace_slug()
    if not slug:
        return {"scoped": False}

    org = get_organization_by_slug(slug)
    if not org:
        return {"scoped": True, "not_found": True, "slug": slug}

    display_name = normalize_organization_display_name(
        org.organization_name, org.name
    )
    return {
        "scoped": True,
        "not_found": False,
        "slug": org.slug,
        "organization": org.name,
        "organization_name": display_name,
        "logo": org.logo or "",
        "login_accent_color": org.login_accent_color or "",
    }


def validate_ticket_hub_host_access() -> None:
    """Align session workspace with the request host; never hard-block the SPA shell."""
    user = frappe.session.user
    if user in ("Guest",):
        return

    org = get_host_workspace_organization()
    if not org:
        return

    if user_may_access_workspace_host(user, org.name):
        sync_workspace_session_from_host(user)
        return

    # Allow the Vue shell to load; APIs return workspace_host_denied for UI messaging.
    frappe.local.flags.workspace_host_denied = org.name


def resolve_request_workspace(user: str | None = None) -> str | None:
    """Align session workspace with the request host when the user may access it."""
    user = user or frappe.session.user
    if user in ("Guest",):
        return None
    return sync_workspace_session_from_host(user)


def before_request():
    path = (getattr(frappe.request, "path", None) or "") if frappe.request else ""
    user = frappe.session.user
    should_sync = path.startswith("/ticket_hub") or (
        user not in ("Guest",)
        and (path.startswith("/api/method/") or path.startswith("/api/resource/"))
    )
    if not should_sync:
        return
    validate_ticket_hub_host_access()
