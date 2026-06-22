import json

import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.ticket_form_fields import (
    get_ticket_form_schema,
    parse_ticket_custom_values,
    validate_ticket_custom_values,
)
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
    make_ticket_form_field,
)


class TestTicketFormFields(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("FormFieldOrg", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "formfield.agent@test.com"
        create_agent(self.agent)
        make_cc_project_member(self.project, self.agent, "Agent")
        set_active_organization(self.org)
        frappe.set_user(self.agent)

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_schema_visible_for_global_administrator_in_org(self):
        make_ticket_form_field(self.org, fieldname="region", label="Region")
        frappe.set_user("Administrator")
        schema = get_ticket_form_schema(organization=self.org)
        self.assertEqual(len(schema), 1)
        self.assertEqual(schema[0]["fieldname"], "region")

    def test_schema_visible_for_org_agent(self):
        make_ticket_form_field(self.org, fieldname="region", label="Region")
        schema = get_ticket_form_schema(organization=self.org)
        self.assertEqual(len(schema), 1)
        self.assertEqual(schema[0]["fieldname"], "region")

    def test_mandatory_field_validation(self):
        make_ticket_form_field(
            self.org,
            fieldname="region",
            label="Region",
            mandatory=1,
            show_on_create=1,
        )
        ticket = frappe.get_doc(
            {
                "doctype": "HD Ticket",
                "subject": "Missing custom field",
                "description": "Test",
                "cc_organization": self.org,
                "cc_project": self.project,
                "cc_custom_field_values": json.dumps({}),
            }
        )
        with self.assertRaises(frappe.ValidationError):
            validate_ticket_custom_values(ticket)

    def test_ticket_insert_with_custom_values(self):
        make_ticket_form_field(
            self.org,
            fieldname="region",
            label="Region",
            fieldtype="Dropdown",
            options="North\nSouth",
            mandatory=1,
        )
        ticket = make_ticket(
            subject="With custom field",
            cc_organization=self.org,
            cc_project=self.project,
            cc_custom_field_values=json.dumps({"region": "North"}),
        )
        stored = parse_ticket_custom_values(ticket.cc_custom_field_values)
        self.assertEqual(stored.get("region"), "North")

    def test_update_ticket_custom_field_values(self):
        from helpdesk.api.ticket_form_fields import update_ticket_custom_field_values

        make_ticket_form_field(
            self.org,
            fieldname="region",
            label="Region",
            mandatory=1,
        )
        ticket = make_ticket(
            subject="Update custom field",
            cc_organization=self.org,
            cc_project=self.project,
        )
        result = update_ticket_custom_field_values(
            ticket.name, {"region": "North"}
        )
        stored = parse_ticket_custom_values(result["cc_custom_field_values"])
        self.assertEqual(stored.get("region"), "North")
