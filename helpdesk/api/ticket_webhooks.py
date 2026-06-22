"""Outbound webhooks for HD Ticket lifecycle events."""

from __future__ import annotations

import hashlib
import hmac
import json

import frappe
import requests
from frappe import _
from frappe.utils import now_datetime

from helpdesk.utils import agent_only

WEBHOOK_DOCTYPE = "CC Ticket Webhook"
VALID_EVENTS = ("create", "update", "status_change")


@frappe.whitelist()
@agent_only
def list_ticket_webhooks():
    if not frappe.has_permission(WEBHOOK_DOCTYPE, "read"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return frappe.get_all(
        WEBHOOK_DOCTYPE,
        fields=["name", "label", "webhook_url", "enabled", "events", "cc_organization", "modified"],
        order_by="modified desc",
        limit=100,
    )


@frappe.whitelist()
@agent_only
def save_ticket_webhook(
    name: str | None = None,
    label: str | None = None,
    webhook_url: str | None = None,
    secret: str | None = None,
    enabled: int = 1,
    events: str | None = None,
    cc_organization: str | None = None,
):
    if not frappe.has_permission(WEBHOOK_DOCTYPE, "write"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    label = (label or "").strip()
    webhook_url = (webhook_url or "").strip()
    if not label:
        frappe.throw(_("Label is required"))
    if not webhook_url:
        frappe.throw(_("Webhook URL is required"))

    event_list = _parse_events(events)
    payload = {
        "label": label,
        "webhook_url": webhook_url,
        "enabled": int(enabled),
        "events": ",".join(event_list),
        "cc_organization": cc_organization or None,
    }
    if secret:
        payload["secret"] = secret

    if name and frappe.db.exists(WEBHOOK_DOCTYPE, name):
        doc = frappe.get_doc(WEBHOOK_DOCTYPE, name)
        doc.update(payload)
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc({"doctype": WEBHOOK_DOCTYPE, **payload})
        doc.insert(ignore_permissions=True)
    return doc.as_dict()


@frappe.whitelist()
@agent_only
def delete_ticket_webhook(name: str):
    if not frappe.has_permission(WEBHOOK_DOCTYPE, "delete"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    frappe.delete_doc(WEBHOOK_DOCTYPE, name, ignore_permissions=True)
    return {"ok": True}


def on_ticket_event(doc, method=None):
    event = "create" if method == "after_insert" else "update"
    if method == "on_update" and doc.has_value_changed("status"):
        enqueue_webhook_delivery(doc.name, "status_change")
    enqueue_webhook_delivery(doc.name, event)


def enqueue_webhook_delivery(ticket_name: str, event: str):
    hooks = frappe.get_all(
        WEBHOOK_DOCTYPE,
        filters={"enabled": 1},
        fields=["name", "webhook_url", "secret", "events", "cc_organization"],
    )
    if not hooks:
        return

    ticket_org = frappe.db.get_value("HD Ticket", ticket_name, "cc_organization")
    for hook in hooks:
        events = _parse_events(hook.get("events"))
        if event not in events and "update" not in events:
            continue
        org = hook.get("cc_organization")
        if org and ticket_org and org != ticket_org:
            continue
        frappe.enqueue(
            _deliver_webhook,
            queue="short",
            hook_name=hook["name"],
            ticket_name=ticket_name,
            event=event,
        )


def _deliver_webhook(hook_name: str, ticket_name: str, event: str):
    hook = frappe.get_doc(WEBHOOK_DOCTYPE, hook_name)
    if not hook.enabled:
        return

    ticket = frappe.get_doc("HD Ticket", ticket_name)
    body = {
        "event": event,
        "ticket": {
            "name": ticket.name,
            "subject": ticket.subject,
            "status": ticket.status,
            "priority": ticket.priority,
            "cc_organization": ticket.get("cc_organization"),
            "cc_project": ticket.get("cc_project"),
            "modified": str(ticket.modified),
        },
        "timestamp": str(now_datetime()),
    }
    headers = {"Content-Type": "application/json"}
    payload = json.dumps(body, default=str)
    if hook.secret:
        signature = hmac.new(
            hook.secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        headers["X-TicketHub-Signature"] = signature

    try:
        requests.post(hook.webhook_url, data=payload, headers=headers, timeout=10)
    except Exception:
        frappe.log_error(
            title=f"Webhook delivery failed ({hook.name})",
            message=frappe.get_traceback(),
        )


def _parse_events(events) -> list[str]:
    if not events:
        return ["create", "update", "status_change"]
    if isinstance(events, str):
        parts = [e.strip() for e in events.split(",") if e.strip()]
    else:
        parts = list(events)
    return [e for e in parts if e in VALID_EVENTS] or ["update"]
