import frappe
from frappe.tests.utils import FrappeTestCase
from unittest.mock import patch

from helpdesk.tenant.host import (
    get_organization_by_slug,
    parse_workspace_slug_from_host,
    resolve_workspace_slug,
    sync_workspace_session_from_host,
    user_may_access_workspace_host,
)
from helpdesk.tenant.session import (
    ensure_agent_workspace,
    get_session_organization,
    set_active_organization,
)
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)


class TestWorkspaceHost(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("HostTest Org", slug="hosttest", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "host.agent@test.com"
        create_agent(self.agent)
        make_cc_project_member(self.project, self.agent, "Agent")

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_parse_workspace_slug_from_host(self):
        self.assertEqual(
            parse_workspace_slug_from_host("hosttest.cortexdesk.localhost"),
            "hosttest",
        )
        self.assertEqual(
            parse_workspace_slug_from_host("hosttest.helpdesk.localhost"),
            "hosttest",
        )
        self.assertEqual(
            parse_workspace_slug_from_host("firecontrol.cortexdesk.cortexcraft.com"),
            "firecontrol",
        )
        self.assertEqual(
            parse_workspace_slug_from_host("firecontrol.helpdesk.cortexcraft.com"),
            "firecontrol",
        )
        self.assertIsNone(parse_workspace_slug_from_host("cortexdesk.localhost"))
        self.assertIsNone(parse_workspace_slug_from_host("helpdesk.localhost"))
        self.assertIsNone(parse_workspace_slug_from_host("cortexdesk.cortexcraft.com"))
        self.assertIsNone(parse_workspace_slug_from_host("tickets.cortexcraft.com"))

    def test_get_organization_by_slug(self):
        row = get_organization_by_slug("hosttest")
        self.assertEqual(row.name, self.org)

    def test_resolve_workspace_slug_prefers_host_over_query(self):
        frappe.form_dict["workspace"] = "other-default"
        with patch(
            "helpdesk.tenant.host.parse_workspace_slug_from_host",
            return_value="hosttest",
        ):
            self.assertEqual(resolve_workspace_slug(), "hosttest")
        frappe.form_dict.pop("workspace", None)

    def test_sync_workspace_session_from_host(self):
        frappe.set_user(self.agent)
        with patch(
            "helpdesk.tenant.host.parse_workspace_slug_from_host",
            return_value="hosttest",
        ):
            org = sync_workspace_session_from_host(self.agent)
            self.assertEqual(org, self.org)
            self.assertEqual(get_session_organization(self.agent), self.org)

    def test_user_may_access_workspace_host(self):
        self.assertTrue(user_may_access_workspace_host(self.agent, self.org))
        self.assertFalse(user_may_access_workspace_host("nobody@test.com", self.org))

    def test_org_roster_grants_host_access_without_project(self):
        from helpdesk.test_utils import make_cc_organization_member

        roster_only = "roster.only@test.com"
        create_agent(roster_only)
        other = make_cc_organization("Roster Host Org", slug="roster-host", email_domains="")
        make_cc_organization_member(other, roster_only, "Customer")
        self.assertTrue(user_may_access_workspace_host(roster_only, other))

    def test_ensure_agent_workspace_prefers_host_over_default_org(self):
        other = make_cc_organization("Other Default Org", slug="other-default")
        frappe.set_user(self.agent)
        set_active_organization(other)
        with patch(
            "helpdesk.tenant.host.parse_workspace_slug_from_host",
            return_value="hosttest",
        ):
            org = ensure_agent_workspace(self.agent)
            self.assertEqual(org, self.org)
            self.assertEqual(get_session_organization(self.agent), self.org)
