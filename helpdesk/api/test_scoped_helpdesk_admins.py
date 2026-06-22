"""Tests for org-scoped Helpdesk admin listing."""

import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.tenant import (
    list_scoped_helpdesk_admins,
    update_scoped_helpdesk_admin_active,
)
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_organization_member,
)


class TestScopedHelpdeskAdmins(FrappeTestCase):
    def setUp(self):
        self.org_a = make_cc_organization("Admin List Org A", slug="admin-list-org-a")
        self.org_b = make_cc_organization("Admin List Org B", slug="admin-list-org-b")
        self.user = "scoped.admin@test.com"
        create_agent(self.user)
        make_cc_organization_member(self.org_a, self.user, "Agent")
        make_cc_organization_member(self.org_b, self.user, "Agent")
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_same_user_listed_once_per_organisation(self):
        rows = list_scoped_helpdesk_admins()
        matches = [row for row in rows if row["user"] == self.user]
        self.assertEqual(len(matches), 2)
        orgs = {row["organization"] for row in matches}
        self.assertEqual(orgs, {self.org_a, self.org_b})

    def test_active_toggle_is_scoped_to_one_organisation(self):
        update_scoped_helpdesk_admin_active(self.org_a, self.user, 0)
        rows = list_scoped_helpdesk_admins()
        by_org = {
            row["organization"]: row["is_active"]
            for row in rows
            if row["user"] == self.user
        }
        self.assertEqual(by_org[self.org_a], 0)
        self.assertEqual(by_org[self.org_b], 1)

    def test_duplicate_org_member_rows_are_deduped(self):
        org = frappe.get_doc("CC Organization", self.org_a)
        org.append(
            "members",
            {
                "user": self.user,
                "email": self.user,
                "member_role": "Agent",
                "active": 1,
            },
        )
        org.save(ignore_permissions=True)
        rows = list_scoped_helpdesk_admins()
        matches = [
            row for row in rows if row["user"] == self.user and row["organization"] == self.org_a
        ]
        self.assertEqual(len(matches), 1)
