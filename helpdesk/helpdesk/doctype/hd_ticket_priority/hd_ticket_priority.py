# -*- coding: utf-8 -*-
# Copyright (c) 2019, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt
from __future__ import unicode_literals

import frappe
from frappe import _
from frappe.model.document import Document


class HDTicketPriority(Document):
    def after_insert(self):
        self.sync_default_sla_priority()

    def on_update(self):
        if self.disabled:
            return
        self.sync_default_sla_priority()

    def sync_default_sla_priority(self):
        from helpdesk.tenant.sla_priorities import sync_priority_to_default_sla

        sync_priority_to_default_sla(self.name, self.integer_value)

    def before_save(self):
        if self.disabled:
            return
        priority_in_sla = frappe.db.get_value(
            "HD Service Level Priority", {"priority": self.name}
        )
        if priority_in_sla:
            return
        frappe.msgprint(
            msg=_(
                "Please add this priority in the <a href='/app/hd-service-level-agreement'>required SLA documents</a>"
            ),
            title=_("Action Required"),
            indicator="orange",
        )
