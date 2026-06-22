"""Tests for org profile and member role APIs."""

import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.patches.add_organization_registration_and_member_roles import execute as apply_org_patch
from helpdesk.test_utils import make_cc_organization


class TestOrganizationProfileAndMemberRoles(FrappeTestCase):
    def setUp(self):
        apply_org_patch()

    def test_org_profile_round_trip(self):
        org = make_cc_organization("Profile Test Org", slug="profile-test-org")
        frappe.set_user("Administrator")
        from helpdesk.api.tenant import get_organization_profile, update_organization

        profile = get_organization_profile(org)
        self.assertEqual(profile["organization_name"], "Profile Test Org")

        updated = update_organization(
            org,
            {
                "company_address": "123 Test Street",
                "nzbn": "9429039700506",
                "invoicing_contact_email": "billing@example.com",
                "logo": "/files/test-org-logo.png",
            },
        )
        self.assertEqual(updated["company_address"], "123 Test Street")
        self.assertEqual(updated["nzbn"], "9429039700506")
        self.assertEqual(updated["logo"], "/files/test-org-logo.png")

    def test_member_roles_seeded_and_custom_create(self):
        org = make_cc_organization("Roles Test Org", slug="roles-test-org")
        frappe.set_user("Administrator")
        from helpdesk.api.member_roles import (
            create_scoped_member_role,
            list_member_roles_for_settings,
        )
        from helpdesk.tenant.session import set_active_organization

        set_active_organization(org)
        rows = list_member_roles_for_settings()
        self.assertGreaterEqual(len(rows), 3)
        role_names = {r["role_name"] for r in rows}
        self.assertIn("Admin", role_names)
        self.assertIn("Technician", role_names)
        self.assertIn("User", role_names)

        created = create_scoped_member_role(
            {
                "role_name": "Site Supervisor",
                "permission_tier": "Developer",
                "sort_order": 10,
            }
        )
        self.assertEqual(created["role_name"], "Site Supervisor")
        self.assertEqual(created["permission_tier"], "Developer")
