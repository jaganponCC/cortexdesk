"""Enable outbound ticket email notifications on the current site."""

import frappe


def execute():
    frappe.db.set_single_value("HD Settings", "send_acknowledgement_email", 1)
    frappe.db.set_single_value("HD Settings", "enable_new_ticket_email_to_agent", 1)
    frappe.db.set_single_value("HD Settings", "enable_assignment_email_to_agent", 1)
    frappe.db.set_single_value("HD Settings", "enable_ticket_update_email", 1)
    frappe.db.set_single_value("HD Settings", "skip_email_workflow", 0)
    frappe.db.commit()
    print("Email notifications enabled on HD Settings")
