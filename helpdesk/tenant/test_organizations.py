import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.tenant.customer import get_customer_parent_organization
from helpdesk.tenant.organizations import (
    can_include_cortexcraft_assignees,
    get_assignable_agent_users_for_ticket,
    get_assignable_users_for_ticket,
)
from helpdesk.test_utils import (
    make_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)


class TestOrganizationAgents(FrappeTestCase):
    def test_assignable_agents_scoped_to_ticket_org_only(self):
        cortexcraft = make_cc_organization(
            "CortexCraft", slug="cortexcraft", email_domains=""
        )
        tenant_org = make_cc_organization("TenantOrg", email_domains="")
        tenant_project = make_cc_project("TP1", tenant_org)
        cc_project = make_cc_project("CC1", cortexcraft)

        tenant_agent = make_agent("tenant_agent@example.com", "Tenant Agent")
        cc_agent = make_agent("cc_agent@example.com", "CC Agent")
        make_cc_project_member(tenant_project, tenant_agent, "Agent")
        make_cc_project_member(cc_project, cc_agent, "Agent")

        users = get_assignable_agent_users_for_ticket(
            tenant_org, user="Administrator"
        )
        self.assertIn(tenant_agent, users)
        self.assertNotIn(cc_agent, users)

    def test_tenant_agent_cannot_assign_cortexcraft_agents(self):
        cortexcraft = make_cc_organization(
            "CortexCraft", slug="cortexcraft", email_domains=""
        )
        tenant_org = make_cc_organization("TenantOnly", email_domains="")
        tenant_project = make_cc_project("TOnly", tenant_org)
        cc_project = make_cc_project("CCOnly", cortexcraft)
        tenant_agent = make_agent("only_tenant_agent@example.com", "Tenant Agent")
        cc_agent = make_agent("hidden_cc_agent@example.com", "CC Agent")
        make_cc_project_member(tenant_project, tenant_agent, "Agent")
        make_cc_project_member(cc_project, cc_agent, "Agent")

        users = get_assignable_agent_users_for_ticket(
            tenant_org, user=tenant_agent
        )
        self.assertIn(tenant_agent, users)
        self.assertNotIn(cc_agent, users)
        self.assertFalse(can_include_cortexcraft_assignees(tenant_agent))

    def test_assignable_users_limited_to_selected_project_members(self):
        org = make_cc_organization("DevOrg", email_domains="")
        ticket_project = make_cc_project("General", org)
        other_project = make_cc_project("Platform", org)
        developer = "dev_other_proj@example.com"
        if not frappe.db.exists("User", developer):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": developer,
                    "first_name": "Dev",
                    "send_welcome_email": 0,
                    "user_type": "Website User",
                }
            ).insert(ignore_permissions=True)
        from helpdesk.tenant.membership import ensure_hd_agent_record, ensure_user_role

        ensure_user_role(developer, "Developer")
        ensure_hd_agent_record(developer, agent_name="Dev User", ensure_agent_role=False)
        make_cc_project_member(other_project, developer, "Developer")

        rows = get_assignable_users_for_ticket(
            org, project=ticket_project, user="Administrator"
        )
        users = {row["user"] for row in rows}
        self.assertNotIn(developer, users)

        make_cc_project_member(ticket_project, developer, "Developer")
        rows = get_assignable_users_for_ticket(
            org, project=ticket_project, user="Administrator"
        )
        users = {row["user"] for row in rows}
        self.assertIn(developer, users)

    def test_assignable_users_include_customer_and_developer(self):
        org = make_cc_organization("AssignOrg", email_domains="")
        project = make_cc_project("AssignP", org)
        agent = make_agent("assign_agent@example.com", "Assign Agent")
        customer = "assign_customer@example.com"
        developer = "assign_dev@example.com"
        for email, first in ((customer, "Cust"), (developer, "Dev")):
            if not frappe.db.exists("User", email):
                frappe.get_doc(
                    {
                        "doctype": "User",
                        "email": email,
                        "first_name": first,
                        "send_welcome_email": 0,
                        "user_type": "Website User",
                    }
                ).insert(ignore_permissions=True)
        make_cc_project_member(project, agent, "Agent")
        make_cc_project_member(project, customer, "Customer")
        make_cc_project_member(project, developer, "Developer")

        rows = get_assignable_users_for_ticket(org, project=project)
        by_name = {row["name"]: row["member_role"] for row in rows}

        self.assertEqual(by_name[agent], "Agent")
        self.assertEqual(by_name[customer], "Customer")
        self.assertEqual(by_name[developer], "Developer")

    def test_customer_parent_org_excludes_cortexcraft_when_tenant_exists(self):
        cortexcraft = make_cc_organization(
            "CortexCraft", slug="cortexcraft", email_domains=""
        )
        tenant_org = make_cc_organization("CustomerHome", email_domains="")
        tenant_project = make_cc_project("CustP", tenant_org)
        cc_project = make_cc_project("CustCC", cortexcraft)
        user = "portal_customer@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Portal",
                    "send_welcome_email": 0,
                    "user_type": "Website User",
                }
            ).insert(ignore_permissions=True)
        make_cc_project_member(tenant_project, user, "Customer")
        make_cc_project_member(cc_project, user, "Customer")

        self.assertEqual(get_customer_parent_organization(user), tenant_org)
