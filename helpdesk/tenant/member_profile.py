"""Org-scoped optional member profile fields (staff type, position, etc.)."""

from __future__ import annotations

import json

import frappe

DEFAULT_MEMBER_PROFILE_FIELDS = (
    {
        "fieldname": "staff_type",
        "label": "Staff type",
        "fieldtype": "Data",
        "show_on_create": 1,
        "show_in_list": 1,
        "show_on_profile": 1,
        "idx": 1,
    },
    {
        "fieldname": "position",
        "label": "Position",
        "fieldtype": "Data",
        "show_on_create": 1,
        "show_in_list": 1,
        "show_on_profile": 1,
        "idx": 2,
    },
)


def parse_member_profile(raw) -> dict:
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return {k: v for k, v in raw.items() if v is not None and str(v).strip() != ""}
    text = (raw or "").strip()
    if not text:
        return {}
    if text.startswith("{"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parse_member_profile(parsed)
        except (TypeError, ValueError):
            pass
    return {}


def serialize_member_profile(data: dict | None) -> dict:
    if not data:
        return {}
    return {k: (v.strip() if isinstance(v, str) else v) for k, v in data.items() if v not in (None, "")}


def apply_member_profile(row, data: dict | None) -> None:
    if data is None:
        return
    row.member_profile = serialize_member_profile(data)


def list_profile_field_defs(organization: str, *, enabled_only: bool = True) -> list[dict]:
    if not organization:
        return []
    filters = {"cc_organization": organization}
    if enabled_only:
        filters["enabled"] = 1
    rows = frappe.get_all(
        "CC Member Profile Field",
        filters=filters,
        fields=[
            "name",
            "fieldname",
            "label",
            "fieldtype",
            "options",
            "show_on_create",
            "show_in_list",
            "show_on_profile",
            "idx",
        ],
        order_by="idx asc, label asc",
    )
    for row in rows:
        if row.get("options"):
            row["option_list"] = [line.strip() for line in row["options"].splitlines() if line.strip()]
        else:
            row["option_list"] = []
    return rows


def flatten_member_profile(row) -> dict:
    """Expose configured profile keys on member list payloads."""
    profile = parse_member_profile(getattr(row, "member_profile", None) or row.get("member_profile"))
    org = getattr(row, "parent", None) or row.get("cc_organization")
    if not org:
        return profile
    defs = list_profile_field_defs(org)
    flat = {}
    for field in defs:
        key = field["fieldname"]
        if key in profile:
            flat[key] = profile[key]
    return flat


def seed_default_member_profile_fields(organization: str, fields=DEFAULT_MEMBER_PROFILE_FIELDS) -> None:
    if not organization or not frappe.db.exists("CC Organization", organization):
        return
    for spec in fields:
        name = f"{organization}-{spec['fieldname']}"
        if frappe.db.exists("CC Member Profile Field", name):
            continue
        frappe.get_doc(
            {
                "doctype": "CC Member Profile Field",
                "cc_organization": organization,
                "enabled": 1,
                **spec,
            }
        ).insert(ignore_permissions=True)
