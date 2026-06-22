import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils.password import update_password


class TestUserProfile(FrappeTestCase):
    def test_get_and_update_profile(self):
        user = "profile.test@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Profile",
                    "send_welcome_email": 0,
                    "user_type": "System User",
                }
            ).insert(ignore_permissions=True)
            update_password(user, "admin", logout_all_sessions=False)

        frappe.set_user(user)
        from helpdesk.api.user_profile import get_user_profile, update_user_profile

        profile = get_user_profile()
        self.assertEqual(profile["email"], user)

        updated = update_user_profile(
            {
                "first_name": "Updated",
                "last_name": "User",
                "phone_country_code": "+64",
                "phone_extension": "101",
                "phone_number": "211234567",
                "languages": ["en"],
                "gender": "Prefer not to say",
            }
        )
        self.assertEqual(updated["first_name"], "Updated")
        self.assertEqual(updated["last_name"], "User")
        self.assertIn("+64", updated["phone"])
        self.assertEqual(updated["languages"], ["en"])
        self.assertEqual(updated["gender"], "Prefer not to say")

    def test_change_password(self):
        user = "password.test@example.com"
        if not frappe.db.exists("User", user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": user,
                    "first_name": "Password",
                    "send_welcome_email": 0,
                    "user_type": "System User",
                }
            ).insert(ignore_permissions=True)
        update_password(user, "oldpass", logout_all_sessions=False)
        frappe.set_user(user)

        from helpdesk.api.user_profile import change_password
        from frappe.utils.password import check_password

        change_password("oldpass", "newpass")
        self.assertTrue(check_password(user, "newpass"))
