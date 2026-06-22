"""Restore real Gmail account as default outgoing (after test setup overwrote it)."""

import frappe


def execute(account_name: str = "CortexCraft Admin"):
    if not frappe.db.exists("Email Account", account_name):
        frappe.throw(f"Email Account {account_name} not found")

    for row in frappe.get_all("Email Account", pluck="name"):
        frappe.db.set_value("Email Account", row, "default_outgoing", 0)

    frappe.db.set_value("Email Account", account_name, "default_outgoing", 1)
    frappe.db.set_value("Email Account", account_name, "enable_outgoing", 1)
    frappe.db.commit()

    from helpdesk.helpdesk.email_utils import outgoing_email_ready

    print(f"Default outgoing restored to: {account_name}")
    print(f"email_id: {frappe.db.get_value('Email Account', account_name, 'email_id')}")
    print(f"outgoing_email_ready: {outgoing_email_ready()}")
