from __future__ import annotations

import frappe

DEFAULT_MEMBER_ROLES = (
    {"role_name": "Admin", "permission_tier": "Agent", "sort_order": 1},
    {"role_name": "Technician", "permission_tier": "Developer", "sort_order": 2},
    {"role_name": "User", "permission_tier": "Customer", "sort_order": 3},
)

TIER_LABELS = {
    "Agent": "Admin",
    "Developer": "Technician",
    "Customer": "User",
}


def seed_default_member_roles(organization: str) -> None:
    """Create default Admin / Technician / User roles for an organisation."""
    if not organization or not frappe.db.exists("CC Organization", organization):
        return
    for spec in DEFAULT_MEMBER_ROLES:
        if frappe.db.exists(
            "CC Member Role",
            {"cc_organization": organization, "role_name": spec["role_name"]},
        ):
            continue
        frappe.get_doc(
            {
                "doctype": "CC Member Role",
                "role_name": spec["role_name"],
                "permission_tier": spec["permission_tier"],
                "cc_organization": organization,
                "sort_order": spec["sort_order"],
                "is_system": 1,
                "active": 1,
            }
        ).insert(ignore_permissions=True)


def resolve_permission_tier(
    member_role: str | None,
    cc_member_role: str | None = None,
) -> str:
    if cc_member_role and frappe.db.exists("CC Member Role", cc_member_role):
        tier = frappe.db.get_value("CC Member Role", cc_member_role, "permission_tier")
        if tier:
            return tier
    return member_role or "Customer"


def resolve_member_role_label(
    member_role: str | None,
    cc_member_role: str | None = None,
) -> str:
    if cc_member_role and frappe.db.exists("CC Member Role", cc_member_role):
        label = frappe.db.get_value("CC Member Role", cc_member_role, "role_name")
        if label:
            return label
    return TIER_LABELS.get(member_role or "", member_role or "")


def get_member_role_for_tier(organization: str, permission_tier: str) -> str | None:
    rows = frappe.get_all(
        "CC Member Role",
        filters={
            "cc_organization": organization,
            "permission_tier": permission_tier,
            "active": 1,
            "is_system": 1,
        },
        fields=["name"],
        order_by="sort_order asc, name asc",
        limit=1,
    )
    if rows:
        return rows[0].name
    rows = frappe.get_all(
        "CC Member Role",
        filters={
            "cc_organization": organization,
            "permission_tier": permission_tier,
            "active": 1,
        },
        fields=["name"],
        order_by="sort_order asc, name asc",
        limit=1,
    )
    return rows[0].name if rows else None


def get_member_role_by_name(organization: str, role_name: str) -> str | None:
    rows = frappe.get_all(
        "CC Member Role",
        filters={
            "cc_organization": organization,
            "role_name": role_name,
            "active": 1,
        },
        fields=["name"],
        order_by="sort_order asc, name asc",
        limit=1,
    )
    return rows[0].name if rows else None


def ensure_member_role(
    organization: str,
    role_name: str,
    permission_tier: str,
    *,
    sort_order: int = 99,
    is_system: int = 0,
) -> str:
    existing = get_member_role_by_name(organization, role_name)
    if existing:
        return existing
    doc = frappe.get_doc(
        {
            "doctype": "CC Member Role",
            "role_name": role_name,
            "permission_tier": permission_tier,
            "cc_organization": organization,
            "sort_order": sort_order,
            "is_system": is_system,
            "active": 1,
        }
    ).insert(ignore_permissions=True)
    return doc.name


def sync_member_row_roles(row, organization: str) -> None:
    """Keep member_role (permission tier) aligned with cc_member_role."""
    tier = resolve_permission_tier(row.member_role, row.get("cc_member_role"))
    row.member_role = tier
    if not row.get("cc_member_role"):
        linked = get_member_role_for_tier(organization, tier)
        if linked:
            row.cc_member_role = linked
