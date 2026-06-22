import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.tenant.membership import (
    get_user_projects,
    resolve_scope_for_new_ticket,
    user_can_manage_projects,
)
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)


class TestMembership(FrappeTestCase):
    def test_ticket_creation_requires_project_membership(self):
        org = make_cc_organization("AcmeOrg", email_domains="")
        project = make_cc_project("Alpha", org)
        user = "test_project_user@anymail.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Test",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        make_cc_project_member(project, user, "Customer")

        org_id, project_id = resolve_scope_for_new_ticket(
            user,
            explicit_project=project,
        )
        self.assertEqual(org_id, org)
        self.assertEqual(project_id, project)

    def test_user_projects_ignore_email_domain(self):
        org = make_cc_organization("BetaOrg", email_domains="only.com")
        project = make_cc_project("P1", org)
        user = "outsider@otherdomain.org"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Outsider",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        make_cc_project_member(project, user, "Agent")
        self.assertIn(project, get_user_projects(user))

    def test_platform_admin_uses_active_org_projects(self):
        org = make_cc_organization("GammaOrg", email_domains="")
        project = make_cc_project("G1", org)
        set_active_organization(org)
        projects = get_user_projects("Administrator", org)
        self.assertIn(project, projects)

    def test_project_management_requires_admin_member_role(self):
        org = make_cc_organization("ProjPermOrg", email_domains="")
        project = make_cc_project("P1", org)
        admin_user = "proj_admin@anymail.com"
        tech_user = "proj_tech@anymail.com"
        for email, role in ((admin_user, "Agent"), (tech_user, "Developer")):
            if not frappe.db.exists("User", email):
                frappe.get_doc(
                    {
                        "doctype": "User",
                        "email": email,
                        "first_name": role,
                        "send_welcome_email": 0,
                    }
                ).insert(ignore_permissions=True)
            make_cc_project_member(project, email, role)
        self.assertTrue(user_can_manage_projects(admin_user, org))
        self.assertFalse(user_can_manage_projects(tech_user, org))
