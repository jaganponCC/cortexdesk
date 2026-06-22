import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.dashboard_reports import (
    delete_dashboard_report,
    get_dashboard_report_values,
    run_dashboard_report,
    save_dashboard_report,
)
from helpdesk.api.ticket_automation import (
    delete_ticket_automation,
    list_ticket_automations,
    on_ticket_assigned,
    on_ticket_event,
    save_ticket_automation,
)
from helpdesk.api.ticket_lifecycle import list_ticket_milestones, update_lifecycle_fields
from helpdesk.patches.add_phase2_planning_fields import execute as add_planning_fields
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
)


class TestPhase2Automation(FrappeTestCase):
    def setUp(self):
        add_planning_fields()
        self.org = make_cc_organization("AutoOrg", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "auto.agent@test.com"
        create_agent(self.agent)
        frappe.get_doc("User", self.agent).add_roles("Agent Manager")
        make_cc_project_member(self.project, self.agent, "Agent")
        set_active_organization(self.org)
        frappe.set_user(self.agent)

        self.ticket = make_ticket(
            subject="Automation test",
            cc_organization=self.org,
            cc_project=self.project,
        )

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_save_list_delete_automation(self):
        saved = save_ticket_automation(
            label="Test rule",
            trigger_event="status_change",
            when_status="Open",
            set_priority="High",
            cc_organization=self.org,
        )
        self.assertTrue(saved.get("name"))
        rows = list_ticket_automations()
        self.assertTrue(any(r["label"] == "Test rule" for r in rows))
        delete_ticket_automation(saved["name"])
        rows = list_ticket_automations()
        self.assertFalse(any(r.get("name") == saved["name"] for r in rows))

    def test_status_change_automation_sets_priority(self):
        save_ticket_automation(
            label="Bump priority on open",
            trigger_event="status_change",
            when_status="Open",
            set_priority="High",
            cc_organization=self.org,
        )
        doc = frappe.get_doc("HD Ticket", self.ticket.name)
        if doc.status == "Open":
            doc.status = "Replied"
            doc.save(ignore_permissions=True)
        doc = frappe.get_doc("HD Ticket", self.ticket.name)
        doc.status = "Open"
        on_ticket_event(doc, "on_update")
        self.assertEqual(
            frappe.db.get_value("HD Ticket", self.ticket.name, "priority"),
            "High",
        )

    def test_create_automation_sets_priority(self):
        save_ticket_automation(
            label="High on create",
            trigger_event="create",
            set_priority="High",
            cc_organization=self.org,
        )
        ticket = make_ticket(
            subject="New with automation",
            cc_organization=self.org,
            cc_project=self.project,
        )
        doc = frappe.get_doc("HD Ticket", ticket.name)
        on_ticket_event(doc, "after_insert")
        self.assertEqual(frappe.db.get_value("HD Ticket", ticket.name, "priority"), "High")

    def test_priority_change_automation_sets_status(self):
        save_ticket_automation(
            label="Resolve on high priority",
            trigger_event="priority_change",
            when_priority="High",
            set_status="Resolved",
            cc_organization=self.org,
        )
        doc = frappe.get_doc("HD Ticket", self.ticket.name)
        doc.priority = "High"
        on_ticket_event(doc, "on_update")
        self.assertEqual(
            frappe.db.get_value("HD Ticket", self.ticket.name, "status"),
            "Resolved",
        )

    def test_assign_automation_sets_priority(self):
        save_ticket_automation(
            label="High on assign",
            trigger_event="assign",
            set_priority="High",
            cc_organization=self.org,
        )
        on_ticket_assigned(self.ticket.name)
        self.assertEqual(
            frappe.db.get_value("HD Ticket", self.ticket.name, "priority"),
            "High",
        )

    def test_update_automation_sets_priority(self):
        save_ticket_automation(
            label="High on any update",
            trigger_event="update",
            set_priority="High",
            cc_organization=self.org,
        )
        doc = frappe.get_doc("HD Ticket", self.ticket.name)
        doc.subject = "Updated subject"
        on_ticket_event(doc, "on_update")
        self.assertEqual(
            frappe.db.get_value("HD Ticket", self.ticket.name, "priority"),
            "High",
        )

    def test_list_milestones(self):
        update_lifecycle_fields(self.ticket.name, {"milestone": "Sprint 42"})
        milestones = list_ticket_milestones()
        self.assertIn("Sprint 42", milestones)

    def test_dashboard_saved_report(self):
        saved = save_dashboard_report(
            label="Open count",
            metric="ticket_count",
            filters_json='{"status": "Open"}',
            cc_organization=self.org,
        )
        self.assertTrue(saved.get("name"))
        result = run_dashboard_report(saved["name"])
        self.assertEqual(result["metric"], "ticket_count")
        self.assertIsInstance(result["value"], int)
        values = get_dashboard_report_values()
        self.assertTrue(any(r["name"] == saved["name"] for r in values))
        delete_dashboard_report(saved["name"])
