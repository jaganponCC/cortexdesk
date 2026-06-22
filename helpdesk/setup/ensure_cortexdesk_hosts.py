"""Register CortexDesk hostnames on the Frappe site."""

from __future__ import annotations

import frappe

from helpdesk.tenant.constants import (
    WORKSPACE_HOST_SUFFIX_LOCAL,
    WORKSPACE_HOST_SUFFIX_PROD,
)


def execute(site: str | None = None) -> None:
    site = site or frappe.local.site
    is_local_site = site.endswith(".localhost") or bool(frappe.conf.developer_mode)
    domain = WORKSPACE_HOST_SUFFIX_LOCAL if is_local_site else WORKSPACE_HOST_SUFFIX_PROD
    _ensure_domain(site, domain)
    frappe.clear_cache()


def _ensure_domain(site: str, domain: str) -> None:
    if frappe.db.exists("Domain", domain):
        return
    frappe.get_doc(
        {
            "doctype": "Domain",
            "domain": domain,
            "site": site,
        }
    ).insert(ignore_permissions=True)
