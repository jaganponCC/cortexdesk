import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.consts import DEFAULT_TICKET_TEMPLATE
from helpdesk.helpdesk.doctype.hd_ticket_template.api import get_one, list_templates


class TestTicketTemplateApi(FrappeTestCase):
    def test_list_templates_includes_default(self):
        rows = list_templates()
        self.assertTrue(rows)
        names = {row["name"] for row in rows}
        self.assertIn(DEFAULT_TICKET_TEMPLATE, names)

    def test_get_one_returns_description_template(self):
        data = get_one(DEFAULT_TICKET_TEMPLATE)
        self.assertEqual(data["name"], DEFAULT_TICKET_TEMPLATE)
        self.assertIn("fields", data)
        self.assertIn("description_template", data)
