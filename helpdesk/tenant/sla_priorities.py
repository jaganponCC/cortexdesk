"""Keep Default SLA priority rows in sync with active HD Ticket Priority records."""

from __future__ import annotations

import frappe
from frappe.utils import cint

DEFAULT_SLA_NAME = "Default"


def sla_times_for_integer_value(integer_value: int | None) -> tuple[int, int]:
    """Return (response_seconds, resolution_seconds) from priority rank."""
    value = cint(integer_value) or 300
    if value <= 100:
        return 30 * 60, 2 * 60 * 60
    if value <= 200:
        return 60 * 60, 4 * 60 * 60
    if value <= 300:
        return 8 * 60 * 60, 24 * 60 * 60
    return 24 * 60 * 60, 72 * 60 * 60


def sync_priority_to_default_sla(
    priority_name: str,
    integer_value: int | None = None,
) -> bool:
    """Add a missing priority row to the Default SLA."""
    if not priority_name or not frappe.db.exists("HD Service Level Agreement", DEFAULT_SLA_NAME):
        return False

    sla = frappe.get_doc("HD Service Level Agreement", DEFAULT_SLA_NAME)
    if any(row.priority == priority_name for row in sla.priorities):
        return False

    if integer_value is None:
        integer_value = frappe.db.get_value("HD Ticket Priority", priority_name, "integer_value")

    response_time, resolution_time = sla_times_for_integer_value(integer_value)
    sla.append(
        "priorities",
        {
            "priority": priority_name,
            "default_priority": 0,
            "response_time": response_time,
            "resolution_time": resolution_time,
        },
    )
    sla.save(ignore_permissions=True)
    return True


def sync_all_priorities_to_default_sla() -> list[str]:
    """Ensure every active ticket priority exists on the Default SLA."""
    if not frappe.db.exists("HD Service Level Agreement", DEFAULT_SLA_NAME):
        return []

    sla = frappe.get_doc("HD Service Level Agreement", DEFAULT_SLA_NAME)
    existing = {row.priority for row in sla.priorities}
    added: list[str] = []

    for row in frappe.get_all(
        "HD Ticket Priority",
        filters={"disabled": 0},
        fields=["name", "integer_value"],
        order_by="integer_value asc",
    ):
        if row.name in existing:
            continue
        if sync_priority_to_default_sla(row.name, row.integer_value):
            added.append(row.name)
            existing.add(row.name)

    if added:
        frappe.db.commit()
    return added


def execute():
    """bench execute helpdesk.tenant.sla_priorities.execute"""
    added = sync_all_priorities_to_default_sla()
    print(f"Default SLA updated — added {len(added)} priority row(s): {', '.join(added) or 'none'}")
    return added
