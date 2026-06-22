"""Org-scoped custom ticket form fields for TicketFlow."""

from __future__ import annotations

import json
import re

import frappe
from frappe import _

from helpdesk.tenant.db_schema import physical_column_exists
from helpdesk.tenant.list_filters import get_dashboard_organization
from helpdesk.tenant.session import get_active_organization
from helpdesk.utils import agent_only
from helpdesk.api.ticket_settings_permissions import (
    assert_org_scoped_metadata_doc,
    bypass_document_permissions,
    require_org_ticket_settings_admin,
)

_FIELDNAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _workspace_org(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    return get_active_organization(user) or get_dashboard_organization()


def _org_filters(org: str) -> list[list]:
    return [["cc_organization", "=", org]]


def _parse_options(options: str | None) -> list[str]:
    return [line.strip() for line in (options or "").split("\n") if line.strip()]


def _field_to_schema(row: dict) -> dict:
    return {
        "name": row.get("name"),
        "fieldname": row.get("fieldname"),
        "label": row.get("label"),
        "fieldtype": row.get("fieldtype"),
        "options": _parse_options(row.get("options")),
        "mandatory": bool(row.get("mandatory")),
        "show_on_create": bool(row.get("show_on_create")),
        "show_on_detail": bool(row.get("show_on_detail")),
        "show_in_list": bool(row.get("show_in_list")),
        "idx": row.get("idx") or 0,
    }


def _get_org_for_schema(
    organization: str | None = None, ticket_id: str | None = None
) -> str | None:
    if ticket_id:
        return frappe.db.get_value("HD Ticket", ticket_id, "cc_organization")
    return organization or _workspace_org()


def _fetch_schema_rows(org: str | None) -> list[dict]:
    if not org or not frappe.db.exists("DocType", "CC Ticket Form Field"):
        return []
    rows = frappe.get_all(
        "CC Ticket Form Field",
        filters={"cc_organization": org, "enabled": 1},
        fields=[
            "name",
            "fieldname",
            "label",
            "fieldtype",
            "options",
            "mandatory",
            "show_on_create",
            "show_on_detail",
            "show_in_list",
            "idx",
        ],
        order_by="idx asc, label asc",
        ignore_permissions=False,
    )
    return [_field_to_schema(row) for row in rows]


def parse_ticket_custom_values(raw: str | dict | None) -> dict:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except (TypeError, ValueError):
        return {}


def serialize_ticket_custom_values(values: dict | None) -> str:
    return json.dumps(values or {}, sort_keys=True)


def get_ticket_form_schema(
    organization: str | None = None,
    ticket_id: str | None = None,
    user: str | None = None,
) -> list[dict]:
    org = _get_org_for_schema(organization, ticket_id)
    return _fetch_schema_rows(org)


def validate_ticket_custom_values(ticket) -> None:
    if not physical_column_exists("HD Ticket", "cc_custom_field_values"):
        return

    org = ticket.get("cc_organization")
    if not org:
        return

    schema = _fetch_schema_rows(org)
    if not schema:
        ticket.cc_custom_field_values = serialize_ticket_custom_values({})
        return

    incoming = parse_ticket_custom_values(ticket.get("cc_custom_field_values"))
    if not incoming and not ticket.is_new():
        incoming = parse_ticket_custom_values(
            frappe.db.get_value("HD Ticket", ticket.name, "cc_custom_field_values")
        )

    cleaned: dict = {}
    schema_by_name = {row["fieldname"]: row for row in schema}

    for fieldname, meta in schema_by_name.items():
        value = incoming.get(fieldname)
        if meta["fieldtype"] == "MultiSelect":
            if value is None:
                value = []
            if isinstance(value, str):
                value = [part.strip() for part in value.split(",") if part.strip()]
            if not isinstance(value, list):
                frappe.throw(
                    _("{0} must be a list of options.").format(meta["label"]),
                    frappe.ValidationError,
                )
            invalid = [item for item in value if item not in meta["options"]]
            if invalid:
                frappe.throw(
                    _("Invalid option(s) for {0}: {1}").format(
                        meta["label"], ", ".join(invalid)
                    ),
                    frappe.ValidationError,
                )
            if meta["mandatory"] and not value:
                frappe.throw(
                    _("{0} is required.").format(meta["label"]),
                    frappe.ValidationError,
                )
            cleaned[fieldname] = value
            continue

        if value is None:
            value = ""
        value = str(value).strip()

        if meta["fieldtype"] == "Dropdown" and value and value not in meta["options"]:
            frappe.throw(
                _("Invalid option for {0}.").format(meta["label"]),
                frappe.ValidationError,
            )

        if meta["mandatory"] and not value:
            frappe.throw(
                _("{0} is required.").format(meta["label"]),
                frappe.ValidationError,
            )

        cleaned[fieldname] = value

    ticket.cc_custom_field_values = serialize_ticket_custom_values(cleaned)


@frappe.whitelist()
@agent_only
def get_scoped_ticket_form_schema(
    organization: str | None = None, ticket_id: str | None = None
) -> list[dict]:
    return get_ticket_form_schema(organization=organization, ticket_id=ticket_id)


@frappe.whitelist()
@agent_only
def update_ticket_custom_field_values(ticket_id: str, values: dict | str | None = None):
    """Persist org custom ticket form values via doc.save (not client set_value)."""
    if isinstance(values, str):
        values = frappe.parse_json(values)
    if values is not None and not isinstance(values, dict):
        frappe.throw(_("Invalid custom field values."), frappe.ValidationError)

    frappe.has_permission("HD Ticket", "write", ticket_id, throw=True)
    ticket = frappe.get_doc("HD Ticket", ticket_id)
    ticket.cc_custom_field_values = serialize_ticket_custom_values(values or {})
    validate_ticket_custom_values(ticket)
    ticket.save()
    return {
        "cc_custom_field_values": ticket.cc_custom_field_values,
        "custom_field_values": parse_ticket_custom_values(ticket.cc_custom_field_values),
    }


@frappe.whitelist()
@agent_only
def list_ticket_form_fields_for_settings() -> list[dict]:
    org = _workspace_org()
    if not org:
        return []
    return frappe.get_all(
        "CC Ticket Form Field",
        filters={"cc_organization": org},
        fields=[
            "name",
            "fieldname",
            "label",
            "fieldtype",
            "options",
            "mandatory",
            "show_on_create",
            "show_on_detail",
            "show_in_list",
            "enabled",
            "idx",
            "cc_organization",
        ],
        order_by="idx asc, label asc",
        ignore_permissions=False,
    )


@frappe.whitelist()
@agent_only
def create_scoped_ticket_form_field(doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    org = _workspace_org()
    if not org:
        frappe.throw(_("Select a workspace organisation first."), frappe.ValidationError)
    data["cc_organization"] = org
    data["doctype"] = "CC Ticket Form Field"
    return frappe.get_doc(data).insert(ignore_permissions=True).as_dict()


@frappe.whitelist()
@agent_only
def update_ticket_form_field(name: str, doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    field_doc = frappe.get_doc("CC Ticket Form Field", name)
    assert_org_scoped_metadata_doc(field_doc)

    payload = {
        "label": (data.get("label") or field_doc.label or "").strip(),
        "fieldname": (data.get("fieldname") or field_doc.fieldname or "").strip().lower(),
        "fieldtype": data.get("fieldtype") or field_doc.fieldtype,
        "options": data.get("options", field_doc.options),
        "mandatory": data.get("mandatory", field_doc.mandatory),
        "show_on_create": data.get("show_on_create", field_doc.show_on_create),
        "show_on_detail": data.get("show_on_detail", field_doc.show_on_detail),
        "show_in_list": data.get("show_in_list", field_doc.show_in_list),
        "enabled": data.get("enabled", field_doc.enabled),
        "idx": data.get("idx", field_doc.idx),
    }
    if not payload["label"]:
        frappe.throw(_("Label is required"), frappe.ValidationError)
    if not _FIELDNAME_RE.match(payload["fieldname"]):
        frappe.throw(_("Invalid fieldname."), frappe.ValidationError)

    if payload["fieldname"] != field_doc.fieldname:
        target_name = f"{field_doc.cc_organization}-{payload['fieldname']}"
        if frappe.db.exists("CC Ticket Form Field", target_name):
            frappe.throw(
                _("A field named {0} already exists in this organisation.").format(
                    frappe.bold(payload["fieldname"])
                ),
                frappe.ValidationError,
            )
        with bypass_document_permissions():
            frappe.rename_doc(
                "CC Ticket Form Field",
                field_doc.name,
                target_name,
                merge=False,
            )
        field_doc = frappe.get_doc("CC Ticket Form Field", target_name)

    field_doc.update(payload)
    field_doc.save(ignore_permissions=True)
    return field_doc.as_dict()


@frappe.whitelist()
@agent_only
def delete_ticket_form_field(name: str):
    require_org_ticket_settings_admin()
    field_doc = frappe.get_doc("CC Ticket Form Field", name)
    assert_org_scoped_metadata_doc(field_doc)
    frappe.delete_doc("CC Ticket Form Field", name, ignore_permissions=True)
    return {"ok": True}
