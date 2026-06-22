import json

import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.dashboard import get_platform_dashboard_overview
from helpdesk.api.ticket_builtin_fields import (
    BUILTIN_FIELD_CATALOG,
    DEFAULT_ORG_BUILTIN_FIELDS,
    apply_create_side_effects,
    create_scoped_ticket_builtin_field,
    delete_ticket_builtin_field,
    ensure_org_builtin_fields,
    get_scoped_ticket_builtin_fields,
    get_ticket_builtin_schema,
    get_ticket_watchers,
    list_ticket_builtin_fields_for_settings,
    set_ticket_watchers,
    update_ticket_builtin_field,
    validate_ticket_builtin_values,
)
from helpdesk.helpdesk.doctype.hd_ticket.api import new as create_ticket_new
from helpdesk.tenant.db_schema import physical_column_exists
from helpdesk.tenant.organizations import get_assignable_users_for_ticket
from helpdesk.tenant.session import set_active_organization
from helpdesk.tenant.membership import apply_member_role_to_user
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
)


class TestTicketBuiltinFields(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("BuiltinFieldOrg", email_domains="")
        self.project_a = make_cc_project("Alpha", self.org)
        self.project_b = make_cc_project("Beta", self.org)
        self.admin_agent = "builtin.admin@test.com"
        self.project_agent = "builtin.project.agent@test.com"
        self.other_agent = "builtin.other.agent@test.com"
        self.technician = "builtin.technician@test.com"
        create_agent(self.admin_agent)
        create_agent(self.project_agent)
        create_agent(self.other_agent)
        if not frappe.db.exists("User", self.technician):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": self.technician,
                    "first_name": "Builtin",
                    "last_name": "Technician",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        apply_member_role_to_user(self.technician, "Developer")
        make_cc_project_member(self.project_a, self.admin_agent, "Agent")
        make_cc_project_member(self.project_a, self.project_agent, "Agent")
        make_cc_project_member(self.project_b, self.other_agent, "Agent")
        make_cc_project_member(self.project_a, self.technician, "Developer")
        ensure_org_builtin_fields(self.org)
        set_active_organization(self.org)
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def _watchers_doc_name(self) -> str:
        return f"{self.org}-watchers"

    def test_ensure_org_seeds_all_default_fields(self):
        fieldnames = frappe.get_all(
            "CC Ticket Builtin Field",
            filters={"cc_organization": self.org},
            pluck="fieldname",
        )
        expected = {row["fieldname"] for row in DEFAULT_ORG_BUILTIN_FIELDS}
        self.assertEqual(set(fieldnames), expected)

    def test_settings_list_returns_rows_and_catalog(self):
        payload = list_ticket_builtin_fields_for_settings()
        self.assertIn("rows", payload)
        self.assertIn("available", payload)
        self.assertIn("catalog", payload)
        self.assertEqual(len(payload["rows"]), len(DEFAULT_ORG_BUILTIN_FIELDS))
        self.assertEqual(payload["available"], [])

    def test_update_watchers_show_on_create(self):
        """Regression: toggling Show on create must not raise TypeError."""
        name = self._watchers_doc_name()
        updated = update_ticket_builtin_field(name, show_on_create=1)
        self.assertTrue(updated["show_on_create"])
        stored = frappe.db.get_value(
            "CC Ticket Builtin Field", name, "show_on_create", cache=False
        )
        self.assertEqual(stored, 1)

    def test_update_each_catalog_field(self):
        for fieldname in BUILTIN_FIELD_CATALOG:
            doc_name = f"{self.org}-{fieldname}"
            self.assertTrue(frappe.db.exists("CC Ticket Builtin Field", doc_name))
            updated = update_ticket_builtin_field(
                doc_name,
                show_on_create=1,
                show_on_detail=1,
                show_in_list=0,
                mandatory=0,
            )
            self.assertEqual(updated["fieldname"], fieldname)
            self.assertTrue(updated["show_on_create"])

    def test_delete_and_recreate_field(self):
        doc_name = f"{self.org}-weight"
        delete_ticket_builtin_field(doc_name)
        self.assertFalse(frappe.db.exists("CC Ticket Builtin Field", doc_name))
        recreated = create_scoped_ticket_builtin_field(fieldname="weight")
        self.assertEqual(recreated["fieldname"], "weight")
        self.assertTrue(frappe.db.exists("CC Ticket Builtin Field", doc_name))

    def test_schema_surfaces_filter_fields(self):
        update_ticket_builtin_field(
            self._watchers_doc_name(),
            show_on_create=1,
            show_on_detail=0,
        )
        create_schema = get_ticket_builtin_schema(self.org, surface="create")
        detail_schema = get_ticket_builtin_schema(self.org, surface="detail")
        create_names = {row["fieldname"] for row in create_schema}
        detail_names = {row["fieldname"] for row in detail_schema}
        self.assertIn("watchers", create_names)
        self.assertNotIn("watchers", detail_names)

    def test_mandatory_due_date_validation(self):
        update_ticket_builtin_field(
            f"{self.org}-due_date",
            mandatory=1,
            show_on_create=1,
        )
        ticket = frappe.get_doc(
            {
                "doctype": "HD Ticket",
                "subject": "Missing due date",
                "description": "Test",
                "cc_organization": self.org,
                "cc_project": self.project_a,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            validate_ticket_builtin_values(ticket, is_create=True)

    def test_mandatory_health_status_invalid_option(self):
        update_ticket_builtin_field(
            f"{self.org}-health_status",
            show_on_create=1,
        )
        ticket = frappe.get_doc(
            {
                "doctype": "HD Ticket",
                "subject": "Bad health",
                "description": "Test",
                "cc_organization": self.org,
                "cc_project": self.project_a,
                "health_status": "Invalid",
            }
        )
        with self.assertRaises(frappe.ValidationError):
            validate_ticket_builtin_values(ticket, is_create=True)

    def test_create_ticket_with_native_builtin_values(self):
        frappe.set_user(self.project_agent)
        ticket = create_ticket_new(
            {
                "subject": "Builtin values ticket",
                "description": "Create with lifecycle fields",
                "cc_organization": self.org,
                "cc_project": self.project_a,
                "start_date": "2026-06-01",
                "due_date": "2026-06-15",
                "time_estimate": 4.5,
                "weight": 3,
                "milestone": "Release 1",
                "health_status": "On Track",
            }
        )
        row = frappe.get_doc("HD Ticket", ticket.name)
        self.assertEqual(str(row.start_date), "2026-06-01")
        self.assertEqual(str(row.due_date), "2026-06-15")
        self.assertEqual(float(row.time_estimate), 4.5)
        self.assertEqual(int(row.weight), 3)
        self.assertEqual(row.milestone, "Release 1")
        self.assertEqual(row.health_status, "On Track")

    def test_create_ticket_with_parent_ticket(self):
        frappe.set_user(self.admin_agent)
        parent = make_ticket(
            subject="Parent ticket",
            cc_organization=self.org,
            cc_project=self.project_a,
        )
        frappe.set_user(self.project_agent)
        child = create_ticket_new(
            {
                "subject": "Child ticket",
                "description": "Sub-task",
                "cc_organization": self.org,
                "cc_project": self.project_a,
                "parent_ticket": parent.name,
            }
        )
        self.assertEqual(
            frappe.db.get_value("HD Ticket", child.name, "parent_ticket"),
            parent.name,
        )

    def test_apply_create_side_effects_assignee(self):
        frappe.set_user(self.admin_agent)
        ticket = make_ticket(
            subject="Assign on create",
            cc_organization=self.org,
            cc_project=self.project_a,
        )
        apply_create_side_effects(ticket.name, self.project_agent, None)
        assigned = frappe.get_all(
            "ToDo",
            filters={
                "reference_type": "HD Ticket",
                "reference_name": ticket.name,
                "status": "Open",
            },
            pluck="allocated_to",
        )
        self.assertIn(self.project_agent, assigned)

    def test_apply_create_side_effects_watchers(self):
        if not physical_column_exists("HD Ticket", "notification_watchers"):
            self.skipTest("notification_watchers column not present")
        frappe.set_user(self.admin_agent)
        ticket = make_ticket(
            subject="Watchers on create",
            cc_organization=self.org,
            cc_project=self.project_a,
        )
        apply_create_side_effects(
            ticket.name, None, [self.project_agent, self.admin_agent]
        )
        raw = frappe.db.get_value("HD Ticket", ticket.name, "notification_watchers")
        stored = json.loads(raw or "[]")
        self.assertIn(self.project_agent, stored)
        self.assertIn(self.admin_agent, stored)

    def test_project_scoped_assignees(self):
        frappe.set_user(self.project_agent)
        project_a_users = {
            row["user"]
            for row in get_assignable_users_for_ticket(
                self.org, project=self.project_a
            )
        }
        project_b_users = {
            row["user"]
            for row in get_assignable_users_for_ticket(
                self.org, project=self.project_b
            )
        }
        self.assertIn(self.project_agent, project_a_users)
        self.assertIn(self.admin_agent, project_a_users)
        self.assertNotIn(self.other_agent, project_a_users)
        self.assertIn(self.other_agent, project_b_users)
        self.assertNotIn(self.project_agent, project_b_users)

    def test_assignees_require_project(self):
        self.assertEqual(
            get_assignable_users_for_ticket(self.org, project=None),
            [],
        )

    def test_customer_project_member_is_assignable(self):
        customer = "customer@builtin.test"
        if not frappe.db.exists("User", customer):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": customer,
                    "first_name": "Customer",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        make_cc_project_member(self.project_a, customer, "Customer")
        users = {
            row["user"]
            for row in get_assignable_users_for_ticket(
                self.org, project=self.project_a
            )
        }
        self.assertIn(customer, users)

    def test_project_member_without_hd_agent_is_assignable(self):
        email = "no.hd.agent@builtin.test"
        if not frappe.db.exists("User", email):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": email,
                    "first_name": "NoAgent",
                    "send_welcome_email": 0,
                }
            ).insert(ignore_permissions=True)
        make_cc_project_member(self.project_a, email, "Agent")
        self.assertFalse(
            frappe.db.exists("HD Agent", {"user": email, "is_active": 1})
        )
        users = {
            row["user"]
            for row in get_assignable_users_for_ticket(
                self.org, project=self.project_a
            )
        }
        self.assertIn(email, users)

    def test_ticket_watchers_api(self):
        if not physical_column_exists("HD Ticket", "notification_watchers"):
            self.skipTest("notification_watchers column not present")
        update_ticket_builtin_field(
            self._watchers_doc_name(), show_on_detail=1, enabled=1
        )
        frappe.set_user(self.admin_agent)
        ticket = make_ticket(
            subject="Watcher API",
            cc_organization=self.org,
            cc_project=self.project_a,
            due_date=frappe.utils.today(),
        )
        payload = get_ticket_watchers(ticket.name)
        self.assertTrue(payload["enabled"])
        result = set_ticket_watchers(
            ticket.name, [self.project_agent, self.admin_agent]
        )
        self.assertEqual(
            set(result["watchers"]), {self.project_agent, self.admin_agent}
        )

    def test_agent_schema_read(self):
        frappe.set_user(self.project_agent)
        schema = get_scoped_ticket_builtin_fields(organization=self.org)
        self.assertGreater(len(schema), 0)
        self.assertIn("due_date", {row["fieldname"] for row in schema})

    def test_technician_agent_cannot_update_settings(self):
        frappe.set_user(self.technician)
        with self.assertRaises(frappe.PermissionError):
            update_ticket_builtin_field(self._watchers_doc_name(), show_on_create=1)

    def test_platform_dashboard_administrator_only(self):
        frappe.set_user("Administrator")
        overview = get_platform_dashboard_overview()
        self.assertEqual(overview.get("scope"), "platform")
        self.assertIn("org_breakdown", overview)

        frappe.set_user(self.project_agent)
        with self.assertRaises(frappe.PermissionError):
            get_platform_dashboard_overview()
