"""Org-scoped ticket statuses and priorities for TicketFlow."""

from __future__ import annotations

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


def _workspace_org(user: str | None = None) -> str | None:
    user = user or frappe.session.user
    return get_active_organization(user) or get_dashboard_organization()


def _scoped_filters(doctype: str, user: str | None = None) -> list[list] | None:
    """Global baseline (empty org) + current workspace custom rows."""
    org = _workspace_org(user)
    if not physical_column_exists(doctype, "cc_organization"):
        return None
    if not org:
        return [["cc_organization", "is", "not set"]]
    return [
        ["cc_organization", "is", "not set"],
        ["cc_organization", "=", org],
    ]


@frappe.whitelist()
@agent_only
def get_scoped_ticket_statuses() -> list[dict]:
    fields = [
        "name",
        "label_agent",
        "label_customer",
        "category",
        "color",
        "order",
        "enabled",
        "different_view",
        "cc_organization",
    ]
    if not physical_column_exists("HD Ticket Status", "cc_organization"):
        fields = [f for f in fields if f != "cc_organization"]

    rows = frappe.get_all(
        "HD Ticket Status",
        filters={"enabled": 1},
        or_filters=_scoped_filters("HD Ticket Status"),
        fields=fields,
        order_by="`tabHD Ticket Status`.order asc, name asc",
    )
    return rows


@frappe.whitelist()
@agent_only
def list_ticket_statuses_for_settings() -> list[dict]:
    """All statuses visible in settings for the active workspace."""
    fields = [
        "name",
        "label_agent",
        "label_customer",
        "category",
        "color",
        "order",
        "enabled",
        "different_view",
        "cc_organization",
    ]
    if not physical_column_exists("HD Ticket Status", "cc_organization"):
        fields = [f for f in fields if f != "cc_organization"]

    return frappe.get_all(
        "HD Ticket Status",
        or_filters=_scoped_filters("HD Ticket Status"),
        fields=fields,
        order_by="`tabHD Ticket Status`.order asc, name asc",
        ignore_permissions=False,
    )


@frappe.whitelist()
@agent_only
def get_scoped_ticket_priorities() -> list[dict]:
    fields = ["name", "integer_value", "description", "disabled", "cc_organization"]
    if not physical_column_exists("HD Ticket Priority", "cc_organization"):
        fields = [f for f in fields if f != "cc_organization"]

    filters = {"disabled": 0}
    return frappe.get_all(
        "HD Ticket Priority",
        filters=filters,
        or_filters=_scoped_filters("HD Ticket Priority"),
        fields=fields,
        order_by="integer_value desc",
    )


@frappe.whitelist()
@agent_only
def delete_ticket_status(name: str):
    if not name or name == "Closed":
        frappe.throw(_("The Closed status cannot be deleted."), frappe.ValidationError)

    require_org_ticket_settings_admin()
    doc = frappe.get_doc("HD Ticket Status", name)
    assert_org_scoped_metadata_doc(doc)

    in_use = frappe.db.count("HD Ticket", {"status": name})
    if in_use:
        frappe.throw(
            _("Cannot delete status {0}: {1} ticket(s) still use it.").format(
                frappe.bold(name), in_use
            ),
            frappe.ValidationError,
        )

    frappe.delete_doc("HD Ticket Status", name, ignore_permissions=True)
    return {"ok": True}


@frappe.whitelist()
@agent_only
def update_ticket_status(name: str, doc: dict | str):
    """Save status settings; rename doc when label_agent changes (autoname field)."""
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    status_doc = frappe.get_doc("HD Ticket Status", name)
    assert_org_scoped_metadata_doc(status_doc)

    new_label = (data.get("label_agent") or status_doc.label_agent or "").strip()
    if not new_label:
        frappe.throw(_("Label is required"), frappe.ValidationError)

    if new_label != status_doc.name and new_label != "Closed":
        if frappe.db.exists("HD Ticket Status", new_label):
            frappe.throw(
                _("A status named {0} already exists.").format(frappe.bold(new_label)),
                frappe.ValidationError,
            )
        with bypass_document_permissions():
            frappe.rename_doc(
                "HD Ticket Status",
                status_doc.name,
                new_label,
                merge=False,
            )
        status_doc = frappe.get_doc("HD Ticket Status", new_label)

    payload = {
        "label_agent": new_label,
        "label_customer": data.get("label_customer") or new_label,
        "category": data.get("category") or status_doc.category,
        "color": data.get("color") or status_doc.color,
        "order": data.get("order", status_doc.order),
        "enabled": data.get("enabled", status_doc.enabled),
        "different_view": data.get("different_view", status_doc.different_view),
    }
    if not payload["different_view"]:
        payload["label_customer"] = new_label

    status_doc.update(payload)
    status_doc.save(ignore_permissions=True)
    return status_doc.as_dict()


@frappe.whitelist()
@agent_only
def create_scoped_ticket_status(doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else doc
    org = _workspace_org()
    if org and physical_column_exists("HD Ticket Status", "cc_organization"):
        data["cc_organization"] = org
    data["doctype"] = "HD Ticket Status"
    return frappe.get_doc(data).insert(ignore_permissions=True).as_dict()


@frappe.whitelist()
@agent_only
def create_scoped_ticket_priority(doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    org = _workspace_org()
    if org and physical_column_exists("HD Ticket Priority", "cc_organization"):
        data["cc_organization"] = org
    doc = frappe.get_doc(data)
    inserted = doc.insert(ignore_permissions=True)
    from helpdesk.tenant.sla_priorities import sync_priority_to_default_sla

    sync_priority_to_default_sla(inserted.name, inserted.integer_value)
    return inserted.as_dict()


@frappe.whitelist()
@agent_only
def list_ticket_priorities_for_settings() -> list[dict]:
    fields = ["name", "integer_value", "description", "disabled", "cc_organization"]
    if not physical_column_exists("HD Ticket Priority", "cc_organization"):
        fields = [f for f in fields if f != "cc_organization"]

    return frappe.get_all(
        "HD Ticket Priority",
        or_filters=_scoped_filters("HD Ticket Priority"),
        fields=fields,
        order_by="integer_value desc, name asc",
        ignore_permissions=False,
    )


@frappe.whitelist()
@agent_only
def update_ticket_priority(name: str, doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    priority_doc = frappe.get_doc("HD Ticket Priority", name)
    assert_org_scoped_metadata_doc(priority_doc)

    new_name = (data.get("name") or priority_doc.name or "").strip()
    if not new_name:
        frappe.throw(_("Name is required"), frappe.ValidationError)

    if new_name != priority_doc.name:
        if frappe.db.exists("HD Ticket Priority", new_name):
            frappe.throw(
                _("A priority named {0} already exists.").format(frappe.bold(new_name)),
                frappe.ValidationError,
            )
        with bypass_document_permissions():
            frappe.rename_doc(
                "HD Ticket Priority",
                priority_doc.name,
                new_name,
                merge=False,
            )
        priority_doc = frappe.get_doc("HD Ticket Priority", new_name)

    priority_doc.update(
        {
            "integer_value": data.get("integer_value", priority_doc.integer_value),
            "description": data.get("description", priority_doc.description),
            "disabled": data.get("disabled", priority_doc.disabled),
        }
    )
    priority_doc.save(ignore_permissions=True)
    return priority_doc.as_dict()


@frappe.whitelist()
@agent_only
def delete_ticket_priority(name: str):
    if not name:
        frappe.throw(_("Priority is required."), frappe.ValidationError)

    require_org_ticket_settings_admin()
    doc = frappe.get_doc("HD Ticket Priority", name)
    assert_org_scoped_metadata_doc(doc)

    in_use = frappe.db.count("HD Ticket", {"priority": name})
    if in_use:
        frappe.throw(
            _("Cannot delete priority {0}: {1} ticket(s) still use it.").format(
                frappe.bold(name), in_use
            ),
            frappe.ValidationError,
        )

    frappe.delete_doc("HD Ticket Priority", name, ignore_permissions=True)
    return {"ok": True}


@frappe.whitelist()
@agent_only
def get_scoped_ticket_types() -> list[dict]:
    fields = ["name", "description", "priority", "disabled", "is_system", "cc_organization"]
    if not physical_column_exists("HD Ticket Type", "cc_organization"):
        fields = [f for f in fields if f != "cc_organization"]

    return frappe.get_all(
        "HD Ticket Type",
        filters={"disabled": 0},
        or_filters=_scoped_filters("HD Ticket Type"),
        fields=fields,
        order_by="name asc",
    )


@frappe.whitelist()
@agent_only
def list_ticket_types_for_settings() -> list[dict]:
    fields = ["name", "description", "priority", "disabled", "is_system", "cc_organization"]
    if not physical_column_exists("HD Ticket Type", "cc_organization"):
        fields = [f for f in fields if f != "cc_organization"]

    return frappe.get_all(
        "HD Ticket Type",
        or_filters=_scoped_filters("HD Ticket Type"),
        fields=fields,
        order_by="name asc",
        ignore_permissions=False,
    )


@frappe.whitelist()
@agent_only
def create_scoped_ticket_type(doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    org = _workspace_org()
    if org and physical_column_exists("HD Ticket Type", "cc_organization"):
        data["cc_organization"] = org
    data["doctype"] = "HD Ticket Type"
    data["is_system"] = 0
    return frappe.get_doc(data).insert(ignore_permissions=True).as_dict()


@frappe.whitelist()
@agent_only
def update_ticket_type(name: str, doc: dict | str):
    require_org_ticket_settings_admin()
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    type_doc = frappe.get_doc("HD Ticket Type", name)
    assert_org_scoped_metadata_doc(type_doc)

    if type_doc.is_system:
        frappe.throw(_("System issue types cannot be edited."), frappe.ValidationError)

    new_name = (data.get("name") or type_doc.name or "").strip()
    if not new_name:
        frappe.throw(_("Name is required"), frappe.ValidationError)

    if new_name != type_doc.name:
        if frappe.db.exists("HD Ticket Type", new_name):
            frappe.throw(
                _("An issue type named {0} already exists.").format(frappe.bold(new_name)),
                frappe.ValidationError,
            )
        with bypass_document_permissions():
            frappe.rename_doc(
                "HD Ticket Type",
                type_doc.name,
                new_name,
                merge=False,
            )
        type_doc = frappe.get_doc("HD Ticket Type", new_name)

    type_doc.update(
        {
            "description": data.get("description", type_doc.description),
            "priority": data.get("priority", type_doc.priority),
            "disabled": data.get("disabled", type_doc.disabled),
        }
    )
    type_doc.save(ignore_permissions=True)
    return type_doc.as_dict()


@frappe.whitelist()
@agent_only
def delete_ticket_type(name: str):
    if not name:
        frappe.throw(_("Issue type is required."), frappe.ValidationError)

    require_org_ticket_settings_admin()
    doc = frappe.get_doc("HD Ticket Type", name)
    if doc.is_system:
        frappe.throw(_("System issue types cannot be deleted."), frappe.ValidationError)

    assert_org_scoped_metadata_doc(doc)

    in_use = frappe.db.count("HD Ticket", {"ticket_type": name})
    if in_use:
        frappe.throw(
            _("Cannot delete issue type {0}: {1} ticket(s) still use it.").format(
                frappe.bold(name), in_use
            ),
            frappe.ValidationError,
        )

    frappe.delete_doc("HD Ticket Type", name, ignore_permissions=True)
    return {"ok": True}
