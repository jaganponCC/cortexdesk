"""Assignee / watcher pickers must list every active CC Project Member."""

import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.tenant import can_edit_ticket_project, get_assignable_agents
from helpdesk.api.ticket import set_ticket_assignee
from helpdesk.api.ticket_builtin_fields import (
    ensure_org_builtin_fields,
    set_ticket_watchers,
    update_ticket_builtin_field,
)
from helpdesk.tenant.db_schema import physical_column_exists
from helpdesk.tenant.membership import ensure_user_role
from helpdesk.tenant.organizations import get_assignable_users_for_ticket
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    make_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
)


def _project_member_emails(project: str) -> set[str]:
    return {
        row.user
        for row in frappe.get_all(
            "CC Project Member",
            filters={"parent": project, "active": 1},
            fields=["user"],
        )
        if row.user
    }


def _assignable_emails(org: str, project: str, user: str | None = None) -> set[str]:
    kwargs = {"organization": org, "project": project}
    if user:
        kwargs["user"] = user
    return {
        row["user"]
        for row in get_assignable_users_for_ticket(**kwargs)
    }


class TestProjectMemberAssigneeWatchers(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("MemberScopeOrg", email_domains="")
        self.project_general = make_cc_project("General", self.org)
        self.project_maintenance = make_cc_project("Maintenance", self.org)

        self.platform_user = make_agent("platform.scope@test.com", "Platform User")
        self.agent_user = make_agent("agent.scope@test.com", "Agent User")
        self.developer_user = "developer.scope@test.com"
        self.customer_user = "customer.scope@test.com"

        for email, first in (
            (self.developer_user, "Developer"),
            (self.customer_user, "Customer"),
        ):
            if not frappe.db.exists("User", email):
                frappe.get_doc(
                    {
                        "doctype": "User",
                        "email": email,
                        "first_name": first,
                        "send_welcome_email": 0,
                    }
                ).insert(ignore_permissions=True)

        ensure_user_role(self.platform_user, "HD Platform Admin")
        ensure_user_role(self.platform_user, "Agent")

        make_cc_project_member(self.project_general, self.platform_user, "Agent")
        make_cc_project_member(self.project_general, self.agent_user, "Agent")
        make_cc_project_member(self.project_general, self.developer_user, "Developer")
        make_cc_project_member(self.project_general, self.customer_user, "Customer")

        make_cc_project_member(self.project_maintenance, self.platform_user, "Agent")
        make_cc_project_member(self.project_maintenance, self.customer_user, "Customer")

        ensure_org_builtin_fields(self.org)
        set_active_organization(self.org)
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_all_general_project_members_in_assignable_list(self):
        expected = _project_member_emails(self.project_general)
        assignable = _assignable_emails(self.org, self.project_general)
        self.assertEqual(assignable, expected)
        self.assertGreaterEqual(len(assignable), 4)

    def test_platform_admin_sees_all_project_members_not_only_self(self):
        frappe.set_user(self.platform_user)
        expected = _project_member_emails(self.project_general)
        assignable = _assignable_emails(self.org, self.project_general, user=self.platform_user)
        self.assertEqual(assignable, expected)
        self.assertIn(self.agent_user, assignable)
        self.assertIn(self.developer_user, assignable)
        self.assertIn(self.customer_user, assignable)

    def test_assignable_list_changes_with_project(self):
        general = _assignable_emails(self.org, self.project_general)
        maintenance = _assignable_emails(self.org, self.project_maintenance)
        self.assertIn(self.agent_user, general)
        self.assertNotIn(self.agent_user, maintenance)
        self.assertIn(self.customer_user, general)
        self.assertIn(self.customer_user, maintenance)

    def test_get_assignable_agents_api_matches_project_members(self):
        frappe.set_user(self.platform_user)
        rows = get_assignable_agents(
            organization=self.org,
            project=self.project_general,
        )
        api_users = {row["user"] for row in rows}
        self.assertEqual(api_users, _project_member_emails(self.project_general))

    def test_watchers_accept_all_project_members(self):
        if not physical_column_exists("HD Ticket", "notification_watchers"):
            self.skipTest("notification_watchers column not present")

        update_ticket_builtin_field(
            f"{self.org}-watchers",
            enabled=1,
            show_on_detail=1,
        )
        frappe.set_user(self.agent_user)
        ticket = make_ticket(
            subject="Watcher member scope",
            cc_organization=self.org,
            cc_project=self.project_general,
        )
        members = sorted(_project_member_emails(self.project_general))
        result = set_ticket_watchers(ticket.name, members)
        self.assertEqual(set(result["watchers"]), set(members))

    def test_can_edit_ticket_project_when_multiple_projects(self):
        frappe.set_user(self.platform_user)
        self.assertTrue(can_edit_ticket_project(self.platform_user, self.org))

    def test_no_assignables_without_project(self):
        self.assertEqual(
            get_assignable_users_for_ticket(self.org, project=None),
            [],
        )

    def test_ticket_has_at_most_one_assignee(self):
        frappe.set_user(self.agent_user)
        ticket = make_ticket(
            subject="Single assignee",
            cc_organization=self.org,
            cc_project=self.project_general,
        )
        set_ticket_assignee(ticket.name, self.agent_user)
        set_ticket_assignee(ticket.name, self.customer_user)

        assignees = frappe.get_all(
            "ToDo",
            filters={
                "reference_type": "HD Ticket",
                "reference_name": ticket.name,
                "status": "Open",
            },
            pluck="allocated_to",
        )
        self.assertEqual(len(assignees), 1)
        self.assertEqual(assignees[0], self.customer_user)
