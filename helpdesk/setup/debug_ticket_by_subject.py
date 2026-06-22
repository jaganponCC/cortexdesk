"""Debug a ticket by subject line."""

from helpdesk.setup.debug_ticket_email import execute as debug_execute


def execute(subject: str = "Ticket project testing"):
    debug_execute(subject=subject)
