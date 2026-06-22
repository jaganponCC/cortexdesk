"""Archive / restore helpers for CC Organization and CC Project."""

from __future__ import annotations

import frappe
from frappe import _

from helpdesk.tenant.session import (
    clear_stale_workspace,
    get_session_organization,
    is_global_administrator,
    set_active_organization,
)
from helpdesk.tenant.membership import is_platform_admin, user_can_manage_projects


def visible_org_filters(extra: dict | None = None) -> dict:
    filters = {"active": 1, "archived": 0}
    if extra:
        filters.update(extra)
    return filters


def visible_project_filters(extra: dict | None = None) -> dict:
    filters = {"archived": 0}
    if extra:
        filters.update(extra)
    return filters


def _require_global_org_admin(user: str | None = None) -> None:
    user = user or frappe.session.user
    if not (is_global_administrator(user) or is_platform_admin(user)):
        frappe.throw(_("Not permitted"), frappe.PermissionError)


def _ensure_unique_org_identity(
    organization_name: str, slug: str, *, exclude_name: str | None = None
) -> None:
    organization_name = (organization_name or "").strip()
    slug = (slug or "").strip().lower()
    for field, label, value in (
        ("organization_name", _("name"), organization_name),
        ("slug", _("slug"), slug),
    ):
        row = frappe.db.get_value(
            "CC Organization",
            {field: value},
            ["name", "archived"],
            as_dict=True,
        )
        if not row or row.name == exclude_name:
            continue
        if row.archived:
            frappe.throw(
                _(
                    "An archived organisation already uses this {0}. Restore it from Archive or choose a different {0}."
                ).format(label),
                frappe.DuplicateEntryError,
            )
        frappe.throw(
            _("An organisation with this {0} already exists.").format(label),
            frappe.DuplicateEntryError,
        )


def _clear_workspace_if_current(organization: str) -> None:
    user = frappe.session.user
    if get_session_organization(user) == organization:
        set_active_organization(None)
    clear_stale_workspace(user)


def _archive_projects_for_org(organization: str) -> None:
    for project in frappe.get_all(
        "CC Project",
        filters={"cc_organization": organization, "archived": 0},
        pluck="name",
    ):
        _set_project_archived(project, archived=True)


def _restore_projects_for_org(organization: str) -> None:
    for project in frappe.get_all(
        "CC Project",
        filters={"cc_organization": organization, "archived": 1},
        pluck="name",
    ):
        _set_project_archived(project, archived=False)


def _set_project_archived(project: str, *, archived: bool) -> None:
    doc = frappe.get_doc("CC Project", project)
    doc.archived = 1 if archived else 0
    doc.active = 0 if archived else 1
    doc.save(ignore_permissions=True)


def archive_organization(organization: str) -> dict:
    _require_global_org_admin()
    doc = frappe.get_doc("CC Organization", organization)
    if doc.archived:
        return {"name": doc.name, "archived": 1}
    doc.archived = 1
    doc.active = 0
    doc.save(ignore_permissions=True)
    _archive_projects_for_org(organization)
    _clear_workspace_if_current(organization)
    frappe.db.commit()
    return {"name": doc.name, "archived": 1}


def restore_organization(organization: str) -> dict:
    _require_global_org_admin()
    doc = frappe.get_doc("CC Organization", organization)
    if not doc.archived:
        return {"name": doc.name, "archived": 0, "active": doc.active}
    doc.archived = 0
    doc.active = 1
    doc.save(ignore_permissions=True)
    _restore_projects_for_org(organization)
    frappe.db.commit()
    return {"name": doc.name, "archived": 0, "active": 1}


def permanently_delete_organization(organization: str) -> dict:
    _require_global_org_admin()
    if frappe.db.exists("HD Ticket", {"cc_organization": organization}):
        frappe.throw(
            _("This organisation has tickets. Archive it instead of deleting permanently."),
            frappe.ValidationError,
        )
    for project in frappe.get_all(
        "CC Project", filters={"cc_organization": organization}, pluck="name"
    ):
        if frappe.db.exists("HD Ticket", {"cc_project": project}):
            frappe.throw(
                _("This organisation has project tickets. Archive it instead."),
                frappe.ValidationError,
            )
    _clear_workspace_if_current(organization)
    for project in frappe.get_all(
        "CC Project", filters={"cc_organization": organization}, pluck="name"
    ):
        frappe.delete_doc("CC Project", project, ignore_permissions=True)
    frappe.delete_doc("CC Organization", organization, ignore_permissions=True)
    frappe.db.commit()
    return {"deleted": organization}


def archive_project(project: str) -> dict:
    doc = frappe.get_doc("CC Project", project)
    if not user_can_manage_projects(frappe.session.user, doc.cc_organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    if doc.archived:
        return {"name": doc.name, "archived": 1}
    _set_project_archived(project, archived=True)
    frappe.db.commit()
    return {"name": doc.name, "archived": 1}


def restore_project(project: str) -> dict:
    doc = frappe.get_doc("CC Project", project)
    if not user_can_manage_projects(frappe.session.user, doc.cc_organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    org = frappe.db.get_value("CC Organization", doc.cc_organization, ["archived"], as_dict=True)
    if org and org.archived:
        frappe.throw(_("Restore the organisation before restoring this project."))
    _set_project_archived(project, archived=False)
    frappe.db.commit()
    return {"name": doc.name, "archived": 0, "active": 1}


def permanently_delete_project(project: str) -> dict:
    doc = frappe.get_doc("CC Project", project)
    if not user_can_manage_projects(frappe.session.user, doc.cc_organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    if frappe.db.exists("HD Ticket", {"cc_project": project}):
        frappe.throw(
            _("This project has tickets. Archive or deactivate it instead of deleting permanently."),
            frappe.ValidationError,
        )
    frappe.delete_doc("CC Project", project, ignore_permissions=True)
    frappe.db.commit()
    return {"deleted": project}


def list_archived_organizations() -> list[dict]:
    _require_global_org_admin()
    return frappe.get_all(
        "CC Organization",
        filters={"archived": 1},
        fields=["name", "organization_name", "slug", "modified"],
        order_by="modified desc",
        limit=200,
    )


def list_archived_projects(organization: str | None = None) -> list[dict]:
    user = frappe.session.user
    filters: dict = {"archived": 1}
    if organization:
        if not (
            is_global_administrator(user)
            or is_platform_admin(user)
            or user_can_manage_projects(user, organization)
        ):
            frappe.throw(_("Not permitted"), frappe.PermissionError)
        filters["cc_organization"] = organization
    elif not (is_global_administrator(user) or is_platform_admin(user)):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return frappe.get_all(
        "CC Project",
        filters=filters,
        fields=["name", "project_name", "cc_organization", "modified"],
        order_by="modified desc",
        limit=200,
    )
