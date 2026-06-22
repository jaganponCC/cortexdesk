# Copyright (c) 2026, Frappe Technologies and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

VALID_LINK_TYPES = ("relates to", "blocks", "is blocked by", "duplicates")


class HDTicketLink(Document):
    def validate(self):
        self.validate_link_type()
        self.validate_not_self()
        self.validate_ticket_access()

    def validate_link_type(self):
        if self.link_type not in VALID_LINK_TYPES:
            frappe.throw(_("Invalid link type"))

    def validate_not_self(self):
        if self.source_ticket == self.target_ticket:
            frappe.throw(_("A ticket cannot link to itself"))

    def validate_ticket_access(self):
        for ticket in (self.source_ticket, self.target_ticket):
            if ticket and not frappe.has_permission("HD Ticket", doc=ticket):
                frappe.throw(
                    _("Not permitted to link ticket {0}").format(ticket),
                    frappe.PermissionError,
                )
