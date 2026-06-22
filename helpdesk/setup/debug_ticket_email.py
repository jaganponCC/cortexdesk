"""Inspect email delivery for recent HD Tickets."""

import frappe

from helpdesk.tenant.organizations import get_project_agent_users


def execute(ticket_id: str | None = None, subject: str | None = None):
    if ticket_id:
        tickets = [frappe.db.get_value("HD Ticket", ticket_id, ["name", "subject", "cc_project", "raised_by"], as_dict=True)]
    elif subject:
        tickets = frappe.get_all(
            "HD Ticket",
            filters={"subject": subject},
            fields=["name", "subject", "cc_project", "raised_by", "creation"],
            order_by="creation desc",
            limit=3,
        )
    else:
        tickets = frappe.get_all(
            "HD Ticket",
            fields=["name", "subject", "cc_project", "raised_by", "creation"],
            order_by="creation desc",
            limit=5,
        )

    for t in tickets:
        print(f"\n=== Ticket {t.name}: {t.subject} ===")
        print(f"  project: {t.cc_project}")
        print(f"  raised_by: {t.raised_by}")
        agents = get_project_agent_users(t.cc_project) if t.cc_project else []
        print(f"  project agents (HD Agent + member): {agents}")

        members = frappe.get_all(
            "CC Project Member",
            filters={"parent": t.cc_project, "active": 1},
            fields=["user", "member_role"],
        )
        print(f"  project members: {members}")

        for m in members:
            uid = m.user
            print(
                f"    {uid}: HD Agent={bool(frappe.db.exists('HD Agent', {'user': uid, 'is_active': 1}))}, "
                f"email={frappe.db.get_value('User', uid, 'email')}, "
                f"enabled={frappe.db.get_value('User', uid, 'enabled')}"
            )

        emails = frappe.get_all(
            "Email Queue",
            filters={"reference_doctype": "HD Ticket", "reference_name": t.name},
            fields=["name", "status", "creation", "error"],
            order_by="creation desc",
            limit=10,
        )
        print(f"  email queue ({len(emails)} rows):")
        for row in emails:
            print(f"    {row.creation} | {row.status} | err={row.error or '-'}")

        notifs = frappe.get_all(
            "HD Notification",
            filters={"reference_ticket": t.name},
            fields=["user_to", "notification_type", "creation"],
            order_by="creation desc",
            limit=10,
        )
        print(f"  notifications ({len(notifs)} rows):")
        for row in notifs:
            print(f"    {row.creation} | {row.notification_type} -> {row.user_to}")

        assignees = frappe.get_all(
            "ToDo",
            filters={
                "reference_type": "HD Ticket",
                "reference_name": t.name,
                "status": "Open",
            },
            fields=["allocated_to"],
        )
        print(f"  assignees: {[a.allocated_to for a in assignees]}")

    errors = frappe.get_all(
        "Error Log",
        filters={"error": ["like", "%Email%"]},
        fields=["name", "error", "creation"],
        order_by="creation desc",
        limit=5,
    )
    print("\n=== Recent email-related error logs ===")
    for row in errors:
        print(f"[{row.creation}] {row.error[:400]}")
