"""Print Email Account connection settings (no secrets)."""


def execute():
    import frappe

    rows = frappe.get_all(
        "Email Account",
        fields=[
            "name",
            "email_id",
            "service",
            "enable_incoming",
            "enable_outgoing",
            "default_incoming",
            "default_outgoing",
            "awaiting_password",
            "use_imap",
            "use_ssl",
            "use_tls",
            "use_starttls",
            "email_server",
            "incoming_port",
            "smtp_server",
            "smtp_port",
            "login_id",
            "login_id_is_different",
        ],
    )
    for row in rows:
        print(row)
