"""User-facing ticket automation rules (if-this-then-that)."""

from __future__ import annotations

import frappe
from frappe import _

from helpdesk.utils import agent_only

AUTOMATION_DOCTYPE = "CC Ticket Automation"
VALID_TRIGGERS = ("create", "update", "status_change", "priority_change", "assign")


@frappe.whitelist()
@agent_only
def list_ticket_automations():
    if not frappe.has_permission(AUTOMATION_DOCTYPE, "read"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return frappe.get_all(
        AUTOMATION_DOCTYPE,
        fields=[
            "name",
            "label",
            "enabled",
            "trigger_event",
            "when_status",
            "when_priority",
            "set_status",
            "set_priority",
            "assign_user",
            "cc_organization",
            "modified",
        ],
        order_by="modified desc",
        limit=100,
    )


@frappe.whitelist()
@agent_only
def save_ticket_automation(
    name: str | None = None,
    label: str | None = None,
    enabled: int = 1,
    trigger_event: str = "status_change",
    when_status: str | None = None,
    when_priority: str | None = None,
    set_status: str | None = None,
    set_priority: str | None = None,
    assign_user: str | None = None,
    cc_organization: str | None = None,
):
    if not frappe.has_permission(AUTOMATION_DOCTYPE, "write"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    label = (label or "").strip()
    if not label:
        frappe.throw(_("Label is required"))
    if trigger_event not in VALID_TRIGGERS:
        frappe.throw(_("Invalid trigger"))

    if not set_status and not set_priority and not assign_user:
        frappe.throw(_("Set at least one action (status, priority, or assignee)"))

    payload = {
        "label": label,
        "enabled": int(enabled),
        "trigger_event": trigger_event,
        "when_status": when_status or None,
        "when_priority": when_priority or None,
        "set_status": set_status or None,
        "set_priority": set_priority or None,
        "assign_user": assign_user or None,
        "cc_organization": cc_organization or None,
    }

    if name and frappe.db.exists(AUTOMATION_DOCTYPE, name):
        doc = frappe.get_doc(AUTOMATION_DOCTYPE, name)
        doc.update(payload)
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc({"doctype": AUTOMATION_DOCTYPE, **payload})
        doc.insert(ignore_permissions=True)
    return doc.as_dict()


@frappe.whitelist()
@agent_only
def delete_ticket_automation(name: str):
    if not frappe.has_permission(AUTOMATION_DOCTYPE, "delete"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    frappe.delete_doc(AUTOMATION_DOCTYPE, name, ignore_permissions=True)
    return {"ok": True}


def on_ticket_event(doc, method=None):
    if getattr(frappe.flags, "in_ticket_automation", False):
        return

    events: list[str] = []
    if method == "after_insert":
        events = ["create"]
    elif method == "on_update":
        events.append("update")
        if doc.has_value_changed("status"):
            events.append("status_change")
        if doc.has_value_changed("priority"):
            events.append("priority_change")
    else:
        return

    for event in events:
        _run_rules_for_event(doc, event)


def on_ticket_assigned(ticket_name: str):
    if getattr(frappe.flags, "in_ticket_automation", False):
        return
    if not ticket_name or not frappe.db.exists("HD Ticket", ticket_name):
        return
    doc = frappe.get_doc("HD Ticket", ticket_name)
    _run_rules_for_event(doc, "assign")


def _run_rules_for_event(doc, event: str):
    rules = frappe.get_all(
        AUTOMATION_DOCTYPE,
        filters={"enabled": 1, "trigger_event": event},
        fields=[
            "name",
            "when_status",
            "when_priority",
            "set_status",
            "set_priority",
            "assign_user",
            "cc_organization",
        ],
    )
    if not rules:
        return

    ticket_org = doc.get("cc_organization")
    for rule in rules:
        org = rule.get("cc_organization")
        if org and ticket_org and org != ticket_org:
            continue

        if rule.get("when_status") and doc.status != rule["when_status"]:
            continue
        if rule.get("when_priority") and doc.priority != rule["when_priority"]:
            continue

        _apply_rule(doc, rule)


def _apply_rule(doc, rule: dict):
    updates: dict = {}
    if rule.get("set_status") and doc.status != rule["set_status"]:
        updates["status"] = rule["set_status"]
    if rule.get("set_priority") and doc.priority != rule["set_priority"]:
        updates["priority"] = rule["set_priority"]

    frappe.flags.in_ticket_automation = True
    try:
        if updates:
            frappe.db.set_value("HD Ticket", doc.name, updates, update_modified=True)
            for key, val in updates.items():
                doc.set(key, val)

        if rule.get("assign_user"):
            doc.set_single_assignee(rule["assign_user"])
    finally:
        frappe.flags.in_ticket_automation = False
