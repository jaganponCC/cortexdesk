"""Ticket lifecycle, linking, tags, bulk ops, export, and time tracking APIs."""

from __future__ import annotations

import csv
import io

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, nowdate, today

from helpdesk.helpdesk.doctype.hd_ticket.api import get_tags
from helpdesk.helpdesk.doctype.hd_ticket_link.hd_ticket_link import VALID_LINK_TYPES
from helpdesk.tenant.list_filters import merge_ticket_list_filters
from helpdesk.utils import agent_only

LIFECYCLE_FIELDS = (
    "start_date",
    "due_date",
    "weight",
    "health_status",
    "is_confidential",
    "time_estimate",
    "milestone",
    "parent_ticket",
)

TICKET_HUB_LIST_FIELDS = [
    "name",
    "subject",
    "status",
    "priority",
    "due_date",
    "health_status",
    "weight",
    "modified",
    "creation",
    "owner",
    "cc_organization",
    "cc_project",
    "agent_group",
    "agreement_status",
    "_assign",
    "cc_custom_field_values",
]


def _ensure_ticket_permission(ticket: str, permtype: str = "read"):
    if not frappe.has_permission("HD Ticket", permtype, ticket):
        frappe.throw(_("Not permitted to access ticket {0}").format(ticket), frappe.PermissionError)


def _parse_ticket_names(ticket_names) -> list[str]:
    if isinstance(ticket_names, str):
        ticket_names = frappe.parse_json(ticket_names)
    if not isinstance(ticket_names, (list, tuple)) or not ticket_names:
        frappe.throw(_("Select at least one ticket"))
    return [str(name) for name in ticket_names]


def _parent_ticket_info(parent_name: str | None) -> dict | None:
    if not parent_name or not frappe.db.exists("HD Ticket", parent_name):
        return None
    return frappe.db.get_value(
        "HD Ticket",
        parent_name,
        ["name", "subject", "status", "milestone"],
        as_dict=True,
    )


def _hierarchy_summary(ticket_id: str, sub_tasks: list[dict]) -> dict:
    child_count = len(sub_tasks)
    closed_count = sum(1 for row in sub_tasks if row.get("status_category") == "Resolved")
    weight_total = sum(cint(row.get("weight") or 0) for row in sub_tasks)
    parent_name = frappe.db.get_value("HD Ticket", ticket_id, "parent_ticket")
    return {
        "child_count": child_count,
        "closed_count": closed_count,
        "weight_total": weight_total,
        "is_parent": child_count > 0,
        "has_parent": bool(parent_name),
    }


@frappe.whitelist()
@agent_only
def get_lifecycle_context(ticket: str):
    _ensure_ticket_permission(ticket)
    doc = frappe.get_doc("HD Ticket", ticket)
    parent_name = doc.get("parent_ticket") or ""
    sub_tasks = get_sub_tasks(ticket)
    return {
        "start_date": doc.get("start_date"),
        "due_date": doc.get("due_date"),
        "weight": doc.get("weight") or 0,
        "health_status": doc.get("health_status") or "",
        "is_confidential": cint(doc.get("is_confidential")),
        "time_estimate": flt(doc.get("time_estimate")),
        "milestone": doc.get("milestone") or "",
        "parent_ticket": parent_name,
        "parent_info": _parent_ticket_info(parent_name or None),
        "sub_tasks": sub_tasks,
        "hierarchy": _hierarchy_summary(ticket, sub_tasks),
        "tags": get_tags(ticket),
        "links": get_ticket_links(ticket),
        "time_logs": get_time_logs(ticket),
        "time_summary": get_ticket_time_summary(ticket),
    }


@frappe.whitelist()
@agent_only
def update_lifecycle_fields(ticket: str, fields: dict | str | None = None, **kwargs):
    _ensure_ticket_permission(ticket, "write")
    if isinstance(fields, str):
        fields = frappe.parse_json(fields)
    fields = fields or {}
    fields.update({k: v for k, v in kwargs.items() if k in LIFECYCLE_FIELDS})

    updates = {}
    for key in LIFECYCLE_FIELDS:
        if key not in fields:
            continue
        value = fields[key]
        if key == "due_date" or key == "start_date":
            updates[key] = getdate(value) if value else None
        elif key == "weight":
            updates[key] = cint(value)
        elif key == "is_confidential":
            updates[key] = cint(value)
        elif key == "time_estimate":
            updates[key] = flt(value)
        elif key == "parent_ticket":
            parent = (value or "").strip() or None
            if parent == ticket:
                frappe.throw(_("Ticket cannot be its own parent"))
            if parent and not frappe.db.exists("HD Ticket", parent):
                frappe.throw(_("Parent ticket not found"))
            updates[key] = parent
        else:
            updates[key] = value or None

    if not updates:
        frappe.throw(_("No lifecycle fields to update"))

    frappe.db.set_value("HD Ticket", ticket, updates, update_modified=True)
    return get_lifecycle_context(ticket)


@frappe.whitelist()
@agent_only
def list_ticket_milestones():
    """Distinct milestone values for tickets in the active workspace."""
    base = merge_ticket_list_filters([])
    rows = frappe.get_all(
        "HD Ticket",
        filters=base + [["milestone", "is", "set"]],
        pluck="milestone",
        order_by="milestone asc",
        distinct=True,
        limit=100,
    )
    return [m for m in rows if m]


@frappe.whitelist()
@agent_only
def get_sub_tasks(ticket: str):
    _ensure_ticket_permission(ticket)
    return frappe.get_all(
        "HD Ticket",
        filters={"parent_ticket": ticket},
        fields=["name", "subject", "status", "status_category", "priority", "weight", "modified"],
        order_by="modified desc",
        limit=50,
    )


@frappe.whitelist()
@agent_only
def get_ticket_links(ticket: str):
    _ensure_ticket_permission(ticket)
    rows = frappe.get_all(
        "HD Ticket Link",
        filters=[
            ["source_ticket", "=", ticket],
        ],
        fields=["name", "source_ticket", "target_ticket", "link_type", "creation"],
        order_by="creation desc",
    )
    incoming = frappe.get_all(
        "HD Ticket Link",
        filters=[
            ["target_ticket", "=", ticket],
        ],
        fields=["name", "source_ticket", "target_ticket", "link_type", "creation"],
        order_by="creation desc",
    )
    seen = {row["name"] for row in rows}
    for row in incoming:
        if row["name"] not in seen:
            rows.append(row)
    return rows


@frappe.whitelist()
@agent_only
def add_ticket_link(source_ticket: str, target_ticket: str, link_type: str = "relates to"):
    _ensure_ticket_permission(source_ticket, "write")
    _ensure_ticket_permission(target_ticket, "read")
    link_type = (link_type or "relates to").strip().lower()
    if link_type not in VALID_LINK_TYPES:
        frappe.throw(_("Invalid link type"))

    if source_ticket == target_ticket:
        frappe.throw(_("A ticket cannot link to itself"))

    existing = frappe.db.exists(
        "HD Ticket Link",
        {
            "source_ticket": source_ticket,
            "target_ticket": target_ticket,
            "link_type": link_type,
        },
    )
    if existing:
        return {"name": existing}

    doc = frappe.get_doc(
        {
            "doctype": "HD Ticket Link",
            "source_ticket": source_ticket,
            "target_ticket": target_ticket,
            "link_type": link_type,
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.as_dict()


@frappe.whitelist()
@agent_only
def remove_ticket_link(name: str):
    link = frappe.get_doc("HD Ticket Link", name)
    _ensure_ticket_permission(link.source_ticket, "write")
    link.delete(ignore_permissions=True)
    return {"ok": True}


@frappe.whitelist()
@agent_only
def add_ticket_tag(ticket: str, tag: str):
    _ensure_ticket_permission(ticket, "write")
    tag = (tag or "").strip()
    if not tag:
        frappe.throw(_("Tag is required"))
    if tag in get_tags(ticket):
        return {"tags": get_tags(ticket)}

    frappe.get_doc(
        {
            "doctype": "Tag Link",
            "document_type": "HD Ticket",
            "document_name": ticket,
            "tag": tag,
        }
    ).insert(ignore_permissions=True)
    return {"tags": get_tags(ticket)}


@frappe.whitelist()
@agent_only
def remove_ticket_tag(ticket: str, tag: str):
    _ensure_ticket_permission(ticket, "write")
    tag = (tag or "").strip()
    frappe.db.delete(
        "Tag Link",
        {
            "document_type": "HD Ticket",
            "document_name": ticket,
            "tag": tag,
        },
    )
    return {"tags": get_tags(ticket)}


@frappe.whitelist()
@agent_only
def list_tickets_for_hub(
    filters=None,
    order_by: str = "modified desc",
    limit: int = 100,
    overdue_only: int = 0,
):
    """TicketFlow ticket list — uses server-side get_list so lifecycle columns work."""
    if isinstance(filters, str):
        filters = frappe.parse_json(filters) if filters else []
    extra_filters = list(filters) if isinstance(filters, list) else []

    if cint(overdue_only):
        extra_filters.append(["due_date", "<", today()])
        extra_filters.append(["due_date", "is", "set"])
        extra_filters.append(["status", "not in", _resolved_statuses()])

    merged = merge_ticket_list_filters(extra_filters, for_doctype="HD Ticket")

    return (
        frappe.get_list(
            "HD Ticket",
            filters=merged,
            fields=TICKET_HUB_LIST_FIELDS,
            order_by=order_by or "modified desc",
            limit=cint(limit) or 100,
        )
        or []
    )


@frappe.whitelist()
@agent_only
def bulk_update_tickets(ticket_names, status: str | None = None, priority: str | None = None):
    names = _parse_ticket_names(ticket_names)
    if not status and not priority:
        frappe.throw(_("Provide status or priority to update"))

    updated = []
    for name in names:
        _ensure_ticket_permission(name, "write")
        doc = frappe.get_doc("HD Ticket", name)
        if status:
            doc.status = status
        if priority:
            doc.priority = priority
        doc.save(ignore_permissions=True)
        updated.append(name)

    return {"updated": updated, "count": len(updated)}


@frappe.whitelist()
@agent_only
def export_tickets_csv(filters: dict | str | None = None, overdue_only: int = 0):
    if isinstance(filters, str):
        filters = frappe.parse_json(filters) if filters else {}
    extra_filters = []
    if isinstance(filters, list):
        extra_filters = list(filters)
    elif isinstance(filters, dict) and filters:
        for key, val in filters.items():
            if isinstance(val, (list, tuple)) and len(val) == 2:
                extra_filters.append([key, val[0], val[1]])
            else:
                extra_filters.append([key, "=", val])

    merged = merge_ticket_list_filters(extra_filters, for_doctype="HD Ticket")

    if cint(overdue_only):
        merged = list(merged)
        merged.append(["due_date", "<", today()])
        merged.append(["status", "not in", _resolved_statuses()])

    fields = [
        "name",
        "subject",
        "status",
        "priority",
        "due_date",
        "weight",
        "health_status",
        "is_confidential",
        "time_estimate",
        "cc_organization",
        "cc_project",
        "owner",
        "creation",
        "modified",
    ]
    rows = frappe.get_all("HD Ticket", filters=merged, fields=fields, order_by="modified desc", limit=5000)

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)

    frappe.response["filename"] = f"tickets-{nowdate()}.csv"
    frappe.response["filecontent"] = output.getvalue()
    frappe.response["type"] = "download"


def _resolved_statuses() -> list[str]:
    statuses = frappe.get_all(
        "HD Ticket Status",
        filters={"category": ["in", ["Resolved", "Closed"]]},
        pluck="name",
    )
    return statuses or ["Closed", "Resolved"]


@frappe.whitelist()
@agent_only
def log_time(ticket: str, hours, note: str | None = None, logged_on: str | None = None):
    _ensure_ticket_permission(ticket, "write")
    hours = flt(hours)
    if hours <= 0:
        frappe.throw(_("Hours must be greater than zero"))

    doc = frappe.get_doc(
        {
            "doctype": "HD Ticket Time Log",
            "ticket": ticket,
            "user": frappe.session.user,
            "hours": hours,
            "note": note,
            "logged_on": getdate(logged_on) if logged_on else today(),
        }
    )
    doc.insert(ignore_permissions=True)
    return {
        "time_log": doc.as_dict(),
        "time_summary": get_ticket_time_summary(ticket),
    }


@frappe.whitelist()
@agent_only
def get_time_logs(ticket: str):
    _ensure_ticket_permission(ticket)
    return frappe.get_all(
        "HD Ticket Time Log",
        filters={"ticket": ticket},
        fields=["name", "ticket", "user", "hours", "note", "logged_on", "creation"],
        order_by="logged_on desc, creation desc",
    )


@frappe.whitelist()
@agent_only
def delete_time_log(name: str):
    log = frappe.get_doc("HD Ticket Time Log", name)
    _ensure_ticket_permission(log.ticket, "write")
    ticket = log.ticket
    log.delete(ignore_permissions=True)
    return {"time_summary": get_ticket_time_summary(ticket)}


def get_ticket_time_summary(ticket: str) -> dict:
    logged = frappe.db.sql(
        """
        SELECT COALESCE(SUM(hours), 0)
        FROM `tabHD Ticket Time Log`
        WHERE ticket = %s
        """,
        ticket,
    )[0][0]
    estimate = flt(frappe.db.get_value("HD Ticket", ticket, "time_estimate"))
    logged = flt(logged)
    return {
        "time_estimate": estimate,
        "time_logged": logged,
        "time_remaining": max(estimate - logged, 0) if estimate else 0,
    }


@frappe.whitelist()
@agent_only
def export_time_logs_csv(from_date: str | None = None, to_date: str | None = None):
    from_date = getdate(from_date) if from_date else getdate(frappe.utils.add_days(today(), -30))
    to_date = getdate(to_date) if to_date else today()

    org_filter = merge_ticket_list_filters([])
    ticket_names = None
    if org_filter:
        tickets = frappe.get_all("HD Ticket", filters=org_filter, pluck="name", limit=10000)
        ticket_names = tickets or ["__none__"]

    filters = {"logged_on": ["between", [from_date, to_date]]}
    if ticket_names is not None:
        filters["ticket"] = ["in", ticket_names]

    rows = frappe.get_all(
        "HD Ticket Time Log",
        filters=filters,
        fields=["name", "ticket", "user", "hours", "note", "logged_on"],
        order_by="logged_on desc",
        limit=10000,
    )

    fieldnames = ["name", "ticket", "user", "hours", "note", "logged_on"]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)

    frappe.response["filename"] = f"time-logs-{from_date}-to-{to_date}.csv"
    frappe.response["filecontent"] = output.getvalue()
    frappe.response["type"] = "download"


@frappe.whitelist()
@agent_only
def import_tickets_csv(file_url: str):
    """Create HD Tickets from an uploaded CSV (export-compatible columns)."""
    from helpdesk.tenant.membership import resolve_scope_for_new_ticket

    file_url = (file_url or "").strip()
    if not file_url:
        frappe.throw(_("CSV file is required"))

    file_name = frappe.db.get_value("File", {"file_url": file_url}, "name")
    if not file_name:
        frappe.throw(_("File not found"))

    content = frappe.get_doc("File", file_name).get_content()
    if isinstance(content, bytes):
        content = content.decode("utf-8-sig")

    reader = csv.DictReader(io.StringIO(content))
    created: list[str] = []
    errors: list[dict] = []

    for idx, row in enumerate(reader, start=2):
        subject = (row.get("subject") or "").strip()
        if not subject:
            errors.append({"row": idx, "error": _("subject is required")})
            continue
        try:
            explicit_org = (row.get("cc_organization") or "").strip() or None
            explicit_project = (row.get("cc_project") or "").strip() or None
            org, project = resolve_scope_for_new_ticket(
                frappe.session.user,
                explicit_organization=explicit_org,
                explicit_project=explicit_project,
            )
            payload = {
                "doctype": "HD Ticket",
                "subject": subject,
                "description": (row.get("description") or "").strip(),
                "status": (row.get("status") or "Open").strip(),
                "cc_organization": org,
                "cc_project": project,
            }
            priority = (row.get("priority") or "").strip()
            if priority:
                payload["priority"] = priority
            doc = frappe.get_doc(payload)
            if row.get("due_date"):
                doc.due_date = getdate(row["due_date"])
            if row.get("weight"):
                doc.weight = cint(row["weight"])
            if row.get("health_status"):
                doc.health_status = row["health_status"].strip()
            if row.get("time_estimate"):
                doc.time_estimate = flt(row["time_estimate"])
            if row.get("is_confidential"):
                doc.is_confidential = cint(row["is_confidential"])
            doc.insert(ignore_permissions=True)
            created.append(doc.name)
        except Exception as exc:
            errors.append({"row": idx, "error": str(exc)})

    return {"created": created, "count": len(created), "errors": errors}
