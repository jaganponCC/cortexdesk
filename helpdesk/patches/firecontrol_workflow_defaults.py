import frappe

from helpdesk.setup.install import add_default_status
from helpdesk.setup.ticket_type import FIRECONTROL_TICKET_TYPES

LEGACY_TICKET_TYPES = ["Bug", "Incident", "Unspecified"]


def execute():
    add_default_status()

    for legacy in LEGACY_TICKET_TYPES:
        if frappe.db.exists("HD Ticket Type", legacy):
            frappe.db.set_value("HD Ticket Type", legacy, "disabled", 1)

    for ticket_type in FIRECONTROL_TICKET_TYPES:
        if frappe.db.exists("HD Ticket Type", ticket_type):
            frappe.db.set_value("HD Ticket Type", ticket_type, "disabled", 0)
            continue
        doc = frappe.get_doc(
            {
                "doctype": "HD Ticket Type",
                "name": ticket_type,
                "is_system": 0,
                "disabled": 0,
            }
        )
        doc.insert(ignore_permissions=True)

    current_default = frappe.db.get_single_value("HD Settings", "default_ticket_type")
    if current_default in LEGACY_TICKET_TYPES + ["Unspecified", None, ""]:
        frappe.db.set_single_value(
            "HD Settings", "default_ticket_type", "Service Request"
        )
