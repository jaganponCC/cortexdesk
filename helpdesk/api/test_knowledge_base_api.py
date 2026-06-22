import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.api.knowledge_base import (
    create_category,
    create_article,
    delete_articles,
    delete_category,
    get_article,
    get_article_version,
    get_article_versions,
    get_categories,
    get_recent_articles,
    save_article,
)


class TestKnowledgeBaseApi(FrappeTestCase):
    def setUp(self):
        self.category = frappe.get_doc(
            {"doctype": "HD Article Category", "category_name": "KB API Test Cat"}
        ).insert(ignore_permissions=True)
        self.article = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "KB API Article",
                "category": self.category.name,
                "status": "Draft",
                "content": "<p>Initial</p>",
            }
        ).insert(ignore_permissions=True)

    def test_create_category_rejects_general_name(self):
        with self.assertRaises(frappe.ValidationError):
            create_category("General")

    def test_save_article_requires_title(self):
        with self.assertRaises(frappe.ValidationError):
            save_article(self.article.name, {"title": "   "})

    def test_save_article_rejects_invalid_status(self):
        with self.assertRaises(frappe.ValidationError):
            save_article(self.article.name, {"status": "NotAStatus"})

    def test_save_article_updates_content(self):
        save_article(
            self.article.name,
            {"title": "Updated title", "content": "<p>Updated body</p>", "status": "Draft"},
        )
        row = frappe.db.get_value(
            "HD Article",
            self.article.name,
            ["title", "content", "status"],
            as_dict=True,
        )
        self.assertEqual(row.title, "Updated title")
        self.assertIn("Updated body", row.content)
        self.assertEqual(row.status, "Draft")

    def test_get_article_denies_guest_draft(self):
        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            get_article(self.article.name)

    def test_get_article_allows_guest_published(self):
        save_article(
            self.article.name,
            {"title": self.article.title, "content": self.article.content, "status": "Published"},
        )
        frappe.set_user("Guest")
        doc = get_article(self.article.name)
        self.assertEqual(doc["status"], "Published")

    def test_create_category_creates_starter_article(self):
        result = create_category("KB API New Category")
        self.assertTrue(frappe.db.exists("HD Article Category", result["category"]))
        self.assertTrue(frappe.db.exists("HD Article", result["article"]))

    def test_create_article_requires_valid_category(self):
        with self.assertRaises(frappe.ValidationError):
            create_article("")

    def test_get_categories_counts_for_agent(self):
        frappe.set_user("Administrator")
        rows = get_categories()
        match = next((c for c in rows if c["name"] == self.category.name), None)
        self.assertIsNotNone(match)
        self.assertGreaterEqual(match["article_count"], 1)

    def test_get_recent_articles_returns_category_metadata(self):
        frappe.set_user("Administrator")
        rows = get_recent_articles(limit=5)
        self.assertTrue(any(r["name"] == self.article.name for r in rows))
        sample = next(r for r in rows if r["name"] == self.article.name)
        self.assertEqual(sample["category_id"], self.category.name)
        self.assertEqual(sample["category_name"], self.category.category_name)

    def test_article_versions_after_save(self):
        frappe.set_user("Administrator")
        article = frappe.get_doc("HD Article", self.article.name)
        article.title = "Version one"
        article.content = "<p>V1</p>"
        article.save(ignore_version=False)
        article.title = "Version two"
        article.content = "<p>V2</p>"
        article.save(ignore_version=False)
        self.assertGreaterEqual(
            frappe.db.count(
                "Version", {"ref_doctype": "HD Article", "docname": self.article.name}
            ),
            1,
        )
        versions = get_article_versions(self.article.name)
        self.assertGreaterEqual(len(versions), 1)
        detail = get_article_version(self.article.name, versions[0]["name"])
        self.assertIn("changed", detail)
        self.assertTrue(detail["changed"])

    def test_delete_category_moves_remaining_articles_to_general(self):
        temp = frappe.get_doc(
            {"doctype": "HD Article Category", "category_name": "KB Delete Cat API"}
        ).insert(ignore_permissions=True)
        article = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "To delete",
                "category": temp.name,
                "status": "Draft",
                "content": "<p>x</p>",
            }
        ).insert(ignore_permissions=True)
        sibling = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "Sibling",
                "category": temp.name,
                "status": "Draft",
                "content": "<p>y</p>",
            }
        ).insert(ignore_permissions=True)
        general_id = frappe.db.get_value(
            "HD Article Category", {"category_name": "General"}, "name"
        )

        delete_articles([article.name])
        delete_category(temp.name)
        self.assertEqual(frappe.db.get_value("HD Article", sibling.name, "category"), general_id)
        self.assertFalse(frappe.db.exists("HD Article Category", temp.name))
