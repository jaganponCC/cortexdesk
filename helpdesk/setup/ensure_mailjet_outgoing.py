"""Configure Mailjet SMTP as the default outgoing Email Account (outbound only).

Reads credentials from environment variables or site config (``frappe.conf``):

- ``MAILJET_API_KEY`` / ``mailjet_api_key``
- ``MAILJET_SECRET_KEY`` / ``mailjet_secret_key``
- ``MAILJET_FROM_EMAIL`` / ``mailjet_from_email`` (e.g. noreply@yourdomain.com)
- ``MAILJET_FROM_NAME`` / ``mailjet_from_name`` (optional)
- ``MAILJET_REPLY_TO`` / ``mailjet_reply_to`` (optional; defaults to FROM)

Run:

  bench --site <site> execute helpdesk.setup.ensure_mailjet_outgoing.execute

Production: set vars in ``docker/.env.production`` and run ``sync-local-to-production.sh``.
"""

from __future__ import annotations

import os

import frappe

ACCOUNT_NAME = "CortexDesk Mailjet"
SMTP_SERVER = "in-v3.mailjet.com"
SMTP_PORT = 587


def _config_value(env_key: str, conf_key: str) -> str:
    return (os.environ.get(env_key) or frappe.conf.get(conf_key) or "").strip()


def get_mailjet_config() -> dict[str, str]:
    from_email = _config_value("MAILJET_FROM_EMAIL", "mailjet_from_email")
    reply_to = _config_value("MAILJET_REPLY_TO", "mailjet_reply_to") or from_email
    return {
        "api_key": _config_value("MAILJET_API_KEY", "mailjet_api_key"),
        "secret_key": _config_value("MAILJET_SECRET_KEY", "mailjet_secret_key"),
        "from_email": from_email,
        "from_name": _config_value("MAILJET_FROM_NAME", "mailjet_from_name") or "CortexDesk",
        "reply_to": reply_to,
    }


def execute():
    cfg = get_mailjet_config()
    missing = [key for key in ("api_key", "secret_key", "from_email") if not cfg[key]]
    if missing:
        print(
            "Mailjet setup skipped — missing: "
            + ", ".join(f"MAILJET_{k.upper()}" for k in missing)
            + ". Set env vars or site config, then re-run."
        )
        return

    frappe.db.set_single_value("HD Settings", "skip_email_workflow", 0)

    for row in frappe.get_all("Email Account", filters={"default_outgoing": 1}, pluck="name"):
        if row != ACCOUNT_NAME:
            frappe.db.set_value("Email Account", row, "default_outgoing", 0)

    doc = frappe.get_doc("Email Account", ACCOUNT_NAME) if frappe.db.exists(
        "Email Account", ACCOUNT_NAME
    ) else frappe.new_doc("Email Account")

    doc.email_account_name = ACCOUNT_NAME
    doc.email_id = cfg["from_email"]
    doc.service = ""
    doc.enable_incoming = 0
    doc.default_incoming = 0
    doc.enable_outgoing = 1
    doc.default_outgoing = 1
    doc.use_tls = 1
    doc.use_ssl_for_outgoing = 0
    doc.smtp_server = SMTP_SERVER
    doc.smtp_port = SMTP_PORT
    doc.login_id_is_different = 1
    doc.login_id = cfg["api_key"]
    doc.password = cfg["secret_key"]
    doc.awaiting_password = 0
    doc.always_use_account_email_id_as_sender = 1
    if hasattr(doc, "always_use_reply_to"):
        doc.always_use_reply_to = 1
    if hasattr(doc, "reply_to_email"):
        doc.reply_to_email = cfg["reply_to"]

    _orig_in_test = frappe.in_test
    frappe.in_test = True
    try:
        doc.save(ignore_permissions=True)
    finally:
        frappe.in_test = _orig_in_test

    frappe.db.commit()
    print(f"Mailjet outgoing ready: {ACCOUNT_NAME} ({cfg['from_email']})")
    print(f"  SMTP: {SMTP_SERVER}:{SMTP_PORT} (TLS)")
    print(f"  Reply-To: {cfg['reply_to']}")
    print("  Incoming: disabled (outbound notifications only)")
