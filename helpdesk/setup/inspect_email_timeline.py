"""Compare email accounts and which account sent each ticket email."""

import frappe


def execute():
    accounts = frappe.get_all(
        "Email Account",
        fields=[
            "name",
            "email_id",
            "default_outgoing",
            "enable_outgoing",
            "awaiting_password",
            "smtp_server",
            "modified",
            "creation",
        ],
        order_by="modified desc",
    )
    print("=== Email Accounts ===")
    for a in accounts:
        default = " [DEFAULT OUTGOING]" if a.default_outgoing else ""
        print(
            f"  {a.name}{default}\n"
            f"    email={a.email_id} smtp={a.smtp_server} "
            f"awaiting_password={a.awaiting_password}\n"
            f"    modified={a.modified} created={a.creation}"
        )

    print("\n=== Email Queue for ticket 0016 vs 0017 ===")
    for tid in ("0016", "0017"):
        rows = frappe.db.sql(
            """
            SELECT eq.name, eq.status, eq.creation, eq.email_account, eq.error
            FROM `tabEmail Queue` eq
            WHERE eq.reference_doctype = 'HD Ticket' AND eq.reference_name = %s
            ORDER BY eq.creation ASC
            LIMIT 5
            """,
            tid,
            as_dict=True,
        )
        print(f"\nTicket {tid}:")
        for r in rows:
            err = (r.error or "")[:80].replace("\n", " ")
            print(f"  {r.creation} | acct={r.email_account} | {r.status} | {err}")

    print("\n=== Why bell works but mail does not ===")
    print(
        "Bell = HD Notification rows in MariaDB (no SMTP).\n"
        "Email = Email Queue -> SMTP server (needs valid default outgoing account)."
    )
