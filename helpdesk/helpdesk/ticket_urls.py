"""CortexDesk deep links for agent notification emails."""

from __future__ import annotations

import frappe
from frappe.utils import cint

from helpdesk.tenant.constants import (
    LOCAL_WORKSPACE_HOST_SUFFIXES,
    WORKSPACE_HOST_SUFFIX_LOCAL,
    WORKSPACE_HOST_SUFFIX_PROD,
)


def get_workspace_host_suffix() -> str:
    configured = (frappe.conf.get("workspace_host_suffix") or "").strip().lower()
    if configured:
        return configured
    if frappe.conf.developer_mode:
        return WORKSPACE_HOST_SUFFIX_LOCAL
    return WORKSPACE_HOST_SUFFIX_PROD


def ticket_hub_uses_workspace_hosts() -> bool:
    if frappe.conf.get("ticket_hub_use_workspace_hosts") is not None:
        return cint(frappe.conf.get("ticket_hub_use_workspace_hosts"))
    return not frappe.conf.developer_mode


def get_organization_slug(organization: str | None) -> str | None:
    if not organization:
        return None
    return frappe.db.get_value("CC Organization", organization, "slug")


def build_workspace_base_url(slug: str, *, suffix: str | None = None) -> str:
    suffix = (suffix or get_workspace_host_suffix()).lower()
    if suffix in LOCAL_WORKSPACE_HOST_SUFFIXES:
        port = frappe.conf.get("webserver_port") or 8000
        return f"http://{slug}.{suffix}:{port}"
    return f"https://{slug}.{suffix}"


def get_ticket_hub_ticket_url(
    ticket_name: str,
    organization: str | None = None,
) -> str:
    """Agent-facing CortexDesk URL, preferring `{slug}.{workspace-host}/ticket_hub/...`."""
    path = f"/ticket_hub/tickets/{ticket_name}"
    org = organization
    if org is None and ticket_name:
        org = frappe.db.get_value("HD Ticket", ticket_name, "cc_organization")

    slug = get_organization_slug(org)
    if ticket_hub_uses_workspace_hosts() and slug:
        return f"{build_workspace_base_url(slug)}{path}"

    if slug and get_workspace_host_suffix() in LOCAL_WORKSPACE_HOST_SUFFIXES:
        return f"{frappe.utils.get_url(path)}?workspace={slug}"

    return frappe.utils.get_url(path)
