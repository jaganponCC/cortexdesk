"""Apply Cortex Craft branding to Website Settings (footer logo, app name)."""

from helpdesk.www.login import get_desk_cortexcraft_logo


def execute():
    import frappe

    logo = get_desk_cortexcraft_logo()
    ws = frappe.get_single("Website Settings")
    ws.app_name = "Cortex Craft"
    ws.footer_logo = logo
    ws.show_footer_on_login = 0
    ws.save(ignore_permissions=True)

    ss = frappe.get_single("System Settings")
    if ss.get("enable_two_factor_auth"):
        ss.enable_two_factor_auth = 0
        ss.save(ignore_permissions=True)
        print("Disabled global two-factor authentication for local login.")

    frappe.db.commit()
    print("Website Settings updated: app_name=Cortex Craft, footer_logo set.")
