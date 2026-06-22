import frappe

from helpdesk.consts import DEFAULT_TICKET_TYPE

DT = "HD Ticket Type"

# FireControl / field-service helpdesk — replace generic IT types on new sites.
FIRECONTROL_TICKET_TYPES = [
    "Service Request",
    "Maintenance",
    "Repair",
    "Installation",
    "Inspection",
    "Emergency",
    "Question",
    "Change Request",
]

def create_fallback_ticket_type():
    if frappe.db.exists(DT, DEFAULT_TICKET_TYPE):
        return

    d = frappe.new_doc(DT)
    d.name = DEFAULT_TICKET_TYPE
    d.is_system = True
    d.save()


def create_ootb_ticket_types():
    for ticket_type in FIRECONTROL_TICKET_TYPES:
        if frappe.db.exists(DT, ticket_type):
            continue

        d = frappe.new_doc(DT)
        d.name = ticket_type
        d.is_system = False
        d.save()

    if not frappe.db.get_single_value("HD Settings", "default_ticket_type"):
        if frappe.db.exists(DT, "Service Request"):
            frappe.db.set_single_value(
                "HD Settings", "default_ticket_type", "Service Request"
            )
