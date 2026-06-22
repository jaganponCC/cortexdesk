"""End-to-end smoke test for TicketFlow on a local site.

Run: bench --site helpdesk.localhost execute helpdesk.setup.e2e_smoke_test.execute
"""

from __future__ import annotations

import frappe


def execute(user: str = "platform@firecontrol.com") -> None:
    results: list[tuple[str, bool, str]] = []

    if not frappe.db.exists("User", user):
        user = "Administrator"

    frappe.set_user(user)
    from helpdesk.tenant.session import sync_session_organization_from_user

    sync_session_organization_from_user(user)

    results.append(_check("sla_default", _check_default_sla()))
    results.append(_check("ticket_list", _check_ticket_list()))
    results.append(_check("dashboard_number_card", _check_dashboard("number_card")))
    results.append(_check("dashboard_trend", _check_dashboard("trend")))
    results.append(_check("dashboard_master", _check_dashboard("master")))
    results.append(_check("scoped_statuses", _check_scoped_statuses()))
    results.append(_check("scoped_priorities", _check_scoped_priorities()))
    results.append(_check("creation_context", _check_creation_context()))
    results.append(_check("create_ticket", _check_create_ticket()))

    print("\n--- E2E smoke test ---")
    failed = 0
    for name, ok, detail in results:
        status = "PASS" if ok else "FAIL"
        print(f"{status}  {name}: {detail}")
        if not ok:
            failed += 1
    print("----------------------")
    if failed:
        frappe.throw(f"E2E smoke test failed ({failed} checks)")


def _check(name: str, result: tuple[bool, str]) -> tuple[str, bool, str]:
    ok, detail = result
    return (name, ok, detail)


def _check_default_sla() -> tuple[bool, str]:
    exists = frappe.db.exists(
        "HD Service Level Agreement", {"enabled": 1, "default_sla": 1}
    )
    return (bool(exists), exists or "no default SLA")


def _check_ticket_list() -> tuple[bool, str]:
    try:
        rows = frappe.get_list("HD Ticket", fields=["name"], limit_page_length=5)
        return True, f"{len(rows)} ticket(s)"
    except Exception as exc:
        return False, str(exc)


def _check_dashboard(dashboard_type: str) -> tuple[bool, str]:
    try:
        from helpdesk.api.dashboard import get_dashboard_data

        data = get_dashboard_data(dashboard_type, {})
        size = len(data) if isinstance(data, list) else 0
        return True, f"{size} item(s)"
    except Exception as exc:
        return False, str(exc)


def _check_scoped_statuses() -> tuple[bool, str]:
    try:
        from helpdesk.api.ticket_metadata import get_scoped_ticket_statuses

        rows = get_scoped_ticket_statuses()
        return True, f"{len(rows)} status(es)"
    except Exception as exc:
        return False, str(exc)


def _check_scoped_priorities() -> tuple[bool, str]:
    try:
        from helpdesk.api.ticket_metadata import get_scoped_ticket_priorities

        rows = get_scoped_ticket_priorities()
        return True, f"{len(rows)} priority(ies)"
    except Exception as exc:
        return False, str(exc)


def _check_creation_context() -> tuple[bool, str]:
    try:
        from helpdesk.api.tenant import get_ticket_creation_context

        ctx = get_ticket_creation_context()
        projects = len(ctx.get("projects") or [])
        can = ctx.get("can_create_ticket")
        return True, f"projects={projects} can_create={can}"
    except Exception as exc:
        return False, str(exc)


def _check_create_ticket() -> tuple[bool, str]:
    try:
        from helpdesk.helpdesk.doctype.hd_ticket.api import new

        project = frappe.db.get_value(
            "CC Project",
            {"cc_organization": "FireControl", "active": 1},
            "name",
        )
        doc = {
            "subject": "E2E smoke test ticket",
            "description": "<p>Automated smoke test — safe to delete.</p>",
            "priority": "Medium",
            "ticket_type": "Service Request",
        }
        if project:
            doc["cc_project"] = project
        ticket = new(doc)
        name = ticket.name if hasattr(ticket, "name") else ticket.get("name")
        return True, name
    except Exception as exc:
        return False, repr(exc) or type(exc).__name__
