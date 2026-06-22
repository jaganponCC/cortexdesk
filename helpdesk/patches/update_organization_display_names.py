"""Update CC Organization display names for FireControl and CortexCraft branding."""

import frappe

from helpdesk.tenant.constants import (
    CORTEXCRAFT_ORG_DISPLAY_NAME,
    CORTEXCRAFT_ORG_SLUG,
    FIRECONTROL_ORG_DISPLAY_NAME,
    FIRECONTROL_ORG_NAME,
)


def execute():
    if frappe.db.exists("CC Organization", FIRECONTROL_ORG_NAME):
        frappe.db.set_value(
            "CC Organization",
            FIRECONTROL_ORG_NAME,
            "organization_name",
            FIRECONTROL_ORG_DISPLAY_NAME,
            update_modified=False,
        )

    cortexcraft = frappe.db.get_value(
        "CC Organization", {"slug": CORTEXCRAFT_ORG_SLUG, "active": 1}, "name"
    )
    if cortexcraft:
        frappe.db.set_value(
            "CC Organization",
            cortexcraft,
            "organization_name",
            CORTEXCRAFT_ORG_DISPLAY_NAME,
            update_modified=False,
        )

    frappe.db.commit()
