"""Saved ticket list views (HD View) for TicketHub."""

from __future__ import annotations

import json

import frappe
from frappe import _

from helpdesk.api.doc import handle_assigned_on_filter, handle_at_me_support
from helpdesk.utils import agent_only

HIDDEN_VIEWS = {"STD-VIEW-ALL-FEEDBACK"}
TICKET_DOCTYPE = "HD Ticket"


def _parse_json_field(value):
    if not value:
        return {}
    if isinstance(value, dict):
        return value
    try:
        return frappe.parse_json(value) or {}
    except (TypeError, ValueError):
        return {}


def _dict_to_filter_list(filters: dict) -> list:
    filter_list: list = []
    for key, val in filters.items():
        if isinstance(val, (list, tuple)) and len(val) >= 2:
            filter_list.append([key, val[0], val[1]])
        else:
            filter_list.append([key, "=", val])
    return filter_list


def _ensure_view_access(view_name: str):
    if not frappe.db.exists("HD View", view_name):
        frappe.throw(_("View not found"), frappe.DoesNotExistError)
    view = frappe.get_doc("HD View", view_name)
    if view.dt != TICKET_DOCTYPE:
        frappe.throw(_("Invalid view"), frappe.PermissionError)
    if not view.public and view.user != frappe.session.user:
        frappe.throw(_("Not permitted to access this view"), frappe.PermissionError)
    return view


@frappe.whitelist()
@agent_only
def list_ticket_views():
    views = frappe.get_all(
        "HD View",
        filters={
            "dt": TICKET_DOCTYPE,
            "is_customer_portal": 0,
        },
        or_filters=[
            ["public", "=", 1],
            ["user", "=", frappe.session.user],
        ],
        fields=[
            "name",
            "label",
            "icon",
            "type",
            "public",
            "pinned",
            "is_standard",
            "user",
            "order_by",
            "filters",
        ],
        order_by="label asc",
        limit=100,
    )
    result = []
    for view in views:
        if view.name in HIDDEN_VIEWS:
            continue
        view["filters"] = _parse_json_field(view.get("filters"))
        result.append(view)
    return result


@frappe.whitelist()
@agent_only
def get_view_list_filters(view_name: str):
    view = _ensure_view_access(view_name)
    filters = _parse_json_field(view.filters)
    handle_at_me_support(filters)
    handle_assigned_on_filter(filters, TICKET_DOCTYPE)
    return {
        "name": view.name,
        "label": view.label,
        "type": view.type,
        "order_by": view.order_by or "modified desc",
        "filters": _dict_to_filter_list(filters),
    }


@frappe.whitelist()
@agent_only
def save_ticket_view(
    label: str,
    filters: dict | str | None = None,
    order_by: str = "modified desc",
    is_default: int = 0,
):
    label = (label or "").strip()
    if not label:
        frappe.throw(_("View label is required"))

    filters = _parse_json_field(filters)
    doc = frappe.get_doc(
        {
            "doctype": "HD View",
            "label": label,
            "dt": TICKET_DOCTYPE,
            "user": frappe.session.user,
            "type": "list",
            "filters": json.dumps(filters),
            "order_by": order_by,
            "public": 0,
            "pinned": 0,
            "columns": "[]",
            "rows": "[]",
            "load_default_columns": 1,
            "is_default": int(is_default),
        }
    )
    doc.insert(ignore_permissions=True)
    return {
        "name": doc.name,
        "label": doc.label,
        "filters": filters,
        "order_by": doc.order_by,
    }


@frappe.whitelist()
@agent_only
def resolve_ticket_filters(filters):
    """Normalize TicketHub filter rows (incl. @me / assigned-on)."""
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)

    filter_dict: dict = {}
    if isinstance(filters, list):
        for row in filters:
            if not isinstance(row, (list, tuple)) or len(row) < 2:
                continue
            field = row[0]
            if len(row) == 2:
                filter_dict[field] = row[1]
            else:
                filter_dict[field] = [row[1], row[2]]
    elif isinstance(filters, dict):
        filter_dict = dict(filters)
    else:
        filter_dict = {}

    handle_at_me_support(filter_dict)
    handle_assigned_on_filter(filter_dict, TICKET_DOCTYPE)
    return _dict_to_filter_list(filter_dict)


@frappe.whitelist()
@agent_only
def delete_ticket_view(view_name: str):
    view = _ensure_view_access(view_name)
    if view.is_standard:
        frappe.throw(_("Standard views cannot be deleted"))
    if view.user != frappe.session.user:
        frappe.throw(_("Not permitted to delete this view"), frappe.PermissionError)
    frappe.delete_doc("HD View", view_name, ignore_permissions=True)
    return {"ok": True}
