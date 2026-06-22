import frappe
from frappe.query_builder import DocType, Query
from frappe.utils import validate_email_address


def query_get_one(q: Query) -> dict:
    r = q.run(as_dict=True)

    if len(r) != 1:
        return

    return r.pop()


def get_user_mailbox(user: str | None) -> str | None:
    """Return a deliverable email address for a User id, or None if invalid."""
    if not user:
        return None

    email = frappe.db.get_value("User", user, "email")
    if email and validate_email_address(email, throw=False):
        return email

    if validate_email_address(user, throw=False):
        return user

    return None


def outgoing_email_ready() -> bool:
    account = default_outgoing_email_account()
    if not account:
        return False
    if account.get("awaiting_password"):
        return False
    return bool(account.get("enable_outgoing"))


def default_outgoing_email_account():
    QBEmailAccount = DocType("Email Account")

    r = (
        frappe.qb.from_(QBEmailAccount)
        .select(QBEmailAccount.star)
        .where(QBEmailAccount.default_outgoing == 1)
        .limit(1)
    )

    return query_get_one(r)


def default_ticket_outgoing_email_account():
    QBEmailAccount = DocType("Email Account")
    QBImapFolder = DocType("IMAP Folder")

    r = (
        frappe.qb.from_(QBEmailAccount)
        .select(QBEmailAccount.star)
        .where(QBEmailAccount.default_outgoing == 1)
        .inner_join(QBImapFolder)
        .on(QBImapFolder.parent == QBEmailAccount.name)
        .where(QBImapFolder.append_to == "HD Ticket")
        .limit(1)
    )

    return query_get_one(r)


def get_agent_notification_reply_to() -> str | None:
    """Noreply / notifications reply-to for agent assignment emails."""
    import os

    reply_to = (os.environ.get("MAILJET_REPLY_TO") or frappe.conf.get("mailjet_reply_to") or "").strip()
    if reply_to:
        return reply_to

    account = default_outgoing_email_account()
    if not account:
        return None

    if account.get("reply_to_email"):
        return account.get("reply_to_email")
    return account.get("email_id")
