# Copyright (c) 2026, Cortexcraft and contributors

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_to_date, now_datetime

from helpdesk.helpdesk.doctype.hd_ticket.sla_escalation import process_sla_escalations
from helpdesk.test_utils import make_ticket


class TestSLAEscalation(IntegrationTestCase):
    def setUp(self):
        settings = frappe.get_doc("HD Settings", "HD Settings")
        settings.enable_sla_escalation = 1
        settings.sla_escalation_lead_time_minutes = 120
        settings.set("sla_escalation_recipients", [])
        settings.append(
            "sla_escalation_recipients",
            {"email": "authority@example.com", "recipient_name": "Authority"},
        )
        settings.save(ignore_permissions=True)

    def tearDown(self):
        frappe.db.set_value(
            "HD Settings",
            "HD Settings",
            {
                "enable_sla_escalation": 0,
                "sla_escalation_lead_time_minutes": 120,
            },
        )

    def test_escalation_sent_when_inside_lead_window(self):
        ticket = make_ticket(subject="SLA Escalation Test")
        deadline = add_to_date(now_datetime(), hours=1, as_datetime=True)
        sla_name = frappe.db.get_value(
            "HD Service Level Agreement", {"default_sla": 1}, "name"
        ) or frappe.db.get_value("HD Service Level Agreement", {}, "name")
        frappe.db.set_value(
            "HD Ticket",
            ticket.name,
            {
                "sla": sla_name,
                "response_by": deadline,
                "status_category": "Open",
                "first_responded_on": None,
                "sla_escalation_email_sent": 0,
            },
        )

        with patch(
            "helpdesk.helpdesk.doctype.hd_ticket.sla_escalation.frappe.sendmail"
        ) as sendmail:
            process_sla_escalations()
            sendmail.assert_called_once()

        self.assertEqual(
            frappe.db.get_value("HD Ticket", ticket.name, "sla_escalation_email_sent"),
            1,
        )

    def test_escalation_skipped_when_already_addressed(self):
        ticket = make_ticket(subject="Already addressed")
        deadline = add_to_date(now_datetime(), hours=1, as_datetime=True)
        frappe.db.set_value(
            "HD Ticket",
            ticket.name,
            {
                "response_by": deadline,
                "first_responded_on": now_datetime(),
                "sla_escalation_email_sent": 0,
            },
        )

        with patch(
            "helpdesk.helpdesk.doctype.hd_ticket.sla_escalation.frappe.sendmail"
        ) as sendmail:
            process_sla_escalations()
            sendmail.assert_not_called()

    def test_escalation_skipped_before_lead_window(self):
        ticket = make_ticket(subject="Too early")
        deadline = add_to_date(now_datetime(), hours=5, as_datetime=True)
        frappe.db.set_value(
            "HD Ticket",
            ticket.name,
            {
                "response_by": deadline,
                "first_responded_on": None,
                "sla_escalation_email_sent": 0,
                "status_category": "Open",
            },
        )

        with patch(
            "helpdesk.helpdesk.doctype.hd_ticket.sla_escalation.frappe.sendmail"
        ) as sendmail:
            process_sla_escalations()
            sendmail.assert_not_called()

        self.assertEqual(
            frappe.db.get_value("HD Ticket", ticket.name, "sla_escalation_email_sent"),
            0,
        )

    def test_escalation_not_duplicated(self):
        ticket = make_ticket(subject="Duplicate guard")
        deadline = add_to_date(now_datetime(), hours=1, as_datetime=True)
        frappe.db.set_value(
            "HD Ticket",
            ticket.name,
            {
                "response_by": deadline,
                "first_responded_on": None,
                "sla_escalation_email_sent": 0,
                "status_category": "Open",
            },
        )

        with patch(
            "helpdesk.helpdesk.doctype.hd_ticket.sla_escalation.frappe.sendmail"
        ) as sendmail:
            process_sla_escalations()
            process_sla_escalations()
            self.assertEqual(sendmail.call_count, 1)
