import json
import os

import frappe
from frappe.utils import cint, get_system_timezone
from frappe.utils.jinja_globals import is_rtl

from helpdesk.www.helpdesk.index import get_agent_name
from helpdesk.tenant.host import get_workspace_login_branding

no_cache = 1


def get_context(context):
    frappe.db.commit()
    if frappe.session.user != "Guest":
        from helpdesk.tenant.session import ensure_agent_workspace

        ensure_agent_workspace()
    context.boot = get_boot()
    context.hub_manifest = get_hub_manifest()
    return context


def get_boot():
    return frappe._dict(
        {
            "site_name": frappe.local.site,
            "read_only_mode": frappe.flags.read_only,
            "csrf_token": frappe.sessions.get_csrf_token(),
            "setup_complete": cint(frappe.get_system_settings("setup_complete")),
            "session_user": frappe.session.user,
            "agent": get_agent_name(),
            "lang": frappe.local.lang,
            "dir": "rtl" if is_rtl() else "ltr",
            "timezone": {
                "system": get_system_timezone(),
                "user": frappe.db.get_value("User", frappe.session.user, "time_zone")
                or get_system_timezone(),
            },
            "deploy_asset_version": frappe.conf.get("deploy_asset_version") or "",
            "workspace_host": get_workspace_login_branding(),
        }
    )


def get_hub_manifest():
    path = frappe.get_app_path("helpdesk", "public", "ticket_hub", "hub-manifest.json")
    if not os.path.exists(path):
        return {"js": None, "css": None}
    with open(path) as f:
        return json.load(f)
