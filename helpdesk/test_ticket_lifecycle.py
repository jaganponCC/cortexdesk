import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from helpdesk.api.ticket_lifecycle import (
    add_ticket_link,
    add_ticket_tag,
    bulk_update_tickets,
    get_lifecycle_context,
    get_ticket_time_summary,
    import_tickets_csv,
    list_tickets_for_hub,
    log_time,
    remove_ticket_tag,
    update_lifecycle_fields,
)
from helpdesk.patches.add_ticket_lifecycle_time_tracking import execute as add_lifecycle_fields
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
)


class TestTicketLifecycle(FrappeTestCase):
    def setUp(self):
        add_lifecycle_fields()
        self.org = make_cc_organization("LifecycleOrg", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "lifecycle.agent@test.com"
        create_agent(self.agent)
        make_cc_project_member(self.project, self.agent, "Agent")
        set_active_organization(self.org)
        frappe.set_user(self.agent)
        self.ticket = make_ticket(
            subject="Lifecycle ticket",
            cc_organization=self.org,
            cc_project=self.project,
        )
        self.ticket2 = make_ticket(
            subject="Second ticket",
            cc_organization=self.org,
            cc_project=self.project,
        )

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_list_tickets_for_hub_with_lifecycle_fields(self):
        rows = list_tickets_for_hub()
        self.assertIsInstance(rows, list)
        self.assertGreaterEqual(len(rows), 2)
        self.assertIn("due_date", rows[0])

    def test_update_lifecycle_fields(self):
        due = add_days(today(), 7)
        ctx = update_lifecycle_fields(
            self.ticket.name,
            {
                "due_date": due,
                "weight": 3,
                "health_status": "On Track",
                "is_confidential": 1,
                "time_estimate": 4.5,
            },
        )
        self.assertEqual(str(ctx["due_date"]), str(due))
        self.assertEqual(ctx["weight"], 3)
        self.assertEqual(ctx["health_status"], "On Track")
        self.assertEqual(ctx["is_confidential"], 1)
        self.assertEqual(ctx["time_estimate"], 4.5)

    def test_tags_and_links(self):
        add_ticket_tag(self.ticket.name, "billing")
        ctx = get_lifecycle_context(self.ticket.name)
        self.assertIn("billing", ctx["tags"])

        remove_ticket_tag(self.ticket.name, "billing")
        ctx = get_lifecycle_context(self.ticket.name)
        self.assertNotIn("billing", ctx["tags"])

        add_ticket_link(self.ticket.name, self.ticket2.name, "relates to")
        ctx = get_lifecycle_context(self.ticket.name)
        self.assertEqual(len(ctx["links"]), 1)
        self.assertEqual(ctx["links"][0]["target_ticket"], self.ticket2.name)

    def test_time_logging(self):
        update_lifecycle_fields(self.ticket.name, {"time_estimate": 2})
        log_time(self.ticket.name, 1.25, note="Investigation")
        summary = get_ticket_time_summary(self.ticket.name)
        self.assertEqual(summary["time_logged"], 1.25)
        self.assertEqual(summary["time_remaining"], 0.75)

    def test_bulk_update(self):
        result = bulk_update_tickets(
            [self.ticket.name, self.ticket2.name],
            status="Open",
            priority="High",
        )
        self.assertEqual(result["count"], 2)
        self.assertEqual(frappe.db.get_value("HD Ticket", self.ticket.name, "priority"), "High")

    def test_hierarchy_context(self):
        child = make_ticket(
            subject="Child ticket",
            cc_organization=self.org,
            cc_project=self.project,
            parent_ticket=self.ticket.name,
        )
        frappe.db.set_value("HD Ticket", child.name, "weight", 2)
        frappe.db.set_value("HD Ticket", self.ticket2.name, "parent_ticket", self.ticket.name)

        ctx = get_lifecycle_context(self.ticket.name)
        self.assertTrue(ctx["hierarchy"]["is_parent"])
        self.assertEqual(ctx["hierarchy"]["child_count"], 2)
        self.assertEqual(ctx["hierarchy"]["weight_total"], 2)
        self.assertEqual(len(ctx["sub_tasks"]), 2)

        child_ctx = get_lifecycle_context(self.ticket2.name)
        self.assertTrue(child_ctx["hierarchy"]["has_parent"])
        self.assertIsNotNone(child_ctx["parent_info"])
        self.assertEqual(child_ctx["parent_info"]["name"], self.ticket.name)

    def test_import_tickets_csv(self):
        csv_content = (
            "subject,status,priority,cc_project\n"
            f"Imported ticket one,Open,Medium,{self.project}\n"
            f"Imported ticket two,Open,Low,{self.project}\n"
        )
        file_doc = frappe.get_doc(
            {
                "doctype": "File",
                "file_name": "import-test.csv",
                "content": csv_content,
                "is_private": 1,
            }
        )
        file_doc.save(ignore_permissions=True)

        result = import_tickets_csv(file_doc.file_url)
        self.assertEqual(result["count"], 2)
        self.assertEqual(len(result["errors"]), 0)
        self.assertTrue(frappe.db.exists("HD Ticket", {"subject": "Imported ticket one"}))
