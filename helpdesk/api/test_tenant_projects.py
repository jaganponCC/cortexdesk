import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.tenant import get_project, list_projects
from helpdesk.test_utils import (
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)
from helpdesk.tenant.session import set_active_organization


class TestTenantProjects(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("ProjectsScopeOrg", email_domains="")
        self.project_a = make_cc_project("Alpha", self.org)
        self.project_b = make_cc_project("Beta", self.org)
        self.member_user = "project.member@scope.test"
        self.outsider = "project.outsider@scope.test"
        for email in (self.member_user, self.outsider):
            if not frappe.db.exists("User", email):
                frappe.get_doc(
                    {
                        "doctype": "User",
                        "email": email,
                        "first_name": "Test",
                        "send_welcome_email": 0,
                    }
                ).insert(ignore_permissions=True)
        make_cc_project_member(self.project_a, self.member_user, "Developer")
        set_active_organization(self.org)

    def test_list_projects_scoped_to_membership_for_non_admin(self):
        frappe.set_user(self.member_user)
        rows = list_projects(organization=self.org)
        names = {row["name"] for row in rows}
        self.assertEqual(names, {self.project_a})
        self.assertNotIn(self.project_b, names)

    def test_get_project_allows_project_member_read_only(self):
        frappe.set_user(self.member_user)
        detail = get_project(project=self.project_a)
        self.assertEqual(detail["name"], self.project_a)
        self.assertTrue(detail["members"])

    def test_get_project_denies_outsider(self):
        frappe.set_user(self.outsider)
        with self.assertRaises(frappe.PermissionError):
            get_project(project=self.project_a)
