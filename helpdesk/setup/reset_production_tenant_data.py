"""
Remove transactional or all tenant data while keeping the Frappe Administrator login.

Usage:
  # Preview ticket-only wipe
  bench --site <site> execute helpdesk.setup.reset_production_tenant_data.execute \\
    --kwargs "{'confirm': 'RESET', 'dry_run': True}"

  # Delete tickets + related rows only
  bench --site <site> execute helpdesk.setup.reset_production_tenant_data.execute \\
    --kwargs "{'confirm': 'RESET'}"

  # Full production wipe (all orgs, users, tickets, test metadata) — keeps Administrator only
  bench --site <site> execute helpdesk.setup.reset_production_tenant_data.execute \\
    --kwargs "{'confirm': 'FULL_RESET', 'dry_run': True}"

  bench --site <site> execute helpdesk.setup.reset_production_tenant_data.execute \\
    --kwargs "{'confirm': 'FULL_RESET', 'reseed_cortexcraft': True}"
"""

from __future__ import annotations

import frappe
from frappe import _

from helpdesk.tenant.db_schema import physical_column_exists

PRESERVED_USERS = frozenset({"Administrator"})


def preview_full_reset():
    """Preview full reset counts (no deletes)."""
    return execute(confirm="FULL_RESET", dry_run=True)


def run_full_reset(reseed_cortexcraft: bool = True):
    """Wipe all tenant data except Administrator; optionally re-seed CortexCraft."""
    return execute(confirm="FULL_RESET", reseed_cortexcraft=reseed_cortexcraft)


def execute(
    confirm: str | None = None,
    dry_run: bool = False,
    reseed_cortexcraft: bool = True,
):
    if confirm == "RESET":
        counts = _preview_ticket_counts()
        print("Preview (ticket reset):", counts)
        if dry_run:
            print("Dry run — no data deleted.")
            return counts
        _delete_ticket_data()
        frappe.db.commit()
        print("Ticket data reset complete.")
        return counts

    if confirm == "FULL_RESET":
        counts = _preview_full_counts()
        print("Preview (full reset):", counts)
        if dry_run:
            print("Dry run — no data deleted.")
            return counts
        _delete_ticket_data()
        _delete_full_tenant_data()
        frappe.db.commit()
        if reseed_cortexcraft:
            _reseed_cortexcraft_workspace()
        frappe.db.commit()
        print("Full production reset complete. Only Administrator login preserved.")
        return counts

    frappe.throw(
        _(
            "Pass confirm='RESET' (tickets only) or confirm='FULL_RESET' "
            "(all tenant data except Administrator). Use dry_run=True to preview."
        ),
        frappe.ValidationError,
    )


def _preview_ticket_counts() -> dict:
    return {
        "hd_tickets": frappe.db.count("HD Ticket"),
        "communications": frappe.db.count(
            "Communication", {"reference_doctype": "HD Ticket"}
        ),
        "hd_notifications": frappe.db.count("HD Notification"),
        "hd_ticket_comments": frappe.db.count("HD Ticket Comment"),
        "todos": frappe.db.count("ToDo", {"reference_type": "HD Ticket"}),
    }


def _preview_full_counts() -> dict:
    counts = _preview_ticket_counts()
    counts.update(
        {
            "cc_organizations": frappe.db.count("CC Organization"),
            "cc_projects": frappe.db.count("CC Project"),
            "contacts": frappe.db.count("Contact"),
            "hd_agents": frappe.db.count("HD Agent"),
            "users": frappe.db.count(
                "User", {"name": ["not in", list(PRESERVED_USERS)]}
            ),
            "hd_articles": frappe.db.count("HD Article"),
            "hd_saved_replies": frappe.db.count("HD Saved Reply"),
            "org_ticket_statuses": _count_org_scoped("HD Ticket Status"),
            "org_ticket_priorities": _count_org_scoped("HD Ticket Priority"),
            "org_ticket_types": _count_org_scoped("HD Ticket Type"),
            "ticket_form_fields": frappe.db.count("CC Ticket Form Field"),
        }
    )
    return counts


def _count_org_scoped(doctype: str) -> int:
    if not physical_column_exists(doctype, "cc_organization"):
        return 0
    return frappe.db.count(doctype, [["cc_organization", "is", "set"]])


def _delete_ticket_data() -> None:
    for ticket in frappe.get_all("HD Ticket", pluck="name"):
        frappe.delete_doc("HD Ticket", ticket, force=True, ignore_permissions=True)

    for name in frappe.get_all(
        "Communication", filters={"reference_doctype": "HD Ticket"}, pluck="name"
    ):
        frappe.delete_doc("Communication", name, force=True, ignore_permissions=True)

    for name in frappe.get_all("HD Notification", pluck="name"):
        frappe.delete_doc("HD Notification", name, force=True, ignore_permissions=True)

    for name in frappe.get_all("HD Ticket Comment", pluck="name"):
        frappe.delete_doc("HD Ticket Comment", name, force=True, ignore_permissions=True)

    for name in frappe.get_all(
        "ToDo", filters={"reference_type": "HD Ticket"}, pluck="name"
    ):
        frappe.delete_doc("ToDo", name, force=True, ignore_permissions=True)


def _delete_full_tenant_data() -> None:
    _delete_kb_articles()
    _delete_docs("HD Saved Reply")
    _delete_org_scoped_metadata()
    _delete_docs("CC Ticket Form Field")
    _delete_docs("CC Project")
    _delete_docs("CC Organization")
    _delete_contacts()
    _delete_non_admin_agents()
    _clear_non_admin_sessions()
    _delete_non_admin_users()
    _clear_administrator_workspace_session()


def _delete_kb_articles() -> None:
    frappe.flags.allow_last_kb_article_delete = True
    try:
        for name in frappe.get_all("HD Article", pluck="name"):
            frappe.delete_doc("HD Article", name, force=True, ignore_permissions=True)
    finally:
        frappe.flags.allow_last_kb_article_delete = False

    for name in frappe.get_all(
        "HD Article Category",
        filters={"category_name": ["!=", "General"]},
        pluck="name",
    ):
        frappe.delete_doc(
            "HD Article Category", name, force=True, ignore_permissions=True
        )


def _delete_docs(doctype: str, filters: dict | list | None = None) -> None:
    for name in frappe.get_all(doctype, filters=filters or {}, pluck="name"):
        frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)


def _delete_org_scoped_metadata() -> None:
    for doctype in ("HD Ticket Status", "HD Ticket Priority", "HD Ticket Type"):
        if not physical_column_exists(doctype, "cc_organization"):
            continue
        filters: list = [["cc_organization", "is", "set"]]
        if doctype == "HD Ticket Type":
            filters.append(["is_system", "=", 0])
        for name in frappe.get_all(doctype, filters=filters, pluck="name"):
            frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)


def _delete_contacts() -> None:
    for name in frappe.get_all("Contact", pluck="name"):
        frappe.delete_doc("Contact", name, force=True, ignore_permissions=True)


def _delete_non_admin_agents() -> None:
    for name in frappe.get_all(
        "HD Agent", filters={"name": ["not in", list(PRESERVED_USERS)]}, pluck="name"
    ):
        frappe.delete_doc("HD Agent", name, force=True, ignore_permissions=True)


def _clear_non_admin_sessions() -> None:
    frappe.db.delete("Sessions", {"user": ["not in", list(PRESERVED_USERS)]})
    frappe.db.delete(
        "Activity Log",
        {"user": ["not in", list(PRESERVED_USERS)]},
    )


def _delete_non_admin_users() -> None:
    users = frappe.get_all(
        "User",
        filters={"name": ["not in", list(PRESERVED_USERS)]},
        pluck="name",
    )
    for user in users:
        if user in PRESERVED_USERS or user == "Guest":
            continue
        for perm in frappe.get_all(
            "User Permission", filters={"user": user}, pluck="name"
        ):
            frappe.delete_doc("User Permission", perm, force=True, ignore_permissions=True)
        frappe.delete_doc("User", user, force=True, ignore_permissions=True)


def _clear_administrator_workspace_session() -> None:
    from helpdesk.tenant.session import set_user_default_organization

    set_user_default_organization("Administrator", None)
    frappe.defaults.clear_user_default("cc_active_organization", "Administrator")


def _reseed_cortexcraft_workspace() -> None:
    from helpdesk.patches.ensure_cortexcraft_admin_org import execute as ensure_cortexcraft

    ensure_cortexcraft()
    frappe.clear_cache()
