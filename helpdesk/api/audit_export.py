"""Export audit / activity data for compliance."""

from __future__ import annotations

import csv
import io

import frappe
from frappe import _
from frappe.utils import getdate, today

from helpdesk.tenant.list_filters import merge_ticket_list_filters
from helpdesk.utils import agent_only


@frappe.whitelist()
@agent_only
def export_activity_log_csv(from_date: str | None = None, to_date: str | None = None):
    if not frappe.has_permission("Activity Log", "read"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    from_date = getdate(from_date) if from_date else getdate(frappe.utils.add_days(today(), -30))
    to_date = getdate(to_date) if to_date else today()

    org_filter = merge_ticket_list_filters([])
    ticket_names = None
    if org_filter:
        tickets = frappe.get_all("HD Ticket", filters=org_filter, pluck="name", limit=10000)
        ticket_names = tickets or ["__none__"]

    filters = {
        "creation": ["between", [from_date, to_date]],
        "reference_doctype": "HD Ticket",
    }
    if ticket_names is not None:
        filters["reference_name"] = ["in", ticket_names]

    rows = frappe.get_all(
        "Activity Log",
        filters=filters,
        fields=["name", "creation", "user", "operation", "reference_name", "content"],
        order_by="creation desc",
        limit=10000,
    )

    fieldnames = ["name", "creation", "user", "operation", "reference_name", "content"]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)

    frappe.response["filename"] = f"ticket-activity-{from_date}-to-{to_date}.csv"
    frappe.response["filecontent"] = output.getvalue()
    frappe.response["type"] = "download"
