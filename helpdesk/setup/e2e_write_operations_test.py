"""Exercise TicketFlow write paths (POST/PUT) on a local site.

Run: bench --site helpdesk.localhost execute helpdesk.setup.e2e_write_operations_test.execute
"""

from __future__ import annotations

import frappe
from frappe.exceptions import MandatoryError, QueryDeadlockError

from helpdesk.test_utils import make_agent, make_ticket


def execute(user: str = "platform@firecontrol.com") -> None:
    if not frappe.db.exists("User", user):
        user = "Administrator"

    frappe.set_user(user)
    from helpdesk.tenant.session import sync_session_organization_from_user

    sync_session_organization_from_user(user)

    results: list[tuple[str, bool, str]] = []
    results.append(_check("team_create", _check_team_create()))
    results.append(_check("team_create_requires_members", _check_team_requires_members()))
    results.append(_check("ticket_internal_comment", _check_internal_comment()))
    results.append(_check("ticket_reply_without_email", _check_reply_without_email()))
    results.append(_check("saved_reply_create", _check_saved_reply_create()))
    results.append(_check("ticket_status_update", _check_ticket_status_update()))

    print("\n--- E2E write operations ---")
    failed = 0
    for name, ok, detail in results:
        status = "PASS" if ok else "FAIL"
        print(f"{status}  {name}: {detail}")
        if not ok:
            failed += 1
    print("----------------------------")
    if failed:
        frappe.throw(f"E2E write operations failed ({failed} checks)")


def _check(name: str, result: tuple[bool, str]) -> tuple[str, bool, str]:
    ok, detail = result
    return (name, ok, detail)


def _commit() -> None:
    frappe.db.commit()


def _cleanup_doc(doctype: str, name: str) -> None:
    if name and frappe.db.exists(doctype, name):
        frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
        _commit()


def _default_project() -> str | None:
    return frappe.db.get_value(
        "CC Project",
        {"cc_organization": "FireControl", "active": 1},
        "name",
    )


def _make_ticket(**kwargs):
    if not kwargs.get("cc_project"):
        project = _default_project()
        if project:
            kwargs["cc_project"] = project
    for attempt in range(3):
        try:
            ticket = make_ticket(**kwargs)
            _commit()
            return ticket
        except QueryDeadlockError:
            frappe.db.rollback()
            if attempt == 2:
                raise
    raise RuntimeError("unreachable")


def _check_team_create() -> tuple[bool, str]:
    team_name = f"E2E Team {frappe.generate_hash(length=6)}"
    member = _active_agent_user()
    if not member:
        return False, "no active HD Agent user"

    try:
        team = frappe.get_doc(
            {
                "doctype": "HD Team",
                "team_name": team_name,
                "users": [{"user": member}],
            }
        ).insert(ignore_permissions=True)
        _commit()
        return True, team.name
    except Exception as exc:
        return False, str(exc)
    finally:
        _cleanup_doc("HD Team", team_name)


def _check_team_requires_members() -> tuple[bool, str]:
    team_name = f"E2E Empty Team {frappe.generate_hash(length=6)}"
    try:
        frappe.get_doc({"doctype": "HD Team", "team_name": team_name}).insert(
            ignore_permissions=True
        )
        return False, "expected MandatoryError for missing users"
    except MandatoryError:
        return True, "users required"
    except Exception as exc:
        return False, str(exc)
    finally:
        _cleanup_doc("HD Team", team_name)


def _check_internal_comment() -> tuple[bool, str]:
    ticket = _make_ticket(subject="E2E internal comment ticket")
    try:
        ticket.new_comment("E2E internal note")
        _commit()
        comment = frappe.get_last_doc(
            "HD Ticket Comment",
            filters={"reference_ticket": ticket.name},
        )
        return True, comment.name
    except Exception as exc:
        return False, str(exc)
    finally:
        _cleanup_doc("HD Ticket", ticket.name)


def _check_reply_without_email() -> tuple[bool, str]:
    from helpdesk.helpdesk.email_utils import outgoing_email_ready

    ticket = _make_ticket(subject="E2E reply without email ticket")
    had_outgoing = outgoing_email_ready()
    try:
        ticket.reply_via_agent(message="E2E reply body")
        _commit()
        comm = frappe.get_last_doc(
            "Communication",
            filters={"reference_doctype": "HD Ticket", "reference_name": ticket.name},
        )
        if not comm:
            return False, "communication not created"
        if not had_outgoing:
            queue_count = frappe.db.count(
                "Email Queue",
                {"reference_doctype": "HD Ticket", "reference_name": ticket.name},
            )
            if queue_count:
                return False, f"unexpected email queue rows: {queue_count}"
        return True, comm.name
    except Exception as exc:
        return False, str(exc)
    finally:
        _cleanup_doc("HD Ticket", ticket.name)


def _check_saved_reply_create() -> tuple[bool, str]:
    title = f"E2E Reply {frappe.generate_hash(length=6)}"
    try:
        doc = frappe.get_doc(
            {
                "doctype": "HD Saved Reply",
                "title": title,
                "scope": "Global",
                "message": "<p>E2E saved reply</p>",
            }
        ).insert(ignore_permissions=True)
        _commit()
        return True, doc.name
    except Exception as exc:
        return False, str(exc)
    finally:
        _cleanup_doc("HD Saved Reply", title)


def _check_ticket_status_update() -> tuple[bool, str]:
    ticket = _make_ticket(subject="E2E status update ticket")
    target = frappe.db.get_value(
        "HD Ticket Status",
        {"category": "Open", "enabled": 1},
        "name",
    )
    if not target:
        return False, "no open status"
    try:
        from helpdesk.api.doc import update_ticket_kanban_field

        update_ticket_kanban_field(
            doctype="HD Ticket",
            name=ticket.name,
            field="status",
            value=target,
        )
        _commit()
        current = frappe.db.get_value("HD Ticket", ticket.name, "status")
        return (current == target, current or "missing status")
    except Exception as exc:
        return False, str(exc)
    finally:
        _cleanup_doc("HD Ticket", ticket.name)


def _active_agent_user() -> str | None:
    row = frappe.db.get_value(
        "HD Agent",
        {"is_active": 1},
        "name",
        order_by="creation asc",
    )
    if row:
        return row
    agent = make_agent(f"e2e_team_agent_{frappe.generate_hash(length=6)}@example.com")
    return agent
