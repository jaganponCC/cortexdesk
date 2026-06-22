import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.tenant.permissions import (
    get_organization_filter_sql,
    ticket_organization_access,
)
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
)


class TestOrganizationPermissions(FrappeTestCase):
    def test_administrator_sees_cortexcraft_org_tickets_only(self):
        cortexcraft = make_cc_organization(
            "CortexCraft", slug="cortexcraft", email_domains=""
        )
        other_org = make_cc_organization("IsoAdmin", email_domains="")
        set_active_organization(None)
        frappe.set_user("Administrator")
        self.assertEqual(
            get_organization_filter_sql("Administrator"),
            frappe.db.escape(cortexcraft),
        )
        ticket_cc = make_ticket(subject="CC ticket", cc_organization=cortexcraft)
        ticket_other = make_ticket(subject="Other org", cc_organization=other_org)
        doc_cc = frappe.get_doc("HD Ticket", ticket_cc)
        doc_other = frappe.get_doc("HD Ticket", ticket_other)
        self.assertTrue(ticket_organization_access(doc_cc, "Administrator"))
        self.assertFalse(ticket_organization_access(doc_other, "Administrator"))

    def test_agent_cannot_see_other_org_ticket(self):
        org_a = make_cc_organization("IsoA", email_domains="")
        org_b = make_cc_organization("IsoB", email_domains="")
        project_a = make_cc_project("PA", org_a)
        user = "iso_agent@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Iso",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        for role in ("Agent",):
            if not frappe.db.exists("Has Role", {"parent": user, "role": role}):
                frappe.get_doc(
                    {"doctype": "Has Role", "parent": user, "role": role}
                ).insert(ignore_permissions=True)
        make_cc_project_member(project_a, user, "Agent")

        ticket_b = make_ticket(subject="Other org", cc_organization=org_b)
        frappe.set_user(user)
        doc = frappe.get_doc("HD Ticket", ticket_b)
        self.assertFalse(ticket_organization_access(doc, user))
        self.assertEqual(get_organization_filter_sql(user), frappe.db.escape(org_a))

    def test_platform_admin_can_write_workspace_ticket_without_project_membership(self):
        from helpdesk.tenant.membership import ensure_user_role

        org = make_cc_organization("PlatformWriteOrg", email_domains="")
        make_cc_project("General", org)
        other_project = make_cc_project("Other", org)
        user = "platform_write@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Platform",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        ensure_user_role(user, "HD Platform Admin")
        ensure_user_role(user, "Agent")

        frappe.set_user(user)
        set_active_organization(org)

        ticket = make_ticket(
            subject="Other project ticket",
            cc_organization=org,
            cc_project=other_project,
        )
        doc = frappe.get_doc("HD Ticket", ticket)
        self.assertTrue(ticket_organization_access(doc, user, ptype="write"))

    def test_platform_admin_needs_workspace_for_org_filter(self):
        org = make_cc_organization("IsoPlatform", email_domains="")
        user = "platform_iso@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Platform",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        if not frappe.db.exists("Has Role", {"parent": user, "role": "HD Platform Admin"}):
            frappe.get_doc(
                {
                    "doctype": "Has Role",
                    "parent": user,
                    "role": "HD Platform Admin",
                }
            ).insert(ignore_permissions=True)

        frappe.set_user(user)
        set_active_organization(None)
        self.assertEqual(get_organization_filter_sql(user), "__no_org__")

        set_active_organization(org)
        self.assertEqual(
            get_organization_filter_sql(user), frappe.db.escape(org)
        )

    def test_agent_can_read_cortexcraft_ticket_but_not_write(self):
        cortexcraft = make_cc_organization(
            "CortexCraft", slug="cortexcraft", email_domains=""
        )
        tenant_org = make_cc_organization("TenantPerm", email_domains="")
        tenant_project = make_cc_project("TPerm", tenant_org)
        cc_project = make_cc_project("CCPerm", cortexcraft)
        user = "tenant_agent_perm@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Tenant",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        for role in ("Agent",):
            if not frappe.db.exists("Has Role", {"parent": user, "role": role}):
                frappe.get_doc(
                    {"doctype": "Has Role", "parent": user, "role": role}
                ).insert(ignore_permissions=True)
        make_cc_project_member(tenant_project, user, "Agent")
        make_cc_project_member(cc_project, user, "Agent")
        set_active_organization(tenant_org)

        ticket_cc = make_ticket(
            subject="System ticket",
            cc_organization=cortexcraft,
            cc_routed_from_organization=tenant_org,
        )
        doc = frappe.get_doc("HD Ticket", ticket_cc)
        frappe.set_user(user)
        self.assertTrue(ticket_organization_access(doc, user, ptype="read"))
        self.assertFalse(ticket_organization_access(doc, user, ptype="write"))

    def test_agent_can_write_cortexcraft_ticket_when_assigned(self):
        cortexcraft = make_cc_organization(
            "CortexCraft", slug="cortexcraft", email_domains=""
        )
        tenant_org = make_cc_organization("TenantAssign", email_domains="")
        tenant_project = make_cc_project("TAssign", tenant_org)
        user = "assigned_agent@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Assigned",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        for role in ("Agent",):
            if not frappe.db.exists("Has Role", {"parent": user, "role": role}):
                frappe.get_doc(
                    {"doctype": "Has Role", "parent": user, "role": role}
                ).insert(ignore_permissions=True)
        make_cc_project_member(tenant_project, user, "Agent")
        set_active_organization(tenant_org)

        ticket_cc = make_ticket(subject="Assigned system ticket", cc_organization=cortexcraft)
        doc = frappe.get_doc("HD Ticket", ticket_cc)
        doc._assign = frappe.as_json([user])
        frappe.set_user(user)
        self.assertTrue(ticket_organization_access(doc, user, ptype="write"))

    def test_routed_ticket_in_list_filters(self):
        from helpdesk.tenant.list_filters import merge_ticket_list_filters

        tenant_org = make_cc_organization("RoutedListOrg", email_domains="")
        cortexcraft = make_cc_organization(
            "CortexCraft", slug="cortexcraft", email_domains=""
        )
        user = "routed_list_agent@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Routed",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        if not frappe.db.exists("Has Role", {"parent": user, "role": "Agent"}):
            frappe.get_doc(
                {"doctype": "Has Role", "parent": user, "role": "Agent"}
            ).insert(ignore_permissions=True)
        project = make_cc_project("RoutedP", tenant_org)
        make_cc_project_member(project, user, "Agent")
        set_active_organization(tenant_org)
        frappe.set_user(user)

        local_ticket = make_ticket(subject="Local", cc_organization=tenant_org)
        routed_ticket = make_ticket(
            subject="With admin",
            cc_organization=cortexcraft,
            cc_routed_from_organization=tenant_org,
        )
        other_ticket = make_ticket(subject="Other org", cc_organization=cortexcraft)

        filters = merge_ticket_list_filters([], user)
        names = frappe.get_list("HD Ticket", filters=filters, pluck="name")
        self.assertIn(local_ticket, names)
        self.assertIn(routed_ticket, names)
        self.assertNotIn(other_ticket, names)

    def test_agent_in_cortexcraft_workspace_can_write_project_ticket(self):
        cortexcraft = make_cc_organization(
            "CortexCraft", slug="cortexcraft", email_domains=""
        )
        cc_project = make_cc_project("Support", cortexcraft)
        user = "cortexcraft_agent@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "CC",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        for role in ("Agent",):
            if not frappe.db.exists("Has Role", {"parent": user, "role": role}):
                frappe.get_doc(
                    {"doctype": "Has Role", "parent": user, "role": role}
                ).insert(ignore_permissions=True)
        make_cc_project_member(cc_project, user, "Agent")
        set_active_organization(cortexcraft)

        ticket = make_ticket(
            subject="Project scoped",
            cc_organization=cortexcraft,
            cc_project=cc_project,
        )
        doc = frappe.get_doc("HD Ticket", ticket)
        frappe.set_user(user)
        self.assertTrue(ticket_organization_access(doc, user, ptype="read"))
        self.assertTrue(ticket_organization_access(doc, user, ptype="write"))

    def test_project_member_sees_ticket_after_project_assigned_with_team_restrict(self):
        org = make_cc_organization("ProjectVisOrg", email_domains="")
        project_a = make_cc_project("Alpha", org)
        project_b = make_cc_project("Beta", org)
        user = "project_vis_agent@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Project",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        if not frappe.db.exists("Has Role", {"parent": user, "role": "Agent"}):
            frappe.get_doc(
                {"doctype": "Has Role", "parent": user, "role": "Agent"}
            ).insert(ignore_permissions=True)
        make_cc_project_member(project_a, user, "Agent")
        set_active_organization(org)
        frappe.db.set_single_value("HD Settings", "restrict_tickets_by_agent_group", 1)

        ticket = make_ticket(
            subject="Project scoped ticket",
            cc_organization=org,
            cc_project=project_a,
        )
        doc = frappe.get_doc("HD Ticket", ticket)
        frappe.set_user(user)
        self.assertTrue(frappe.has_permission("HD Ticket", "read", doc))
        self.assertTrue(frappe.has_permission("HD Ticket", "write", doc))

        other = make_ticket(
            subject="Other project ticket",
            cc_organization=org,
            cc_project=project_b,
        )
        other_doc = frappe.get_doc("HD Ticket", other)
        self.assertFalse(frappe.has_permission("HD Ticket", "read", other_doc))

        from helpdesk.tenant.permissions import get_agent_ticket_list_sql

        names = frappe.db.sql_list(
            f"SELECT name FROM `tabHD Ticket` WHERE {get_agent_ticket_list_sql(user)}"
        )
        self.assertIn(ticket, names)
        self.assertNotIn(other, names)

    def test_project_member_sees_ticket_after_project_assigned_with_team_restrict(self):
        org = make_cc_organization("ProjectVisOrg", email_domains="")
        project_a = make_cc_project("Alpha", org)
        project_b = make_cc_project("Beta", org)
        user = "project_vis_agent@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Project",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        if not frappe.db.exists("Has Role", {"parent": user, "role": "Agent"}):
            frappe.get_doc(
                {"doctype": "Has Role", "parent": user, "role": "Agent"}
            ).insert(ignore_permissions=True)
        make_cc_project_member(project_a, user, "Agent")
        set_active_organization(org)
        frappe.db.set_single_value("HD Settings", "restrict_tickets_by_agent_group", 1)

        ticket = make_ticket(
            subject="Project scoped ticket",
            cc_organization=org,
            cc_project=project_a,
        )
        doc = frappe.get_doc("HD Ticket", ticket)
        frappe.set_user(user)
        self.assertTrue(frappe.has_permission("HD Ticket", "read", doc))
        self.assertTrue(frappe.has_permission("HD Ticket", "write", doc))

        other = make_ticket(
            subject="Other project ticket",
            cc_organization=org,
            cc_project=project_b,
        )
        other_doc = frappe.get_doc("HD Ticket", other)
        self.assertFalse(frappe.has_permission("HD Ticket", "read", other_doc))

        from helpdesk.tenant.permissions import get_agent_ticket_list_sql

        names = frappe.db.sql_list(
            f"SELECT name FROM `tabHD Ticket` WHERE {get_agent_ticket_list_sql(user)}"
        )
        self.assertIn(ticket, names)
        self.assertNotIn(other, names)
