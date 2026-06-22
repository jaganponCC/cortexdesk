import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.customer_portal import create_my_ticket, list_my_tickets
from helpdesk.api.ticket_lifecycle import get_lifecycle_context, update_lifecycle_fields
from helpdesk.patches.add_phase2_planning_fields import execute as add_planning_fields
from helpdesk.patches.add_ticket_lifecycle_time_tracking import execute as add_lifecycle_fields
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
)


class TestPhase2Remaining(FrappeTestCase):
    def setUp(self):
        add_lifecycle_fields()
        add_planning_fields()
        self.org = make_cc_organization("P2Org", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "p2.agent@test.com"
        create_agent(self.agent)
        make_cc_project_member(self.project, self.agent, "Agent")
        set_active_organization(self.org)
        frappe.set_user(self.agent)

        self.parent = make_ticket(
            subject="Parent ticket",
            cc_organization=self.org,
            cc_project=self.project,
        )
        self.child = make_ticket(
            subject="Child ticket",
            cc_organization=self.org,
            cc_project=self.project,
        )

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_milestone_and_parent_ticket(self):
        update_lifecycle_fields(
            self.child.name,
            {"milestone": "Release 1.0", "parent_ticket": self.parent.name},
        )
        ctx = get_lifecycle_context(self.parent.name)
        self.assertEqual(len(ctx["sub_tasks"]), 1)
        self.assertEqual(ctx["sub_tasks"][0]["name"], self.child.name)

        parent_ctx = get_lifecycle_context(self.child.name)
        self.assertEqual(parent_ctx["milestone"], "Release 1.0")
        self.assertEqual(parent_ctx["parent_ticket"], self.parent.name)

    def test_customer_portal_create_and_list(self):
        customer = "portal.customer@test.com"
        if not frappe.db.exists("User", customer):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": customer,
                    "first_name": "Portal",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        frappe.get_doc("User", customer).add_roles("Customer")
        make_cc_project_member(self.project, customer, "Customer")
        frappe.set_user(customer)

        created = create_my_ticket("Portal issue", "Need help")
        self.assertTrue(created.get("name"))
        rows = list_my_tickets()
        self.assertTrue(any(r["name"] == created["name"] for r in rows))
