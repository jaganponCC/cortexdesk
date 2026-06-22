"""Restore HD Ticket Priority and HD Ticket Type on the current site.

Tries to copy rows from a previous Frappe site database on the same MariaDB host.
Falls back to standard Helpdesk / FireControl defaults when the old DB is unreachable.

  bench --site helpdesk.localhost execute helpdesk.setup.restore_old_site_metadata.execute
"""

from __future__ import annotations

import re

import frappe

from helpdesk.tenant.db_schema import physical_column_exists

OLD_DB_DEFAULT = "_551f0b6df1ed790b"
_DB_NAME_RE = re.compile(r"^_[0-9a-f]{16}$")


def execute(old_db: str = OLD_DB_DEFAULT) -> None:
    if not _DB_NAME_RE.match(old_db or ""):
        frappe.throw(f"Invalid old_db name: {old_db!r}")

    restored_from_old = False
    if _can_read_old_db(old_db):
        priority_count = _restore_priorities(old_db)
        type_count = _restore_ticket_types(old_db)
        restored_from_old = True
        print(
            f"Restored {priority_count} priorities and {type_count} ticket types from {old_db}."
        )
    else:
        priority_count, type_count = _restore_defaults()
        print(
            f"Old database unavailable — created {priority_count} priorities and {type_count} ticket types from defaults."
        )

    _ensure_hd_settings_defaults()
    frappe.db.commit()

    if restored_from_old:
        _apply_firecontrol_type_policy()


def _can_read_old_db(old_db: str) -> bool:
    try:
        frappe.db.sql(
            f"SELECT name FROM `{old_db}`.`tabHD Ticket Priority` LIMIT 1",
            as_dict=True,
        )
        return True
    except Exception:
        return False


def _restore_defaults() -> tuple[int, int]:
    from helpdesk.setup.install import add_default_ticket_priorities
    from helpdesk.setup.ticket_type import (
        create_fallback_ticket_type,
        create_ootb_ticket_types,
    )

    before_p = frappe.db.count("HD Ticket Priority")
    before_t = frappe.db.count("HD Ticket Type")
    add_default_ticket_priorities()
    create_fallback_ticket_type()
    create_ootb_ticket_types()
    return (
        frappe.db.count("HD Ticket Priority") - before_p,
        frappe.db.count("HD Ticket Type") - before_t,
    )


def _apply_firecontrol_type_policy() -> None:
    from helpdesk.patches.firecontrol_workflow_defaults import execute as apply_defaults

    apply_defaults()


def _restore_priorities(old_db: str) -> int:
    fields = ["name", "description", "disabled", "integer_value"]
    if physical_column_exists("HD Ticket Priority", "cc_organization"):
        fields.append("cc_organization")

    rows = frappe.db.sql(
        f"SELECT {', '.join(f'`{f}`' for f in fields)} FROM `{old_db}`.`tabHD Ticket Priority`",
        as_dict=True,
    )
    restored = 0
    for row in rows:
        if frappe.db.exists("HD Ticket Priority", row.name):
            doc = frappe.get_doc("HD Ticket Priority", row.name)
        else:
            doc = frappe.new_doc("HD Ticket Priority")
            doc.name = row.name

        doc.description = row.description
        doc.disabled = row.disabled or 0
        doc.integer_value = row.integer_value
        if "cc_organization" in fields and row.get("cc_organization"):
            if frappe.db.exists("CC Organization", row.cc_organization):
                doc.cc_organization = row.cc_organization
        doc.flags.ignore_permissions = True
        if frappe.db.exists("HD Ticket Priority", row.name):
            doc.save(ignore_permissions=True)
        else:
            doc.insert(ignore_permissions=True)
        restored += 1
    return restored


def _restore_ticket_types(old_db: str) -> int:
    rows = frappe.db.sql(
        f"""
        SELECT name, description, disabled, is_system, priority
        FROM `{old_db}`.`tabHD Ticket Type`
        ORDER BY name
        """,
        as_dict=True,
    )
    restored = 0
    for row in rows:
        if row.priority and not frappe.db.exists("HD Ticket Priority", row.priority):
            row.priority = None

        if frappe.db.exists("HD Ticket Type", row.name):
            doc = frappe.get_doc("HD Ticket Type", row.name)
        else:
            doc = frappe.new_doc("HD Ticket Type")
            doc.name = row.name

        doc.description = row.description
        doc.disabled = row.disabled or 0
        doc.is_system = row.is_system or 0
        doc.priority = row.priority
        doc.flags.ignore_permissions = True
        if frappe.db.exists("HD Ticket Type", row.name):
            doc.save(ignore_permissions=True)
        else:
            doc.insert(ignore_permissions=True)
        restored += 1
    return restored


def _ensure_hd_settings_defaults() -> None:
    if not frappe.db.get_single_value("HD Settings", "default_ticket_type"):
        if frappe.db.exists("HD Ticket Type", "Service Request"):
            frappe.db.set_single_value("HD Settings", "default_ticket_type", "Service Request")
        elif frappe.db.exists("HD Ticket Type", "Unspecified"):
            frappe.db.set_single_value("HD Settings", "default_ticket_type", "Unspecified")

    if not frappe.db.get_single_value("HD Settings", "default_priority"):
        if frappe.db.exists("HD Ticket Priority", "Medium"):
            frappe.db.set_single_value("HD Settings", "default_priority", "Medium")
