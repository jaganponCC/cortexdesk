import frappe
from frappe import _
from frappe.utils import cint

from helpdesk.api.settings.email_notifications import only_for_managers


@frappe.whitelist()
def get_settings():
    only_for_managers()
    doc = frappe.get_cached_doc("HD Settings", "HD Settings")
    return {
        "enable_sla_escalation": bool(doc.get("enable_sla_escalation")),
        "sla_escalation_lead_time_minutes": cint(
            doc.get("sla_escalation_lead_time_minutes") or 120
        ),
        "recipients": [
            {
                "email": row.email,
                "recipient_name": row.recipient_name or "",
            }
            for row in doc.get("sla_escalation_recipients") or []
        ],
    }


@frappe.whitelist()
def update_settings(
    enable_sla_escalation: bool = False,
    sla_escalation_lead_time_minutes: int = 120,
    recipients: list | str | None = None,
):
    only_for_managers()
    if isinstance(recipients, str):
        recipients = frappe.parse_json(recipients)

    lead_minutes = cint(sla_escalation_lead_time_minutes)
    if lead_minutes < 0:
        frappe.throw(_("Lead time cannot be negative"))

    doc = frappe.get_doc("HD Settings", "HD Settings")
    doc.enable_sla_escalation = 1 if enable_sla_escalation else 0
    doc.sla_escalation_lead_time_minutes = lead_minutes
    doc.set("sla_escalation_recipients", [])

    seen: set[str] = set()
    for row in recipients or []:
        email = (row.get("email") if isinstance(row, dict) else "") or ""
        email = email.strip()
        if not email or "@" not in email:
            continue
        if email.lower() in seen:
            continue
        seen.add(email.lower())
        doc.append(
            "sla_escalation_recipients",
            {
                "email": email,
                "recipient_name": (row.get("recipient_name") or "").strip(),
            },
        )

    if doc.enable_sla_escalation and not doc.sla_escalation_recipients:
        frappe.throw(_("Add at least one authority recipient email"))

    doc.save(ignore_permissions=True)
    return get_settings()
