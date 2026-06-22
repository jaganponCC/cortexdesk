import frappe
from frappe.tests.utils import FrappeTestCase
from unittest.mock import patch

from helpdesk.api.assignment_rule import get_assignment_rule, save_assignment_rule
from helpdesk.api.knowledge_base import suggest_articles_for_ticket
from helpdesk.api.ticket_webhooks import (
    _parse_events,
    delete_ticket_webhook,
    enqueue_webhook_delivery,
    list_ticket_webhooks,
    save_ticket_webhook,
)
from helpdesk.tenant.session import set_active_organization
from helpdesk.test_utils import (
    create_agent,
    make_cc_organization,
    make_cc_project,
    make_cc_project_member,
    make_ticket,
)


class TestPhase2P1(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("P1Org", email_domains="")
        self.project = make_cc_project("General", self.org)
        self.agent = "p1.agent@test.com"
        create_agent(self.agent)
        frappe.get_doc("User", self.agent).add_roles("Agent Manager")
        make_cc_project_member(self.project, self.agent, "Agent")
        set_active_organization(self.org)
        frappe.set_user(self.agent)

        self.category = frappe.get_doc(
            {"doctype": "HD Article Category", "category_name": "P1 KB Cat"}
        ).insert(ignore_permissions=True)
        self.article = frappe.get_doc(
            {
                "doctype": "HD Article",
                "title": "Password reset guide",
                "content": "<p>Reset your password</p>",
                "category": self.category.name,
                "status": "Published",
            }
        ).insert(ignore_permissions=True)

        self.ticket = make_ticket(
            subject="Password reset not working",
            cc_organization=self.org,
            cc_project=self.project,
        )

    def tearDown(self):
        frappe.set_user("Administrator")
        set_active_organization(None)

    def test_suggest_articles_for_ticket(self):
        rows = suggest_articles_for_ticket(self.ticket.name, limit=5)
        titles = {r["title"] for r in rows}
        self.assertIn("Password reset guide", titles)

    def test_suggest_articles_empty_for_short_subject(self):
        ticket = make_ticket(subject="Hi", cc_organization=self.org, cc_project=self.project)
        self.assertEqual(suggest_articles_for_ticket(ticket.name), [])

    def test_save_and_list_ticket_webhook(self):
        saved = save_ticket_webhook(
            label="Test hook",
            webhook_url="https://example.com/hook",
            secret="s3cret",
            events="create,update",
            cc_organization=self.org,
        )
        self.assertTrue(saved.get("name"))
        rows = list_ticket_webhooks()
        self.assertTrue(any(r["label"] == "Test hook" for r in rows))
        delete_ticket_webhook(saved["name"])
        rows = list_ticket_webhooks()
        self.assertFalse(any(r.get("name") == saved["name"] for r in rows))

    def test_parse_events_defaults(self):
        self.assertEqual(_parse_events(None), ["create", "update", "status_change"])
        self.assertEqual(_parse_events("create"), ["create"])

    @patch("helpdesk.api.ticket_webhooks.frappe.enqueue")
    @patch("helpdesk.api.ticket_webhooks.requests.post")
    def test_enqueue_webhook_delivery_scoped_by_org(self, mock_post, mock_enqueue):
        def run_now(method, **kwargs):
            kwargs.pop("queue", None)
            method(**kwargs)

        mock_enqueue.side_effect = run_now

        save_ticket_webhook(
            label="Org hook",
            webhook_url="https://example.com/org",
            events="update",
            cc_organization=self.org,
        )
        other_org = make_cc_organization("OtherP1Org", email_domains="")
        save_ticket_webhook(
            label="Other hook",
            webhook_url="https://example.com/other",
            events="update",
            cc_organization=other_org,
        )
        enqueue_webhook_delivery(self.ticket.name, "update")
        self.assertEqual(mock_post.call_count, 1)

    def test_save_assignment_rule_round_trip(self):
        save_assignment_rule(
            name="P1 Test AR",
            description="Test rule",
            disabled=0,
            priority=1,
            rule="Round Robin",
            assign_condition="",
            users=[self.agent],
        )
        doc = get_assignment_rule("P1 Test AR")
        self.assertEqual(doc["description"], "Test rule")
        self.assertIn(self.agent, doc["users"])
