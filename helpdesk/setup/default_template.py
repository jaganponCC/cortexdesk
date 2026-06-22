import frappe

from helpdesk.consts import DEFAULT_TICKET_TEMPLATE


def create_default_template():
    if frappe.db.exists("HD Ticket Template", DEFAULT_TICKET_TEMPLATE):
        ensure_priority_field()
        return
    doc = frappe.get_doc(
        {
            "doctype": "HD Ticket Template",
            "template_name": DEFAULT_TICKET_TEMPLATE,
            "fields": [
                {
                    "fieldname": "priority",
                    "required": 0,
                    "hide_from_customer": 0,
                }
            ],
        }
    )
    doc.insert(ignore_permissions=True)


def ensure_priority_field():
    if frappe.db.exists(
        "HD Ticket Template Field",
        {"parent": DEFAULT_TICKET_TEMPLATE, "fieldname": "priority"},
    ):
        return
    template = frappe.get_doc("HD Ticket Template", DEFAULT_TICKET_TEMPLATE)
    template.append(
        "fields",
        {"fieldname": "priority", "required": 0, "hide_from_customer": 0},
    )
    template.save(ignore_permissions=True)
