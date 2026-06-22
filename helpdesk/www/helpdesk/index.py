import frappe
from frappe import _
from frappe.integrations.frappe_providers.frappecloud_billing import is_fc_site
from frappe.utils import cint, get_system_timezone
from frappe.utils.jinja_globals import is_rtl
from frappe.utils.telemetry import capture

no_cache = 1


def get_context(context):
    from helpdesk.setup.agent_home import AGENT_HOME_URL
    from helpdesk.tenant.customer import is_portal_customer
    from helpdesk.tenant.login_access import should_allow_helpdesk_login

    user = frappe.session.user
    path = (getattr(frappe.local, "request", None) and frappe.request.path) or ""
    portal_path = any(
        segment in path
        for segment in ("/helpdesk/my-tickets", "/helpdesk/kb-public", "/helpdesk/tickets/")
    )
    if (
        user
        and user != "Guest"
        and not is_portal_customer(user)
        and should_allow_helpdesk_login(user)
        and not portal_path
    ):
        frappe.local.flags.redirect_location = AGENT_HOME_URL
        raise frappe.Redirect

    frappe.db.commit()
    context.boot = get_boot()

    # telemetry
    if frappe.session.user != "Guest":
        capture("active_site", "helpdesk")
    return context


@frappe.whitelist(methods=["POST"], allow_guest=True)
def get_context_for_dev():
    if not frappe.conf.developer_mode:
        frappe.throw(_("This method is only meant for developer mode"))
    return get_boot()


def get_boot():
    return frappe._dict(
        {
            "default_route": get_default_route(),
            "site_name": frappe.local.site,
            "read_only_mode": frappe.flags.read_only,
            "csrf_token": frappe.sessions.get_csrf_token(),
            "setup_complete": cint(frappe.get_system_settings("setup_complete")),
            "is_fc_site": is_fc_site(),
            "session_user": frappe.session.user,
            "agent": get_agent_name(),
            "date_format": frappe.get_system_settings("date_format"),
            "time_format": frappe.get_system_settings("time_format"),
            "timezone": {
                "system": get_system_timezone(),
                "user": frappe.db.get_value("User", frappe.session.user, "time_zone")
                or get_system_timezone(),
            },
            "lang": frappe.local.lang,
            "dir": "rtl" if is_rtl() else "ltr",
        }
    )


def get_default_route():
    return "/helpdesk"


def get_agent_name():
    agent = frappe.db.get_value("HD Agent", {"user": frappe.session.user}, "name")
    if not agent:
        return None
    return agent
