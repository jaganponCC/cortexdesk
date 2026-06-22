import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import today

from helpdesk.api.dashboard import get_dashboard_overview
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
)


class TestDashboardOverview(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("DashOverview Org", slug="dashoverview", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "dash.overview@test.com"
        create_agent(self.agent)
        make_cc_project_member(self.project, self.agent, "Agent")
        frappe.set_user(self.agent)
        set_active_organization(self.org)

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_overview_returns_kpis_and_charts(self):
        make_ticket(
            subject="Open ticket",
            cc_organization=self.org,
            cc_project=self.project,
            status="Open",
        )
        make_ticket(
            subject="Due today",
            cc_organization=self.org,
            cc_project=self.project,
            status="Open",
            due_date=today(),
        )

        data = get_dashboard_overview({})
        self.assertIn("kpis", data)
        self.assertIn("charts", data)
        self.assertEqual(len(data["kpis"]), 5)
        self.assertEqual(len(data["charts"]), 3)

        keys = {row["key"] for row in data["kpis"]}
        self.assertEqual(
            keys,
            {"due_today", "open", "on_hold", "unassigned", "watching"},
        )

        open_kpi = next(row for row in data["kpis"] if row["key"] == "open")
        self.assertGreaterEqual(open_kpi["value"], 2)

        chart_types = {chart["type"] for chart in data["charts"]}
        self.assertIn("donut", chart_types)
        self.assertIn("horizontal_bar", chart_types)
