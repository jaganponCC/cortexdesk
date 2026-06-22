import frappe
from frappe.tests.utils import FrappeTestCase

from helpdesk.helpdesk.ticket_urls import (
    build_workspace_base_url,
    get_ticket_hub_ticket_url,
    get_workspace_host_suffix,
    ticket_hub_uses_workspace_hosts,
)
from helpdesk.test_utils import make_cc_organization


class TestTicketUrls(FrappeTestCase):
    def setUp(self):
        self.org = make_cc_organization("URL Test Org", slug="urltest", email_domains="")
        self.ticket_name = "TEST-URL-1"

    def test_workspace_host_suffix_production_default(self):
        original = frappe.conf.get("workspace_host_suffix")
        try:
            frappe.conf.workspace_host_suffix = ""
            frappe.conf.developer_mode = 0
            self.assertEqual(get_workspace_host_suffix(), "cortexdesk.cortexcraft.com")
        finally:
            if original is None:
                frappe.conf.pop("workspace_host_suffix", None)
            else:
                frappe.conf.workspace_host_suffix = original

    def test_build_workspace_base_url_production(self):
        url = build_workspace_base_url("firecontrol", suffix="cortexdesk.cortexcraft.com")
        self.assertEqual(url, "https://firecontrol.cortexdesk.cortexcraft.com")

    def test_build_workspace_base_url_production_legacy_suffix(self):
        url = build_workspace_base_url("firecontrol", suffix="helpdesk.cortexcraft.com")
        self.assertEqual(url, "https://firecontrol.helpdesk.cortexcraft.com")

    def test_build_workspace_base_url_local(self):
        url = build_workspace_base_url("cortexcraft", suffix="cortexdesk.localhost")
        self.assertIn("http://cortexcraft.cortexdesk.localhost:", url)

    def test_ticket_hub_url_workspace_host_production(self):
        original_suffix = frappe.conf.get("workspace_host_suffix")
        original_flag = frappe.conf.get("ticket_hub_use_workspace_hosts")
        try:
            frappe.conf.workspace_host_suffix = "cortexdesk.cortexcraft.com"
            frappe.conf.ticket_hub_use_workspace_hosts = 1
            url = get_ticket_hub_ticket_url(self.ticket_name, self.org)
            self.assertEqual(
                url,
                f"https://urltest.cortexdesk.cortexcraft.com/ticket_hub/tickets/{self.ticket_name}",
            )
        finally:
            self._restore_conf("workspace_host_suffix", original_suffix)
            self._restore_conf("ticket_hub_use_workspace_hosts", original_flag)

    def test_ticket_hub_url_local_workspace_query_fallback(self):
        original_suffix = frappe.conf.get("workspace_host_suffix")
        original_flag = frappe.conf.get("ticket_hub_use_workspace_hosts")
        try:
            frappe.conf.workspace_host_suffix = "cortexdesk.localhost"
            frappe.conf.ticket_hub_use_workspace_hosts = 0
            url = get_ticket_hub_ticket_url(self.ticket_name, self.org)
            self.assertIn(f"/ticket_hub/tickets/{self.ticket_name}", url)
            self.assertIn("workspace=urltest", url)
        finally:
            self._restore_conf("workspace_host_suffix", original_suffix)
            self._restore_conf("ticket_hub_use_workspace_hosts", original_flag)

    def test_ticket_hub_uses_workspace_hosts_defaults_off_in_dev(self):
        original = frappe.conf.get("ticket_hub_use_workspace_hosts")
        try:
            frappe.conf.ticket_hub_use_workspace_hosts = None
            frappe.conf.developer_mode = 1
            self.assertFalse(ticket_hub_uses_workspace_hosts())
            frappe.conf.developer_mode = 0
            self.assertTrue(ticket_hub_uses_workspace_hosts())
        finally:
            self._restore_conf("ticket_hub_use_workspace_hosts", original)

    @staticmethod
    def _restore_conf(key: str, value):
        if value is None:
            frappe.conf.pop(key, None)
        else:
            frappe.conf[key] = value
