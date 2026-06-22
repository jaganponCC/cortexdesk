"""Cortex Craft branded login page context."""

from pathlib import Path

import frappe
from frappe import _

from frappe.www.login import get_context as frappe_get_context

no_cache = True

from helpdesk.tenant.constants import PRODUCT_NAME

DEFAULT_APP_NAME = PRODUCT_NAME
FALLBACK_DESK_LOGO = "/assets/helpdesk/desk/assets/cortexcraft-logo-890b5a46.png"


def get_desk_cortexcraft_logo() -> str:
    """Resolve the Vite-built desk logo (hash suffix changes after yarn build)."""
    assets_dir = Path(frappe.get_site_path("..", "assets", "helpdesk", "desk", "assets"))
    if assets_dir.is_dir():
        matches = sorted(assets_dir.glob("cortexcraft-logo-*.png"))
        if matches:
            return f"/assets/helpdesk/desk/assets/{matches[0].name}"
    return FALLBACK_DESK_LOGO


def get_context(context):
    frappe_get_context(context)

    from helpdesk.tenant.host import get_workspace_login_branding

    branding = get_workspace_login_branding()
    context.workspace_branding = branding

    brand_name = frappe.db.get_single_value("HD Settings", "brand_name")
    login_logo = get_desk_cortexcraft_logo()

    from helpdesk.tenant.branding import normalize_brand_name

    context.app_name = (
        normalize_brand_name(brand_name) or DEFAULT_APP_NAME
    ).strip() or DEFAULT_APP_NAME
    context["title"] = _("Sign in")
    context.logo = login_logo
    context.footer_logo = login_logo
    context.brand_tagline = _("Please sign-in to your account and start the adventure")

    if branding.get("scoped") and not branding.get("not_found"):
        context.app_name = branding.get("organization_name") or context.app_name
        if branding.get("logo"):
            context.logo = branding["logo"]
            context.footer_logo = branding["logo"]
        if branding.get("login_accent_color"):
            context.workspace_login_accent = branding["login_accent_color"]
        context.brand_tagline = _("Sign in to your workspace")
    elif branding.get("not_found"):
        context.app_name = _("Workspace not found")
        context.brand_tagline = _("This workspace URL is not active or does not exist.")
        context.workspace_not_found = True

    context["show_footer_on_login"] = 0
    context.full_width = True
    context.body_class = "sneat-login-page"
    context.deploy_asset_version = (
        frappe.conf.get("deploy_asset_version") or context.get("build_version") or ""
    )

    return context
