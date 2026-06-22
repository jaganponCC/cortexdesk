import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.ticket_views import (
    delete_ticket_view,
    get_view_list_filters,
    list_ticket_views,
    resolve_ticket_filters,
    save_ticket_view,
)
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)


class TestTicketViews(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("ViewsOrg", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "views.agent@test.com"
        create_agent(self.agent)
        make_cc_project_member(self.project, self.agent, "Agent")
        set_active_organization(self.org)
        frappe.set_user(self.agent)

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_list_includes_public_standard_views(self):
        views = list_ticket_views()
        names = {v["name"] for v in views}
        self.assertTrue(names & {"STD-VIEW-KANBAN", "STD-VIEW-SLA-ALERTS"})

    def test_resolve_ticket_filters(self):
        resolved = resolve_ticket_filters(
            [["priority", "=", "High"], ["status_category", "=", "Open"]]
        )
        keys = {row[0] for row in resolved}
        self.assertIn("priority", keys)
        self.assertIn("status_category", keys)

    def test_save_and_resolve_view_filters(self):
        created = save_ticket_view(
            label="E2E Open High",
            filters={"priority": "High", "status_category": "Open"},
        )
        self.assertTrue(created["name"])

        resolved = get_view_list_filters(created["name"])
        filter_keys = {f[0] for f in resolved["filters"]}
        self.assertIn("priority", filter_keys)
        self.assertIn("status_category", filter_keys)

        views = list_ticket_views()
        self.assertIn(created["name"], {v["name"] for v in views})

    def test_delete_saved_view(self):
        created = save_ticket_view(label="Temp View", filters={"status": "Open"})
        delete_ticket_view(created["name"])
        views = list_ticket_views()
        self.assertNotIn(created["name"], {v["name"] for v in views})
