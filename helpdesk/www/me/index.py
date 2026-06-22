import frappe

no_cache = 1


def get_context(context):
    from helpdesk.setup.portal_home import PORTAL_HOME_URL, get_portal_home_page

    target = get_portal_home_page(frappe.session.user)
    if target:
        frappe.flags.redirect_location = PORTAL_HOME_URL
        raise frappe.Redirect

    context.helpdesk_url = PORTAL_HOME_URL
    context.no_header = 1
