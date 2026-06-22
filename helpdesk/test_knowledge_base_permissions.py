import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.knowledge_base import save_article
from helpdesk.tenant.membership import ensure_user_role
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
)


class TestKnowledgeBasePermissions(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("KBPermOrg", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.user = "kb.project.member@test.com"
        if not frappe.db.exists("User", self.user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": self.user,
                    "first_name": "KB",
                    "last_name": "Member",
                    "send_welcome_email": 0,
                    "user_type": "System User",
                }
            ).insert(ignore_permissions=True)
        make_cc_project_member(self.project, self.user, "Agent")
        set_active_organization(self.org)
        frappe.set_user(self.user)

        self.category = frappe.get_doc(
            {"doctype": "HD Article Category", "category_name": "KB Perm Category"}
        ).insert(ignore_permissions=True)
        self.article = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "Draft KB Article",
                "category": self.category.name,
                "status": "Draft",
                "content": "<p>Body</p>",
            }
        ).insert(ignore_permissions=True)

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_project_member_without_agent_role_can_publish(self):
        if frappe.db.exists("Has Role", {"parent": self.user, "role": "Agent"}):
            frappe.db.delete("Has Role", {"parent": self.user, "role": "Agent"})
        frappe.db.delete("HD Agent", {"user": self.user})

        self.assertNotIn("Agent", frappe.get_roles(self.user))
        self.assertTrue(frappe.has_permission("HD Article", "write", doc=self.article))

        save_article(
            self.article.name,
            {"title": self.article.title, "content": self.article.content, "status": "Published"},
        )

        self.assertEqual(
            frappe.db.get_value("HD Article", self.article.name, "status"),
            "Published",
        )

    def test_platform_admin_without_agent_role_can_publish(self):
        platform_user = "kb.platform.admin@test.com"
        if not frappe.db.exists("User", platform_user):
            frappe.get_doc(
                {
                    "doctype": "User",
                    "email": platform_user,
                    "first_name": "KB",
                    "last_name": "Platform",
                    "send_welcome_email": 0,
                    "user_type": "System User",
                }
            ).insert(ignore_permissions=True)
        ensure_user_role(platform_user, "HD Platform Admin")
        if frappe.db.exists("Has Role", {"parent": platform_user, "role": "Agent"}):
            frappe.db.delete("Has Role", {"parent": platform_user, "role": "Agent"})

        frappe.set_user(platform_user)
        self.assertNotIn("Agent", frappe.get_roles(platform_user))

        save_article(
            self.article.name,
            {"title": self.article.title, "content": self.article.content, "status": "Published"},
        )

        self.assertEqual(
            frappe.db.get_value("HD Article", self.article.name, "status"),
            "Published",
        )

    def test_agent_can_delete_article_when_category_has_siblings(self):
        from helpdesk.api.knowledge_base import delete_articles

        sibling = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "Sibling Article",
                "category": self.category.name,
                "status": "Draft",
                "content": "<p>Sibling</p>",
            }
        ).insert(ignore_permissions=True)

        result = delete_articles([sibling.name])
        self.assertTrue(result["ok"])
        self.assertFalse(frappe.db.exists("HD Article", sibling.name))
        self.assertTrue(frappe.db.exists("HD Article Category", self.category.name))

    def test_delete_last_article_removes_non_general_category(self):
        from helpdesk.api.knowledge_base import delete_articles

        lone_category = frappe.get_doc(
            {"doctype": "HD Article Category", "category_name": "Lone KB Category"}
        ).insert(ignore_permissions=True)
        lone_article = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "Only Article",
                "category": lone_category.name,
                "status": "Draft",
                "content": "<p>Only</p>",
            }
        ).insert(ignore_permissions=True)

        result = delete_articles([lone_article.name])
        self.assertEqual(result["deleted_categories"], [lone_category.name])
        self.assertFalse(frappe.db.exists("HD Article", lone_article.name))
        self.assertFalse(frappe.db.exists("HD Article Category", lone_category.name))

    def test_cannot_delete_last_article_in_general_category(self):
        from helpdesk.api.knowledge_base import delete_articles

        general_id = frappe.db.get_value(
            "HD Article Category", {"category_name": "General"}, "name"
        )
        if not general_id:
            self.skipTest("General category not installed")

        lone_general = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "General Lone Article",
                "category": general_id,
                "status": "Draft",
                "content": "<p>General</p>",
            }
        ).insert(ignore_permissions=True)

        # Ensure this is the only article in General for the test window.
        others = frappe.get_all(
            "HD Article",
            filters={"category": general_id, "name": ("!=", lone_general.name)},
            pluck="name",
        )
        for other in others:
            frappe.delete_doc("HD Article", other, force=True)

        with self.assertRaises(frappe.ValidationError):
            delete_articles([lone_general.name])

    def test_project_member_without_agent_role_can_delete_article(self):
        from helpdesk.api.knowledge_base import delete_articles

        if frappe.db.exists("Has Role", {"parent": self.user, "role": "Agent"}):
            frappe.db.delete("Has Role", {"parent": self.user, "role": "Agent"})
        frappe.db.delete("HD Agent", {"user": self.user})

        lone_category = frappe.get_doc(
            {"doctype": "HD Article Category", "category_name": "Agent Delete Cat"}
        ).insert(ignore_permissions=True)
        lone_article = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "Agent Delete Article",
                "category": lone_category.name,
                "status": "Draft",
                "content": "<p>Delete me</p>",
            }
        ).insert(ignore_permissions=True)

        result = delete_articles([lone_article.name])
        self.assertTrue(result["ok"])
        self.assertFalse(frappe.db.exists("HD Article", lone_article.name))

    def test_agent_can_delete_category_via_api(self):
        from helpdesk.api.knowledge_base import delete_category

        temp_category = frappe.get_doc(
            {"doctype": "HD Article Category", "category_name": "Temp KB Category"}
        ).insert(ignore_permissions=True)
        frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "Temp Article",
                "category": temp_category.name,
                "status": "Draft",
                "content": "<p>Temp</p>",
            }
        ).insert(ignore_permissions=True)

        delete_category(temp_category.name)
        self.assertFalse(frappe.db.exists("HD Article Category", temp_category.name))
