"""Test IMAP and SMTP for the default outgoing Email Account (no secrets printed)."""


def execute():
    import frappe

    name = frappe.db.get_value(
        "Email Account",
        {"default_outgoing": 1, "enable_outgoing": 1},
        "name",
    )
    if not name:
        print("No default outgoing Email Account")
        return

    doc = frappe.get_doc("Email Account", name)
    print(f"Account: {name} ({doc.email_id})")
    print(
        f"incoming={doc.enable_incoming} outgoing={doc.enable_outgoing} "
        f"awaiting_password={doc.awaiting_password}"
    )
    print(
        f"IMAP: {doc.email_server}:{doc.incoming_port} ssl={doc.use_ssl} imap={doc.use_imap}"
    )
    print(
        f"SMTP: {doc.smtp_server}:{doc.smtp_port} tls={doc.use_tls} "
        f"starttls={doc.use_starttls} ssl_out={doc.use_ssl_for_outgoing}"
    )

    if doc.enable_outgoing:
        try:
            doc.validate_smtp_conn()
            print("SMTP: OK")
        except Exception as e:
            print(f"SMTP: FAILED — {e!s}")

    if doc.enable_incoming:
        try:
            doc.get_incoming_server()
            print("IMAP: OK")
        except Exception as e:
            print(f"IMAP: FAILED — {e!s}")
