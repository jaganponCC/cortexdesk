"""Set Google App Password on the default outgoing Email Account.

Run (password via env — never commit the value):
  CORTEXCRAFT_EMAIL_APP_PASSWORD='xxxx xxxx xxxx xxxx' \\
    bench --site <site> execute helpdesk.setup.configure_email_app_password.execute
"""

from __future__ import annotations

import os

import frappe


def execute():
    password = (os.environ.get("CORTEXCRAFT_EMAIL_APP_PASSWORD") or "").replace(" ", "")
    if not password:
        frappe.throw(
            "Set CORTEXCRAFT_EMAIL_APP_PASSWORD to the 16-character Google App Password."
        )

    account_name = frappe.db.get_value(
        "Email Account",
        {"default_outgoing": 1, "enable_outgoing": 1},
        "name",
    )
    if not account_name:
        frappe.throw("No default outgoing Email Account found.")

    doc = frappe.get_doc("Email Account", account_name)
    doc.password = password
    doc.awaiting_password = 0
    doc.enable_outgoing = 1
    doc.default_outgoing = 1
    doc.save(ignore_permissions=True)
    frappe.db.commit()

    from helpdesk.helpdesk.email_utils import outgoing_email_ready

    ready = outgoing_email_ready()
    print(f"Updated Email Account: {account_name} ({doc.email_id})")
    print(f"awaiting_password: {frappe.db.get_value('Email Account', account_name, 'awaiting_password')}")
    print(f"outgoing_email_ready: {ready}")

    if ready:
        try:
            frappe.sendmail(
                recipients=[doc.email_id],
                subject="CC-Tickets SMTP test",
                message="<p>If you received this, outbound email is working.</p>",
                now=True,
            )
            print(f"Test email queued/sent to {doc.email_id}")
        except Exception as e:
            print(f"Test send failed: {e}")
