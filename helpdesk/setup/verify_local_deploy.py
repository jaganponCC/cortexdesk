"""Quick checks after local/production deploy (read-only)."""

import json
import os


def _asset_exists(relative_path: str) -> bool:
    """True when a built asset file exists under sites/assets/."""
    import frappe

    path = frappe.get_site_path("..", "assets", *relative_path.split("/"))
    return os.path.isfile(path)


def execute():
    import frappe

    from helpdesk.tenant.db_schema import physical_column_exists

    checks = {
        "user_cc_default_organization": physical_column_exists(
            "User", "cc_default_organization"
        ),
        "ticket_cc_organization": physical_column_exists("HD Ticket", "cc_organization"),
        "ticket_cc_project": physical_column_exists("HD Ticket", "cc_project"),
        "ticket_cc_routed_from_organization": physical_column_exists(
            "HD Ticket", "cc_routed_from_organization"
        ),
        "ticket_notification_watchers": physical_column_exists(
            "HD Ticket", "notification_watchers"
        ),
        "status_cc_organization": physical_column_exists(
            "HD Ticket Status", "cc_organization"
        ),
        "sla_default": bool(
            frappe.db.exists(
                "HD Service Level Agreement", {"enabled": 1, "default_sla": 1}
            )
        ),
    }
    for name, ok in checks.items():
        print(f"{name}: {'OK' if ok else 'MISSING'}")

    manifest_path = frappe.get_app_path(
        "helpdesk", "public", "ticket_hub", "hub-manifest.json"
    )
    ticket_hub_ok = False
    if os.path.isfile(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)
        js_rel = f"helpdesk/ticket_hub/{manifest.get('js')}"
        css_rel = f"helpdesk/ticket_hub/{manifest.get('css')}"
        ticket_hub_ok = _asset_exists(js_rel) and _asset_exists(css_rel)
        print(f"ticket_hub_manifest: {manifest}")
    print(f"ticket_hub_assets: {'OK' if ticket_hub_ok else 'MISSING'}")

    assets_json_path = frappe.get_site_path("..", "assets", "assets.json")
    frappe_css_ok = False
    frappe_js_ok = False
    if os.path.isfile(assets_json_path):
        with open(assets_json_path) as f:
            assets = json.load(f)
        website_css = assets.get("website.bundle.css", "")
        login_css = assets.get("login.bundle.css", "")
        frappe_web_js = assets.get("frappe-web.bundle.js", "")
        if website_css.startswith("/assets/"):
            website_css = website_css[len("/assets/") :]
        if login_css.startswith("/assets/"):
            login_css = login_css[len("/assets/") :]
        if frappe_web_js.startswith("/assets/"):
            frappe_web_js = frappe_web_js[len("/assets/") :]
        frappe_css_ok = _asset_exists(website_css) and _asset_exists(login_css)
        frappe_js_ok = _asset_exists(frappe_web_js)
        print(f"website_css: {website_css} -> {'OK' if _asset_exists(website_css) else 'MISSING'}")
        print(f"login_css: {login_css} -> {'OK' if _asset_exists(login_css) else 'MISSING'}")
        print(f"frappe_web_js: {frappe_web_js} -> {'OK' if frappe_js_ok else 'MISSING'}")
    print(f"frappe_login_assets: {'OK' if frappe_css_ok else 'MISSING'}")
    print(f"frappe_web_bundle: {'OK' if frappe_js_ok else 'MISSING'}")

    deploy_version = frappe.conf.get("deploy_asset_version")
    print(f"deploy_asset_version: {deploy_version or 'MISSING (run full-deploy to stamp)'}")

    frappe.set_user("Administrator")
    from helpdesk.tenant.organizations import resolve_cortexcraft_organization
    from helpdesk.tenant.session import get_active_organization, ticket_tenancy_ready

    print("active_organization:", get_active_organization("Administrator"))
    print("cortexcraft_organization:", resolve_cortexcraft_organization())
    print("tenancy_ready:", ticket_tenancy_ready())

    from helpdesk.api.dashboard import get_dashboard_data

    get_dashboard_data("number_card")
    print("get_dashboard_data: OK")
