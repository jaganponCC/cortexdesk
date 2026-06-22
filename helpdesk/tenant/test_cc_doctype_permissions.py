import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.tenant.cc_doctype_permissions import cc_project_permission_query
from helpdesk.tenant.membership import ensure_user_role, get_projects_for_ticket_creation
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import make_cc_organization, make_cc_project, make_cc_project_member


class TestCCDocTypePermissions(FrappeTestCase):
    def setUp(self):
        self.platform_user = "test_platform_admin@tenancy.test"
        if not frappe.db.exists("User", self.platform_user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": self.platform_user,
                    "first_name": "Platform",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        ensure_user_role(self.platform_user, "HD Platform Admin")
        frappe.db.commit()

    def test_platform_admin_project_query_scoped_to_workspace(self):
        firecontrol = make_cc_organization("PermFireOrg", slug="perm-fire")
        cortexcraft = frappe.db.get_value(
            "CC Organization", {"slug": "cortexcraft", "active": 1}, "name"
        ) or make_cc_organization("PermCortexOrg", slug="perm-cortex")
        make_cc_project("General", firecontrol)
        make_cc_project("AdminGeneral", cortexcraft)

        frappe.set_user(self.platform_user)
        set_active_organization(firecontrol)

        query = cc_project_permission_query(self.platform_user)
        self.assertIn(
            f"`tabCC Project`.cc_organization = {frappe.db.escape(firecontrol)}", query
        )
        self.assertNotIn(cortexcraft, query)

    def test_platform_admin_ticket_projects_include_all_workspace_projects(self):
        org = make_cc_organization("PermTicketOrg", slug="perm-ticket")
        general = make_cc_project("General", org)
        platform = make_cc_project("Platform", org)
        make_cc_project_member(general, self.platform_user, "Agent")

        frappe.set_user(self.platform_user)
        set_active_organization(org)

        names = {p["name"] for p in get_projects_for_ticket_creation(self.platform_user)}
        self.assertIn(general, names)
        self.assertIn(platform, names)
