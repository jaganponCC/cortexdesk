import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.tenant.login_access import should_allow_helpdesk_login, sync_user_login_access
from helpdesk.test_utils import (
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)


class TestLoginAccess(FrappeTestCase):
    def test_disabled_member_cannot_login(self):
        org = make_cc_organization("LoginAccessOrg", slug="login-access-org", email_domains="")
        project = make_cc_project("General", org)
        email = "login-disabled@example.com"
        if frappe.db.exists("User", email):
            frappe.delete_doc("User", email, force=1)

        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": "Disabled",
                "send_welcome_email": 0,
                "user_type": "Website User",
            }
        ).insert(ignore_permissions=True)
        user.add_roles("Customer")
        make_cc_project_member(project, user.name, "Customer")

        sync_user_login_access(user.name)
        self.assertTrue(should_allow_helpdesk_login(user.name))
        self.assertTrue(frappe.db.get_value("User", user.name, "enabled"))

        doc = frappe.get_doc("CC Project", project)
        doc.members[0].active = 0
        doc.save(ignore_permissions=True)
        sync_user_login_access(user.name)

        self.assertFalse(should_allow_helpdesk_login(user.name))
        self.assertFalse(frappe.db.get_value("User", user.name, "enabled"))

        frappe.delete_doc("User", user.name, force=1)
