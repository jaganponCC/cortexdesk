"""Logged-in user profile and password APIs for TicketFlow."""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils.password import check_password, update_password

from helpdesk.tenant.user_profile_fields import (
    GENDER_OPTIONS,
    apply_user_profile_fields,
    list_language_options,
    user_profile_dict,
)


@frappe.whitelist()
def get_user_profile() -> dict:
    user = frappe.session.user
    if user in ("Guest",):
        frappe.throw(_("Not signed in"), frappe.PermissionError)
    profile = user_profile_dict(user)
    profile["gender_options"] = list(GENDER_OPTIONS)
    profile["language_options"] = list_language_options()
    return profile


@frappe.whitelist()
def get_profile_form_options() -> dict:
    if frappe.session.user in ("Guest",):
        frappe.throw(_("Not signed in"), frappe.PermissionError)
    return {
        "gender_options": list(GENDER_OPTIONS),
        "language_options": list_language_options(),
    }


@frappe.whitelist()
def update_user_profile(profile: dict | str | None = None) -> dict:
    user = frappe.session.user
    if user in ("Guest",):
        frappe.throw(_("Not signed in"), frappe.PermissionError)
    data = frappe.parse_json(profile) if isinstance(profile, str) else (profile or {})
    doc = frappe.get_doc("User", user)
    apply_user_profile_fields(doc, data)
    doc.save(ignore_permissions=True)
    return get_user_profile()


@frappe.whitelist()
def change_password(
    old_password: str,
    new_password: str,
    logout_all_sessions: int = 0,
) -> dict:
    user = frappe.session.user
    if user in ("Guest",):
        frappe.throw(_("Not signed in"), frappe.PermissionError)
    old_password = (old_password or "").strip()
    new_password = (new_password or "").strip()
    if not old_password or not new_password:
        frappe.throw(_("Current and new password are required"))
    if len(new_password) < 4:
        frappe.throw(_("New password must be at least 4 characters"))
    if not check_password(user, old_password):
        frappe.throw(_("Current password is incorrect"))
    update_password(
        user,
        new_password,
        logout_all_sessions=int(logout_all_sessions or 0),
    )
    return {"ok": True}
