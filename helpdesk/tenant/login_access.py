from __future__ import annotations

import frappe
from frappe import _

from helpdesk.tenant.membership import get_user_projects

LOGIN_EXEMPT_ROLES = frozenset(
    {"System Manager", "Agent Manager", "HD Platform Admin", "HD Super Admin"}
)


def is_login_exempt(user: str) -> bool:
    if user in ("Guest", "Administrator"):
        return True
    return bool(set(frappe.get_roles(user)) & LOGIN_EXEMPT_ROLES)


def should_allow_helpdesk_login(user: str) -> bool:
    """Tenancy members need at least one active project membership to sign in."""
    if is_login_exempt(user):
        return True
    return bool(get_user_projects(user))


def revoke_user_sessions(user: str) -> None:
    if user in ("Guest", "Administrator"):
        return
    from frappe.sessions import clear_sessions

    clear_sessions(user=user)


def sync_user_login_access(user: str) -> None:
    """Set User.enabled from active CC project membership; end sessions when disabled."""
    if is_login_exempt(user):
        if not frappe.db.get_value("User", user, "enabled"):
            frappe.db.set_value("User", user, "enabled", 1, update_modified=False)
        return
    allowed = should_allow_helpdesk_login(user)
    enabled = bool(frappe.db.get_value("User", user, "enabled"))
    if enabled != allowed:
        frappe.db.set_value("User", user, "enabled", 1 if allowed else 0, update_modified=False)
    if not allowed:
        revoke_user_sessions(user)


def validate_login_access(login_manager) -> None:
    """Reject login when the user has no active organisation/project access."""
    user = login_manager.user
    if should_allow_helpdesk_login(user):
        return
    sync_user_login_access(user)
    login_manager.logout()
    frappe.throw(
        _("Your account is disabled or has no active organisation access."),
        frappe.AuthenticationError,
    )
