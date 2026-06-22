import frappe

from helpdesk.tenant.constants import CORTEXCRAFT_ORG_DISPLAY_NAME, CORTEXCRAFT_ORG_SLUG


def execute():
    cortexcraft = ensure_cortexcraft_organization()
    project = ensure_cortexcraft_default_project(cortexcraft)
    ensure_administrator_org_membership(cortexcraft)
    ensure_administrator_agent_membership(project)
    frappe.db.commit()


def ensure_cortexcraft_organization() -> str:
    name = frappe.db.get_value(
        "CC Organization", {"slug": CORTEXCRAFT_ORG_SLUG, "active": 1}, "name"
    )
    if name:
        frappe.db.set_value(
            "CC Organization",
            name,
            "organization_name",
            CORTEXCRAFT_ORG_DISPLAY_NAME,
            update_modified=False,
        )
        return name
    doc = frappe.get_doc(
        {
            "doctype": "CC Organization",
            "organization_name": CORTEXCRAFT_ORG_DISPLAY_NAME,
            "slug": CORTEXCRAFT_ORG_SLUG,
            "active": 1,
            "email_domains": "",
        }
    ).insert(ignore_permissions=True)
    return doc.name


def ensure_cortexcraft_default_project(organization: str) -> str:
    existing = frappe.db.get_value(
        "CC Project",
        {"cc_organization": organization, "project_name": "General"},
        "name",
    )
    if existing:
        return existing
    doc = frappe.get_doc(
        {
            "doctype": "CC Project",
            "project_name": "General",
            "cc_organization": organization,
            "active": 1,
        }
    ).insert(ignore_permissions=True)
    return doc.name


def ensure_administrator_org_membership(organization: str) -> None:
    admin = "Administrator"
    org = frappe.get_doc("CC Organization", organization)
    if any(m.user == admin for m in org.members):
        return
    org.append(
        "members",
        {
            "user": admin,
            "email": admin,
            "member_role": "Agent",
            "active": 1,
        },
    )
    org.save(ignore_permissions=True)


def ensure_administrator_agent_membership(project: str) -> None:
    admin = "Administrator"
    if not frappe.db.exists("HD Agent", admin):
        frappe.get_doc(
            {
                "doctype": "HD Agent",
                "user": admin,
                "agent_name": "Administrator",
                "is_active": 1,
            }
        ).insert(ignore_permissions=True)

    doc = frappe.get_doc("CC Project", project)
    if any(m.user == admin for m in doc.members):
        return
    doc.append(
        "members",
        {
            "user": admin,
            "email": admin,
            "member_role": "Agent",
            "active": 1,
        },
    )
    doc.save(ignore_permissions=True)
