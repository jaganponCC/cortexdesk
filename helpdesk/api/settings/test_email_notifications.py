import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.settings import email_notifications


class TestEmailNotificationsAPI(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")

    def test_get_acknowledgement_data(self):
        data = email_notifications.get_data("acknowledgement")
        self.assertIn("enabled", data)
        self.assertIn("content", data)
        self.assertIn("default_content", data)

    def test_get_share_feedback_includes_ticket_status(self):
        data = email_notifications.get_data("share_feedback")
        self.assertIn("ticket_status", data)
        self.assertIn("value", data["ticket_status"])

    def test_update_acknowledgement_persists(self):
        original = email_notifications.get_acknowledgement_data()
        email_notifications.update_acknowledgement(
            enabled=not original["enabled"],
            content=original["content"] or original["default_content"],
        )
        updated = email_notifications.get_acknowledgement_data()
        self.assertEqual(updated["enabled"], not original["enabled"])

    def test_invalid_notification_raises(self):
        with self.assertRaises(frappe.ValidationError):
            email_notifications.get_data("not_a_real_notification")
