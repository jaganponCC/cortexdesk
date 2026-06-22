"""Unit tests for user profile field helpers."""

import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.tenant.user_profile_fields import (
    format_phone_display,
    parse_languages,
    serialize_languages,
)


class TestUserProfileFields(FrappeTestCase):
    def test_parse_languages_json_and_csv(self):
        self.assertEqual(parse_languages('["en", "mi"]'), ["en", "mi"])
        self.assertEqual(parse_languages("en, mi"), ["en", "mi"])
        self.assertEqual(parse_languages(["en"]), ["en"])

    def test_format_phone_display(self):
        self.assertEqual(
            format_phone_display("+64", "101", "211234567"),
            "+64 ext. 101 211 234 567",
        )
        self.assertEqual(format_phone_display("+64", "", "211234567"), "+64 211 234 567")
