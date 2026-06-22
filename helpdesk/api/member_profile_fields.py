"""API for org-scoped member profile field definitions."""

from __future__ import annotations

import re

import frappe
from frappe import _

from helpdesk.api.ticket_settings_permissions import require_org_ticket_settings_admin
from helpdesk.tenant.member_profile import list_profile_field_defs
from helpdesk.tenant.session import get_active_organization
from helpdesk.utils import agent_only

_FIELDNAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _workspace_org() -> str | None:
    return get_active_organization(frappe.session.user)


@frappe.whitelist()
@agent_only
def list_member_profile_fields_for_settings() -> list[dict]:
    require_org_ticket_settings_admin()
    org = _workspace_org()
    if not org:
        frappe.throw(_("Select a workspace organisation first."), frappe.ValidationError)
    return list_profile_field_defs(org, enabled_only=False)


@frappe.whitelist()
@agent_only
def list_member_profile_fields(organization: str | None = None) -> list[dict]:
    org = organization or _workspace_org()
    if not org:
        return []
    return list_profile_field_defs(org)


@frappe.whitelist()
@agent_only
def create_member_profile_field(doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    org = _workspace_org()
    if not org:
        frappe.throw(_("Select a workspace organisation first."), frappe.ValidationError)
    fieldname = (data.get("fieldname") or "").strip().lower()
    if not _FIELDNAME_RE.match(fieldname):
        frappe.throw(_("Fieldname must be lowercase letters, numbers, and underscores."))
    data.update(
        {
            "doctype": "CC Member Profile Field",
            "cc_organization": org,
            "fieldname": fieldname,
        }
    )
    return frappe.get_doc(data).insert(ignore_permissions=True).as_dict()


@frappe.whitelist()
@agent_only
def update_member_profile_field(name: str, doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    existing = frappe.get_doc("CC Member Profile Field", name)
    org = _workspace_org()
    if existing.cc_organization != org:
        frappe.throw(_("Not permitted for this organisation."), frappe.PermissionError)
    existing.update(data)
    existing.save(ignore_permissions=True)
    return existing.as_dict()


@frappe.whitelist()
@agent_only
def delete_member_profile_field(name: str):
    require_org_ticket_settings_admin()
    existing = frappe.get_doc("CC Member Profile Field", name)
    org = _workspace_org()
    if existing.cc_organization != org:
        frappe.throw(_("Not permitted for this organisation."), frappe.PermissionError)
    existing.delete(ignore_permissions=True)
    return {"ok": True}
