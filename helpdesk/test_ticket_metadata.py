import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.ticket_metadata import (
    create_scoped_ticket_priority,
    create_scoped_ticket_status,
    create_scoped_ticket_type,
    delete_ticket_priority,
    delete_ticket_status,
    delete_ticket_type,
    get_scoped_ticket_priorities,
    get_scoped_ticket_statuses,
    get_scoped_ticket_types,
    update_ticket_priority,
    update_ticket_type,
)
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)


class TestTicketMetadata(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("MetadataOrg", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "metadata.agent@test.com"
        create_agent(self.agent)
        make_cc_project_member(self.project, self.agent, "Agent")
        set_active_organization(self.org)
        frappe.set_user(self.agent)

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_scoped_status_crud(self):
        created = create_scoped_ticket_status(
            {
                "label_agent": "E2E Status",
                "label_customer": "E2E Status",
                "category": "Open",
                "color": "Blue",
                "order": 99,
                "enabled": 1,
            }
        )
        self.assertEqual(created["name"], "E2E Status")

        names = [row["name"] for row in get_scoped_ticket_statuses()]
        self.assertIn("E2E Status", names)

        delete_ticket_status("E2E Status")
        names_after = [row["name"] for row in get_scoped_ticket_statuses()]
        self.assertNotIn("E2E Status", names_after)

    def test_scoped_priority_crud(self):
        created = create_scoped_ticket_priority(
            {
                "name": "E2E Priority",
                "integer_value": 42,
                "description": "Workspace priority",
                "disabled": 0,
            }
        )
        self.assertEqual(created["name"], "E2E Priority")

        names = [row["name"] for row in get_scoped_ticket_priorities()]
        self.assertIn("E2E Priority", names)

        updated = update_ticket_priority(
            "E2E Priority",
            {"name": "E2E Priority Updated", "integer_value": 43, "disabled": 0},
        )
        self.assertEqual(updated["name"], "E2E Priority Updated")

        delete_ticket_priority("E2E Priority Updated")
        names_after = [row["name"] for row in get_scoped_ticket_priorities()]
        self.assertNotIn("E2E Priority Updated", names_after)

    def test_scoped_issue_type_crud(self):
        create_scoped_ticket_priority(
            {
                "name": "Type Priority",
                "integer_value": 10,
                "description": "For issue type test",
                "disabled": 0,
            }
        )

        created = create_scoped_ticket_type(
            {
                "name": "E2E Issue Type",
                "description": "Workspace issue type",
                "priority": "Type Priority",
                "disabled": 0,
            }
        )
        self.assertEqual(created["name"], "E2E Issue Type")

        names = [row["name"] for row in get_scoped_ticket_types()]
        self.assertIn("E2E Issue Type", names)

        updated = update_ticket_type(
            "E2E Issue Type",
            {
                "name": "E2E Issue Type Updated",
                "description": "Updated",
                "priority": "Type Priority",
                "disabled": 0,
            },
        )
        self.assertEqual(updated["name"], "E2E Issue Type Updated")

        delete_ticket_type("E2E Issue Type Updated")
        names_after = [row["name"] for row in get_scoped_ticket_types()]
        self.assertNotIn("E2E Issue Type Updated", names_after)
