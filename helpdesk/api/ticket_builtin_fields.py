"""Org-scoped built-in ticket fields (GitLab-style issue attributes)."""

from __future__ import annotations

import json

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

from helpdesk.tenant.db_schema import physical_column_exists
from helpdesk.tenant.list_filters import get_dashboard_organization
from helpdesk.tenant.session import get_active_organization
from helpdesk.utils import agent_only
from helpdesk.api.ticket_settings_permissions import (
    assert_org_scoped_metadata_doc,
    require_org_ticket_settings_admin,
)

BUILTIN_FIELD_CATALOG: dict[str, dict] = {
    "start_date": {"label": "Start date", "fieldtype": "Date"},
    "due_date": {"label": "Due date", "fieldtype": "Date"},
    "time_estimate": {"label": "Time estimate (hours)", "fieldtype": "Float"},
    "weight": {"label": "Weight", "fieldtype": "Int"},
    "milestone": {"label": "Milestone", "fieldtype": "Data"},
    "parent_ticket": {"label": "Parent ticket", "fieldtype": "Link"},
    "health_status": {
        "label": "Health status",
        "fieldtype": "Select",
        "default_options": "On Track\nNeeds Attention\nAt Risk",
    },
    "is_confidential": {"label": "Confidential", "fieldtype": "Check"},
    "assignee": {"label": "Assignee", "fieldtype": "Assignee"},
    "watchers": {"label": "Watchers", "fieldtype": "Watchers"},
    "agent_group": {"label": "Team", "fieldtype": "Link"},
}

DEFAULT_ORG_BUILTIN_FIELDS = [
    {
        "fieldname": "start_date",
        "label": "Start date",
        "show_on_create": 1,
        "show_on_detail": 1,
        "idx": 10,
    },
    {
        "fieldname": "due_date",
        "label": "Due date",
        "show_on_create": 1,
        "show_on_detail": 1,
        "idx": 20,
    },
    {
        "fieldname": "time_estimate",
        "label": "Time estimate (hours)",
        "show_on_create": 1,
        "show_on_detail": 1,
        "idx": 30,
    },
    {
        "fieldname": "weight",
        "label": "Weight",
        "show_on_create": 0,
        "show_on_detail": 1,
        "idx": 40,
    },
    {
        "fieldname": "milestone",
        "label": "Milestone",
        "show_on_create": 1,
        "show_on_detail": 1,
        "idx": 50,
    },
    {
        "fieldname": "parent_ticket",
        "label": "Parent ticket",
        "show_on_create": 0,
        "show_on_detail": 1,
        "idx": 60,
    },
    {
        "fieldname": "health_status",
        "label": "Health status",
        "show_on_create": 0,
        "show_on_detail": 1,
        "options": "On Track\nNeeds Attention\nAt Risk",
        "idx": 70,
    },
    {
        "fieldname": "is_confidential",
        "label": "Confidential",
        "show_on_create": 0,
        "show_on_detail": 1,
        "idx": 80,
    },
    {
        "fieldname": "assignee",
        "label": "Assignee",
        "show_on_create": 1,
        "show_on_detail": 1,
        "idx": 90,
    },
    {
        "fieldname": "watchers",
        "label": "Watchers",
        "show_on_create": 1,
        "show_on_detail": 1,
        "idx": 100,
    },
    {
        "fieldname": "agent_group",
        "label": "Team",
        "show_on_create": 0,
        "show_on_detail": 1,
        "idx": 110,
    },
]

NATIVE_TICKET_COLUMNS = frozenset(
    {
        "start_date",
        "due_date",
        "time_estimate",
        "weight",
        "milestone",
        "parent_ticket",
        "health_status",
        "is_confidential",
        "agent_group",
    }
)


def _workspace_org(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    return get_active_organization(user) or get_dashboard_organization(user)


def _parse_options(options: str | None) -> list[str]:
    return [line.strip() for line in (options or "").split("\n") if line.strip()]


def _field_to_schema(row: dict) -> dict:
    catalog = BUILTIN_FIELD_CATALOG.get(row.get("fieldname") or "", {})
    options = _parse_options(row.get("options"))
    if not options and catalog.get("default_options"):
        options = _parse_options(catalog["default_options"])
    return {
        "name": row.get("name"),
        "fieldname": row.get("fieldname"),
        "label": row.get("label") or catalog.get("label") or row.get("fieldname"),
        "fieldtype": catalog.get("fieldtype") or "Data",
        "options": options,
        "mandatory": bool(row.get("mandatory")),
        "show_on_create": bool(row.get("show_on_create")),
        "show_on_detail": bool(row.get("show_on_detail")),
        "show_in_list": bool(row.get("show_in_list")),
        "idx": row.get("idx") or 0,
        "enabled": bool(row.get("enabled", 1)),
    }


def ensure_org_builtin_fields(org: str) -> None:
    if not org or not frappe.db.exists("DocType", "CC Ticket Builtin Field"):
        return
    existing = set(
        frappe.get_all(
            "CC Ticket Builtin Field",
            filters={"cc_organization": org},
            pluck="fieldname",
        )
    )
    for row in DEFAULT_ORG_BUILTIN_FIELDS:
        if row["fieldname"] in existing:
            continue
        doc = frappe.get_doc(
            {
                "doctype": "CC Ticket Builtin Field",
                "cc_organization": org,
                "enabled": 1,
                **row,
            }
        )
        doc.insert(ignore_permissions=True)


def _get_org_for_schema(
    organization: str | None = None, ticket_id: str | None = None
) -> str | None:
    if ticket_id:
        return frappe.db.get_value("HD Ticket", ticket_id, "cc_organization")
    return organization or _workspace_org()


def _fetch_schema_rows(org: str | None, *, surface: str | None = None) -> list[dict]:
    if not org or not frappe.db.exists("DocType", "CC Ticket Builtin Field"):
        return []
    ensure_org_builtin_fields(org)
    filters: dict = {"cc_organization": org, "enabled": 1}
    rows = frappe.get_all(
        "CC Ticket Builtin Field",
        filters=filters,
        fields=[
            "name",
            "fieldname",
            "label",
            "options",
            "mandatory",
            "show_on_create",
            "show_on_detail",
            "show_in_list",
            "idx",
            "enabled",
        ],
        order_by="idx asc, label asc",
        ignore_permissions=False,
    )
    schema = [_field_to_schema(row) for row in rows]
    if surface == "create":
        schema = [row for row in schema if row["show_on_create"]]
    elif surface == "detail":
        schema = [row for row in schema if row["show_on_detail"]]
    elif surface == "list":
        schema = [row for row in schema if row["show_in_list"]]
    return schema


def get_ticket_builtin_schema(
    organization: str | None = None,
    ticket_id: str | None = None,
    surface: str | None = None,
) -> list[dict]:
    org = _get_org_for_schema(organization, ticket_id)
    return _fetch_schema_rows(org, surface=surface)


def validate_ticket_builtin_values(ticket, *, is_create: bool = False) -> None:
    org = ticket.get("cc_organization")
    if not org:
        return
    surface = "create" if ticket.is_new() or is_create else "detail"
    schema = _fetch_schema_rows(org, surface=surface)
    if not schema:
        return

    for meta in schema:
        fieldname = meta["fieldname"]
        if fieldname in ("assignee", "watchers"):
            continue
        if fieldname not in NATIVE_TICKET_COLUMNS:
            continue
        if not physical_column_exists("HD Ticket", fieldname):
            continue

        value = ticket.get(fieldname)
        if meta["fieldtype"] == "Check":
            if meta["mandatory"] and not cint(value):
                frappe.throw(_("{0} is required.").format(meta["label"]))
            continue

        if meta["fieldtype"] == "Select" and meta["options"] and value:
            if value not in meta["options"]:
                frappe.throw(
                    _("Invalid option for {0}: {1}").format(meta["label"], value),
                    frappe.ValidationError,
                )

        if meta["mandatory"] and (value is None or value == ""):
            frappe.throw(_("{0} is required.").format(meta["label"]))

        if fieldname == "parent_ticket" and value:
            if value == ticket.name:
                frappe.throw(_("Ticket cannot be its own parent"))
            if not frappe.db.exists("HD Ticket", value):
                frappe.throw(_("Parent ticket not found"))

    if ticket.is_new():
        ticket._validate_builtin_assignee = getattr(ticket, "_assign_on_create", None)
        ticket._validate_builtin_watchers = getattr(ticket, "_watchers_on_create", None)


def apply_create_side_effects(ticket_name: str, assign_to_user: str | None, watchers) -> None:
    if assign_to_user:
        from helpdesk.tenant.organizations import user_may_be_assigned_to_ticket

        ticket = frappe.get_doc("HD Ticket", ticket_name)
        if user_may_be_assigned_to_ticket(ticket, assign_to_user):
            ticket.set_single_assignee(assign_to_user)

    if watchers and physical_column_exists("HD Ticket", "notification_watchers"):
        if isinstance(watchers, str):
            watchers = frappe.parse_json(watchers)
        if isinstance(watchers, list) and watchers:
            frappe.db.set_value(
                "HD Ticket",
                ticket_name,
                "notification_watchers",
                json.dumps(sorted(set(str(w) for w in watchers if w))),
                update_modified=False,
            )


def coerce_builtin_value(fieldname: str, value):
    if value is None or value == "":
        return None
    if fieldname in ("due_date", "start_date"):
        return getdate(value)
    if fieldname == "time_estimate":
        return flt(value)
    if fieldname == "weight":
        return cint(value)
    if fieldname == "is_confidential":
        return cint(value)
    return value


@frappe.whitelist()
@agent_only
def get_scoped_ticket_builtin_fields(
    organization: str | None = None,
    ticket_id: str | None = None,
    surface: str | None = None,
):
    return get_ticket_builtin_schema(organization, ticket_id, surface=surface or None)


@frappe.whitelist()
@agent_only
def list_ticket_builtin_fields_for_settings():
    org = _workspace_org()
    if not org:
        return []
    ensure_org_builtin_fields(org)
    rows = frappe.get_all(
        "CC Ticket Builtin Field",
        filters={"cc_organization": org},
        fields=[
            "name",
            "fieldname",
            "label",
            "options",
            "mandatory",
            "show_on_create",
            "show_on_detail",
            "show_in_list",
            "idx",
            "enabled",
        ],
        order_by="idx asc, label asc",
    )
    configured = {row.fieldname for row in rows}
    available = [
        {"fieldname": key, "label": meta["label"], "fieldtype": meta["fieldtype"]}
        for key, meta in BUILTIN_FIELD_CATALOG.items()
        if key not in configured
    ]
    return {
        "rows": [_field_to_schema(row) for row in rows],
        "available": available,
        "catalog": BUILTIN_FIELD_CATALOG,
    }


@frappe.whitelist()
@agent_only
def create_scoped_ticket_builtin_field(
    fieldname: str,
    label: str | None = None,
    options: str | None = None,
    mandatory: int = 0,
    show_on_create: int = 0,
    show_on_detail: int = 1,
    show_in_list: int = 0,
    enabled: int = 1,
    idx: int = 0,
):
    require_org_ticket_settings_admin()
    org = _workspace_org()
    if not org:
        frappe.throw(_("Select a workspace organization first"))
    fieldname = (fieldname or "").strip()
    if fieldname not in BUILTIN_FIELD_CATALOG:
        frappe.throw(_("Unknown built-in field"))
    catalog = BUILTIN_FIELD_CATALOG[fieldname]
    doc = frappe.get_doc(
        {
            "doctype": "CC Ticket Builtin Field",
            "cc_organization": org,
            "fieldname": fieldname,
            "label": label or catalog["label"],
            "options": options or catalog.get("default_options") or "",
            "mandatory": int(mandatory),
            "show_on_create": int(show_on_create),
            "show_on_detail": int(show_on_detail),
            "show_in_list": int(show_in_list),
            "enabled": int(enabled),
            "idx": int(idx or 0),
        }
    )
    doc.insert(ignore_permissions=True)
    return _field_to_schema(doc.as_dict())


@frappe.whitelist()
@agent_only
def update_ticket_builtin_field(name: str, **kwargs):
    require_org_ticket_settings_admin()
    doc = frappe.get_doc("CC Ticket Builtin Field", name)
    assert_org_scoped_metadata_doc(doc)
    allowed = {
        "label",
        "options",
        "mandatory",
        "show_on_create",
        "show_on_detail",
        "show_in_list",
        "enabled",
        "idx",
    }
    for key, value in kwargs.items():
        if key in allowed:
            doc.set(key, value)
    doc.save(ignore_permissions=True)
    return _field_to_schema(doc.as_dict())


@frappe.whitelist()
@agent_only
def delete_ticket_builtin_field(name: str):
    require_org_ticket_settings_admin()
    doc = frappe.get_doc("CC Ticket Builtin Field", name)
    assert_org_scoped_metadata_doc(doc)
    doc.delete(ignore_permissions=True)
    return {"ok": True}


def _ticket_watchers_enabled(ticket_id: str) -> bool:
    if not physical_column_exists("HD Ticket", "notification_watchers"):
        return False
    org = frappe.db.get_value("HD Ticket", ticket_id, "cc_organization")
    if not org:
        return False
    return bool(
        frappe.db.get_value(
            "CC Ticket Builtin Field",
            {"cc_organization": org, "fieldname": "watchers", "enabled": 1},
            "name",
        )
    )


def _validate_watcher_users(ticket, watchers: list[str]) -> list[str]:
    from helpdesk.tenant.organizations import get_assignable_users_for_ticket

    allowed = {
        row.get("user") or row["name"]
        for row in get_assignable_users_for_ticket(
            ticket.cc_organization,
            project=ticket.cc_project,
            ticket_id=ticket.name,
        )
    }
    cleaned = sorted({str(w).strip() for w in watchers if w and str(w).strip() in allowed})
    if len(watchers) != len(cleaned):
        invalid = [w for w in watchers if w and str(w).strip() not in allowed]
        if invalid:
            frappe.throw(
                _("These users cannot watch this ticket: {0}").format(", ".join(invalid)),
                frappe.ValidationError,
            )
    return cleaned


@frappe.whitelist()
@agent_only
def get_ticket_watchers(ticket_id: str):
    if not frappe.has_permission("HD Ticket", "read", ticket_id):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    ticket = frappe.get_doc("HD Ticket", ticket_id)
    enabled = _ticket_watchers_enabled(ticket_id)
    watchers = ticket.get_notification_watcher_users() if enabled else []
    return {"enabled": enabled, "watchers": watchers}


@frappe.whitelist()
@agent_only
def set_ticket_watchers(ticket_id: str, watchers: list | str | None = None):
    if not frappe.has_permission("HD Ticket", "write", ticket_id):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    if not _ticket_watchers_enabled(ticket_id):
        frappe.throw(_("Watchers are not enabled for this organisation"))
    if isinstance(watchers, str):
        watchers = frappe.parse_json(watchers)
    watchers = watchers or []
    ticket = frappe.get_doc("HD Ticket", ticket_id)
    cleaned = _validate_watcher_users(ticket, list(watchers))
    ticket.db_set("notification_watchers", json.dumps(cleaned), update_modified=True)
    return {"watchers": cleaned}
