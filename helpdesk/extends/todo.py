import frappe


def on_todo_after_insert(doc, event):
    if doc.reference_type != "HD Ticket" or not doc.reference_name or not doc.allocated_to:
        return
    if doc.status != "Open":
        return

    ticket = frappe.get_doc("HD Ticket", doc.reference_name)
    from helpdesk.api.ticket_automation import on_ticket_assigned

    on_ticket_assigned(doc.reference_name)
    ticket.notify_agent(doc.allocated_to, "Assignment")
