# Copyright (c) 2026, Frappe Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class HDTicketTimeLog(Document):
    def validate(self):
        self.validate_hours()
        self.validate_ticket_access()

    def validate_hours(self):
        if self.hours is not None and float(self.hours) <= 0:
            frappe.throw(_("Hours must be greater than zero"))

    def validate_ticket_access(self):
        if not self.ticket:
            return
        if not frappe.has_permission("HD Ticket", doc=self.ticket):
            frappe.throw(_("Not permitted to log time on this ticket"), frappe.PermissionError)
