"""Test Mailjet SMTP by sending a real email via Frappe's email stack.

Usage (from repo root):
  docker compose -f docker/docker-compose.production.yml \\
    --env-file docker/.env.production --project-name cc-tickets-prod \\
    exec -T backend bench --site tickets.cortexcraft.com \\
    execute helpdesk.setup.test_email_send.execute \\
    --kwargs '{"to_email": "taj.shaik@cortexcraft.com"}'
"""

from __future__ import annotations

import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import frappe

ACCOUNT_NAME = "CortexDesk Mailjet"


def execute(to_email: str = "taj.shaik@cortexcraft.com"):
    # ── 1. Low-level direct SMTP test ────────────────────────────────────────
    account = frappe.get_doc("Email Account", ACCOUNT_NAME)
    api_key = account.login_id
    secret = account.get_password("password")
    from_email = account.email_id

    print(f"Testing direct SMTP: {api_key[:8]}... → {to_email}")
    try:
        ctx = ssl.create_default_context()
        s = smtplib.SMTP("in-v3.mailjet.com", 587, timeout=15)
        s.ehlo()
        s.starttls(context=ctx)
        s.ehlo()
        s.login(api_key, secret)

        msg = MIMEMultipart("alternative")
        msg["Subject"] = "CortexCraft Tickets — SMTP Test"
        msg["From"] = from_email
        msg["To"] = to_email
        body = MIMEText(
            "<h2>Mailjet SMTP test passed ✓</h2>"
            "<p>This email was sent directly via smtplib through Mailjet's SMTP relay "
            "(<code>in-v3.mailjet.com:587</code>).</p>"
            "<p>Configuration is working correctly.</p>",
            "html",
        )
        msg.attach(body)
        s.sendmail(from_email, [to_email], msg.as_string())
        s.quit()
        print("  Direct SMTP: SUCCESS")
    except Exception as e:
        print(f"  Direct SMTP FAILED: {e}")
        raise

    # ── 2. Frappe sendmail (uses the registered Email Account) ───────────────
    print("Testing frappe.sendmail...")
    try:
        frappe.sendmail(
            recipients=[to_email],
            subject="CortexCraft Tickets — Frappe sendmail Test",
            message=(
                "<h2>Frappe sendmail test ✓</h2>"
                "<p>This email was sent via <code>frappe.sendmail()</code> using the "
                f"<em>{ACCOUNT_NAME}</em> Email Account.</p>"
            ),
            now=True,
        )
        print("  frappe.sendmail: queued/sent")
    except Exception as e:
        print(f"  frappe.sendmail FAILED: {e}")
        raise

    print(f"\nBoth tests passed — check {to_email} inbox.")
