import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.dashboard import get_csat_analytics
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_team,
    make_ticket,
)


class TestCsatAnalytics(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("Csat Org", slug="csatorg", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "csat.analytics@test.com"
        create_agent(self.agent)
        make_cc_project_member(self.project, self.agent, "Agent")
        frappe.set_user(self.agent)
        set_active_organization(self.org)

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_csat_analytics_returns_breakdown(self):
        make_team("Csat Support Team")
        make_ticket(
            subject="Great support",
            cc_organization=self.org,
            cc_project=self.project,
            status="Resolved",
            agent_group="Csat Support Team",
            feedback_rating=1.0,
        )
        make_ticket(
            subject="Poor experience",
            cc_organization=self.org,
            cc_project=self.project,
            status="Resolved",
            agent_group="Csat Support Team",
            feedback_rating=0.2,
        )

        data = get_csat_analytics({})
        self.assertIn("summary", data)
        self.assertIn("by_team", data)
        self.assertIn("by_type", data)
        self.assertIn("low_scores", data)

        self.assertGreaterEqual(data["summary"]["rated_count"], 2)
        self.assertGreater(data["summary"]["avg_rating"], 0)
        self.assertTrue(data["by_team"])
        self.assertTrue(data["low_scores"])

        low = data["low_scores"][0]
        self.assertLessEqual(low["stars"], 2)
