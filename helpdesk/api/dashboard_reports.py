"""Saved dashboard report widgets with custom filters."""

from __future__ import annotations

import json

import frappe
from frappe import _
from frappe.utils import flt, today

from helpdesk.api.ticket_views import resolve_ticket_filters
from helpdesk.tenant.list_filters import merge_ticket_list_filters
from helpdesk.utils import agent_only

REPORT_DOCTYPE = "CC Dashboard Report"

VALID_METRICS = ("ticket_count", "open_count", "overdue_count", "avg_csat")


@frappe.whitelist()
@agent_only
def list_dashboard_reports():
    if not frappe.has_permission(REPORT_DOCTYPE, "read"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    user = frappe.session.user
    rows = frappe.get_all(
        REPORT_DOCTYPE,
        or_filters=[["owner", "=", user], ["is_public", "=", 1]],
        fields=["name", "label", "metric", "filters_json", "cc_organization", "is_public", "modified"],
        order_by="modified desc",
        limit=50,
    )
    return rows


@frappe.whitelist()
@agent_only
def save_dashboard_report(
    name: str | None = None,
    label: str | None = None,
    metric: str = "ticket_count",
    filters_json: str | dict | None = None,
    cc_organization: str | None = None,
    is_public: int = 0,
):
    if not frappe.has_permission(REPORT_DOCTYPE, "write"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    label = (label or "").strip()
    if not label:
        frappe.throw(_("Label is required"))
    if metric not in VALID_METRICS:
        frappe.throw(_("Invalid metric"))

    if isinstance(filters_json, dict):
        filters_json = json.dumps(filters_json)
    filters_json = filters_json or "{}"

    payload = {
        "label": label,
        "metric": metric,
        "filters_json": filters_json,
        "cc_organization": cc_organization or None,
        "is_public": int(is_public),
    }

    if name and frappe.db.exists(REPORT_DOCTYPE, name):
        doc = frappe.get_doc(REPORT_DOCTYPE, name)
        if doc.owner != frappe.session.user and not frappe.has_permission(REPORT_DOCTYPE, "write"):
            frappe.throw(_("Not permitted"), frappe.PermissionError)
        doc.update(payload)
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc({"doctype": REPORT_DOCTYPE, **payload})
        doc.insert(ignore_permissions=True)
    return doc.as_dict()


@frappe.whitelist()
@agent_only
def delete_dashboard_report(name: str):
    if not frappe.has_permission(REPORT_DOCTYPE, "delete"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    doc = frappe.get_doc(REPORT_DOCTYPE, name)
    if doc.owner != frappe.session.user and "Agent Manager" not in frappe.get_roles():
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    frappe.delete_doc(REPORT_DOCTYPE, name, ignore_permissions=True)
    return {"ok": True}


@frappe.whitelist()
@agent_only
def run_dashboard_report(name: str):
    if not frappe.db.exists(REPORT_DOCTYPE, name):
        frappe.throw(_("Report not found"))
    doc = frappe.get_doc(REPORT_DOCTYPE, name)
    if doc.owner != frappe.session.user and not doc.is_public:
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    try:
        custom_filters = json.loads(doc.filters_json or "{}")
    except json.JSONDecodeError:
        custom_filters = {}

    base_filters = merge_ticket_list_filters(resolve_ticket_filters(custom_filters))
    metric = doc.metric

    if metric == "ticket_count":
        value = frappe.db.count("HD Ticket", base_filters)
    elif metric == "open_count":
        filters = list(base_filters)
        filters.append(["status_category", "=", "Open"])
        value = frappe.db.count("HD Ticket", filters)
    elif metric == "overdue_count":
        filters = list(base_filters)
        filters.append(["due_date", "<", today()])
        filters.append(["due_date", "is", "set"])
        filters.append(["status_category", "not in", ["Resolved", "Closed"]])
        value = frappe.db.count("HD Ticket", filters)
    elif metric == "avg_csat":
        rows = frappe.get_all(
            "HD Ticket",
            filters=base_filters + [["feedback_rating", ">", 0]],
            fields=["feedback_rating"],
            limit=5000,
        )
        if not rows:
            value = 0
        else:
            value = round(
                sum(flt(r.feedback_rating) for r in rows) / len(rows) * 5,
                1,
            )
    else:
        value = 0

    return {"label": doc.label, "metric": metric, "value": value}


@frappe.whitelist()
@agent_only
def get_dashboard_report_values():
    """Return saved reports with computed metric values."""
    reports = list_dashboard_reports()
    out = []
    for row in reports:
        result = run_dashboard_report(row["name"])
        out.append({**row, **result})
    return out
