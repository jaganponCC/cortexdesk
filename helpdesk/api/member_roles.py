"""Org-scoped member roles for TicketFlow settings."""

from __future__ import annotations

import frappe
from frappe import _

from helpdesk.api.ticket_settings_permissions import (
    assert_org_scoped_metadata_doc,
    bypass_document_permissions,
    require_org_ticket_settings_admin,
)
from helpdesk.tenant.db_schema import physical_column_exists
from helpdesk.tenant.list_filters import get_dashboard_organization
from helpdesk.tenant.member_roles import TIER_LABELS
from helpdesk.tenant.session import get_active_organization
from helpdesk.utils import agent_only


def _workspace_org(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    return get_active_organization(user) or get_dashboard_organization()


@frappe.whitelist()
@agent_only
def list_member_roles_for_settings() -> list[dict]:
    org = _workspace_org()
    if not org:
        return []
    fields = [
        "name",
        "role_name",
        "permission_tier",
        "sort_order",
        "is_system",
        "active",
        "cc_organization",
    ]
    return frappe.get_all(
        "CC Member Role",
        filters={"cc_organization": org},
        fields=fields,
        order_by="sort_order asc, role_name asc",
        ignore_permissions=False,
    )


@frappe.whitelist()
@agent_only
def get_scoped_member_roles(organization: str | None = None) -> list[dict]:
    org = organization or _workspace_org()
    if not org:
        return []
    return frappe.get_all(
        "CC Member Role",
        filters={"cc_organization": org, "active": 1},
        fields=["name", "role_name", "permission_tier", "sort_order", "is_system"],
        order_by="sort_order asc, role_name asc",
    )


@frappe.whitelist()
@agent_only
def create_scoped_member_role(doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    org = _workspace_org()
    if not org:
        frappe.throw(_("Enter a workspace before creating roles."), frappe.ValidationError)
    role_name = (data.get("role_name") or "").strip()
    if not role_name:
        frappe.throw(_("Role name is required"), frappe.ValidationError)
    permission_tier = data.get("permission_tier") or "Customer"
    if permission_tier not in ("Agent", "Developer", "Customer"):
        frappe.throw(_("Invalid permission tier"), frappe.ValidationError)
    payload = {
        "doctype": "CC Member Role",
        "role_name": role_name,
        "permission_tier": permission_tier,
        "cc_organization": org,
        "sort_order": data.get("sort_order") or 0,
        "active": 1 if data.get("active", 1) else 0,
        "is_system": 0,
    }
    return frappe.get_doc(payload).insert(ignore_permissions=True).as_dict()


@frappe.whitelist()
@agent_only
def update_member_role(name: str, doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    role_doc = frappe.get_doc("CC Member Role", name)
    assert_org_scoped_metadata_doc(role_doc)

    role_name = (data.get("role_name") or role_doc.role_name or "").strip()
    if not role_name:
        frappe.throw(_("Role name is required"), frappe.ValidationError)

    permission_tier = data.get("permission_tier") or role_doc.permission_tier
    if permission_tier not in ("Agent", "Developer", "Customer"):
        frappe.throw(_("Invalid permission tier"), frappe.ValidationError)

    if role_name != role_doc.role_name and not role_doc.is_system:
        new_name = f"{role_doc.cc_organization}-{frappe.scrub(role_name).replace('_', '-')}"
        if new_name != role_doc.name and frappe.db.exists("CC Member Role", new_name):
            frappe.throw(
                _("A role named {0} already exists.").format(frappe.bold(role_name)),
                frappe.ValidationError,
            )
        if new_name != role_doc.name:
            with bypass_document_permissions():
                frappe.rename_doc("CC Member Role", role_doc.name, new_name, merge=False)
            role_doc = frappe.get_doc("CC Member Role", new_name)

    role_doc.role_name = role_name
    if not role_doc.is_system:
        role_doc.permission_tier = permission_tier
    role_doc.sort_order = data.get("sort_order", role_doc.sort_order)
    role_doc.active = 1 if data.get("active", role_doc.active) else 0
    role_doc.save(ignore_permissions=True)
    return role_doc.as_dict()


@frappe.whitelist()
@agent_only
def delete_member_role(name: str):
    require_org_ticket_settings_admin()
    role_doc = frappe.get_doc("CC Member Role", name)
    assert_org_scoped_metadata_doc(role_doc)
    if role_doc.is_system:
        frappe.throw(_("System roles cannot be deleted."))
    in_use = frappe.db.count(
        "CC Organization Member",
        {"cc_member_role": name},
    )
    if physical_column_exists("CC Project Member", "cc_member_role"):
        in_use += frappe.db.count("CC Project Member", {"cc_member_role": name})
    if in_use:
        frappe.throw(
            _("This role is assigned to {0} member(s) and cannot be deleted.").format(in_use),
            frappe.ValidationError,
        )
    role_doc.delete(ignore_permissions=True)
    return {"deleted": name}


@frappe.whitelist()
@agent_only
def tier_labels() -> dict[str, str]:
    return TIER_LABELS
