"""Normalize persisted Cortexcraft / FireControl display names in the database."""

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

    for org_id in frappe.get_all(
        "CC Organization",
        filters={
            "organization_name": ["in", ["Cortexcraft", "cortexcraft", "CortexCraft"]],
        },
        pluck="name",
    ):
        frappe.db.set_value(
            "CC Organization",
            org_id,
            "organization_name",
            CORTEXCRAFT_ORG_DISPLAY_NAME,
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

    brand = frappe.db.get_single_value("HD Settings", "brand_name")
    if brand and brand.strip().lower() == "cortexcraft":
        frappe.db.set_single_value(
            "HD Settings", "brand_name", CORTEXCRAFT_ORG_DISPLAY_NAME, update_modified=False
        )

    frappe.db.commit()
