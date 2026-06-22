import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.tenant import create_organization
from helpdesk.patches.add_tenancy_archive_fields import execute as add_archive_fields
from helpdesk.tenant.archive import (
    archive_organization,
    archive_project,
    list_archived_organizations,
    list_archived_projects,
    permanently_delete_organization,
    restore_organization,
    restore_project,
    _ensure_unique_org_identity,
)
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)


class TestTenantArchive(FrappeTestCase):
    def setUp(self):
        add_archive_fields()
        self.org = make_cc_organization("ArchiveOrg", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.admin = "archive.admin@test.com"
        create_agent(self.admin)
        make_cc_project_member(self.project, self.admin, "Agent")
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_archive_and_restore_project(self):
        archive_project(self.project)
        self.assertEqual(
            frappe.db.get_value("CC Project", self.project, "archived"), 1
        )
        rows = list_archived_projects(organization=self.org)
        self.assertIn(self.project, {r["name"] for r in rows})
        restore_project(self.project)
        self.assertEqual(
            frappe.db.get_value("CC Project", self.project, "archived"), 0
        )

    def test_archive_and_restore_organization(self):
        other = make_cc_organization("OtherArchiveOrg", email_domains="")
        archive_organization(other)
        self.assertEqual(frappe.db.get_value("CC Organization", other, "archived"), 1)
        archived = list_archived_organizations()
        self.assertIn(other, {row["name"] for row in archived})
        restore_organization(other)
        self.assertEqual(frappe.db.get_value("CC Organization", other, "archived"), 0)

    def test_unique_org_identity_blocks_archived_slug(self):
        org = make_cc_organization("UniqueNameOrg", email_domains="")
        slug = frappe.db.get_value("CC Organization", org, "slug")
        frappe.db.set_value("CC Organization", org, "archived", 1)
        with self.assertRaises(frappe.DuplicateEntryError):
            _ensure_unique_org_identity("Another Name", slug)

    def test_create_organization_rejects_duplicate_name(self):
        make_cc_organization("DupOrgName", email_domains="")
        with self.assertRaises(frappe.DuplicateEntryError):
            create_organization("DupOrgName", "dup-org-slug")

    def test_permanently_delete_empty_organization(self):
        empty = make_cc_organization("EmptyDeleteOrg", email_domains="")
        permanently_delete_organization(empty)
        self.assertFalse(frappe.db.exists("CC Organization", empty))
