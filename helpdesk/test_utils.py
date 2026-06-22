from datetime import datetime

import frappe
from frappe.core.doctype.communication.test_communication import create_email_account
from frappe.utils import add_to_date, getdate

from helpdesk.api.settings.field_dependency import create_update_field_dependency
from helpdesk.integrations.erpnext.utils import create_customer_field
from helpdesk.utils import is_frappe_version

if is_frappe_version("16", above=True):
    from frappe.tests.utils import make_test_objects
else:
    from frappe.test_runner import make_test_objects


SLA_PRIORITY_NAME = "SLA Priority"
TEST_HOLIDAY_LIST_NAME = "Test Holiday List"


def before_tests():
    frappe.db.set_single_value("HD Settings", "skip_email_workflow", 0)  # nosemgrep
    frappe.db.set_single_value(
        "HD Settings", "enable_email_ticket_feedback", 0
    )  # nosemgrep
    frappe.db.set_single_value("HD Settings", "default_priority", None)
    # frappe.flags.mute_emails = True
    make_holiday_list()
    make_new_sla()
    make_test_objects("Email Domain", reset=True)
    real_default = frappe.db.get_value(
        "Email Account",
        {
            "default_outgoing": 1,
            "enable_outgoing": 1,
            "name": ["not like", "_Test%"],
        },
        "name",
    )
    create_email_account()
    if real_default and frappe.db.exists("Email Account", real_default):
        for row in frappe.get_all(
            "Email Account", filters={"default_outgoing": 1}, pluck="name"
        ):
            frappe.db.set_value("Email Account", row, "default_outgoing", 0)
        frappe.db.set_value("Email Account", real_default, "default_outgoing", 1)
    create_customer_field()
    frappe.db.commit()  # nosemgrep


def make_new_sla():
    condition = "doc.priority in ['High', 'Urgent', 'Low']"
    sla_doc = make_sla(SLA_PRIORITY_NAME, condition)
    sla_doc = sla_doc.reload()
    sla_doc.holiday_list = TEST_HOLIDAY_LIST_NAME

    sla_doc.support_and_resolution = []
    for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]:
        service_day = frappe.get_doc(
            {
                "doctype": "HD Service Day",
                "workday": day,
                "start_time": "10:00:00",
                "end_time": "18:00:00",
            }
        )
        sla_doc.append("support_and_resolution", service_day)

    low_priority = frappe.get_doc(
        {
            "doctype": "HD Service Level Priority",
            "default_priority": 0,
            "priority": "Low",
            "response_time": 60 * 60 * 24,
            "resolution_time": 60 * 60 * 72,
        }
    )

    medium_priority = frappe.get_doc(
        {
            "doctype": "HD Service Level Priority",
            "default_priority": 1,
            "priority": "Medium",
            "response_time": 60 * 60 * 8,
            "resolution_time": 60 * 60 * 24,
        }
    )

    high_priority = frappe.get_doc(
        {
            "doctype": "HD Service Level Priority",
            "default_priority": 0,
            "priority": "High",
            "response_time": 60 * 60 * 1,
            "resolution_time": 60 * 60 * 4,
        }
    )

    urgent_priority = frappe.get_doc(
        {
            "doctype": "HD Service Level Priority",
            "default_priority": 0,
            "priority": "Urgent",
            "response_time": 60 * 30,
            "resolution_time": 60 * 60 * 2,
        }
    )
    sla_doc.priorities = []
    sla_doc.append("priorities", low_priority)
    sla_doc.append("priorities", medium_priority)
    sla_doc.append("priorities", high_priority)
    sla_doc.append("priorities", urgent_priority)

    sla_doc.save()


def make_holiday_list():
    if not frappe.db.exists("HD Service Holiday List", TEST_HOLIDAY_LIST_NAME):
        # from_date = first date of current year
        from_date = datetime(datetime.today().year, 1, 1).date()
        to_date = datetime(datetime.today().year + 1, 1, 15).date()
        frappe.get_doc(
            {
                "doctype": "HD Service Holiday List",
                "holiday_list_name": TEST_HOLIDAY_LIST_NAME,
                "from_date": from_date,
                "to_date": to_date,
            }
        ).insert()


def make_sla(sla_name: str = "Test SLA", condition: str = ""):
    def_sla = frappe.get_doc("HD Service Level Agreement", "Default")
    sla_doc = frappe.copy_doc(def_sla)
    sla_doc.service_level = sla_name
    sla_doc.condition = condition
    sla_doc.default_sla = 0
    sla_doc.insert(ignore_if_duplicate=True, ignore_permissions=True)
    return sla_doc


def make_ticket(
    subject: str = "Test Ticket",
    description: str = "This is a test ticket.",
    save: bool = True,
    **args,
):
    """
    Creates a test HD Ticket with the given subject, description, priority, and ticket type.
    """
    ticket = frappe.get_doc(
        {"doctype": "HD Ticket", "subject": subject, "description": description, **args}
    )
    if save:
        ticket.insert(ignore_if_duplicate=True, ignore_permissions=True)
    return ticket


def create_agent(
    email: str, first_name: str | None = None, last_name: str | None = None
):
    """
    Creates a test agent user with the Agent role.
    """
    if not frappe.db.exists("User", email):
        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": first_name or email.split("@")[0],
                "last_name": last_name or "Agent",
                "send_welcome_email": 0,
            }
        )
        user.insert(ignore_permissions=True)
    else:
        user = frappe.get_doc("User", email)

    if "Agent" not in frappe.get_roles(email):
        user.add_roles("Agent")

    agent_name = f"{user.first_name} {user.last_name or ''}".strip()
    existing_agent = frappe.db.exists("HD Agent", {"user": email})
    if not existing_agent:
        frappe.get_doc(
            {
                "doctype": "HD Agent",
                "user": email,
                "agent_name": agent_name or email,
                "is_active": 1,
            }
        ).insert(ignore_permissions=True)

    return user


def get_current_week_monday(hours: int = 11):
    """
    Returns the current week's Monday date
    """

    current_date = getdate()
    # Get the current week's Monday
    monday = add_to_date(current_date, days=-current_date.weekday(), hours=hours)
    return monday


def get_priority_response_resolution_time(
    sla: str, priority: str, date=None, add_to_time: bool = True
):
    """
    Returns the expected response or resolution time for a given priority.
    """
    sla = frappe.get_doc("HD Service Level Agreement", sla)
    priorities = sla.get_priorities()
    high_priority = priorities[priority]
    first_response = high_priority.response_time
    resolution_time = high_priority.resolution_time
    if not add_to_time:
        return first_response, resolution_time

    date = date or get_current_week_monday()
    expected_response_by = add_to_date(date, seconds=first_response)

    expected_resolution_by = add_to_date(date, seconds=resolution_time)
    return expected_response_by, expected_resolution_by


def add_holiday(holiday_date, description="_Test Holiday"):
    """
    Adds a holiday to the system.
    """

    holiday_list_doc = frappe.get_doc("HD Service Holiday List", "Test Holiday List")
    holiday_list_doc.append(
        "holidays",
        {
            "holiday_date": holiday_date,
            "description": description,
        },
    )
    holiday_list_doc.save()


def remove_holidays():
    """
    Removes a holiday from the system.
    """
    holiday_list = frappe.get_doc("HD Service Holiday List", TEST_HOLIDAY_LIST_NAME)
    holiday_list.holidays = []
    holiday_list.save()


def create_field_dependency():
    parent_field = "ticket_type"
    child_field = "priority"
    mapping = '{"Unspecified":["Urgent","High"],"Question":["Medium","High"],"Bug":["Medium"],"Incident":["Urgent","High","Medium","Low"]}'
    enabled = 1
    fields_criteria = '{"display":{"enabled":true,"value":[{"label":"Any","value":"Any"}]},"mandatory":{"enabled":true,"value":[{"label":"Question","value":"Question"},{"label":"Bug","value":"Bug"}]}}'

    create_update_field_dependency(
        parent_field, child_field, mapping, enabled, fields_criteria
    )


def make_status(name: str = "Test Status", category: str = "Open"):
    if frappe.db.exists("HD Ticket Status", name):
        return frappe.get_doc("HD Ticket Status", name)

    doc = frappe.get_doc(
        {
            "doctype": "HD Ticket Status",
            "label_agent": name,
            "category": category,
            "is_default": 0,
        }
    )
    return doc.insert(ignore_if_duplicate=True)


def make_agent(email: str, first_name: str = "Test Agent"):
    """
    Creates a test user and HD Agent if they don't exist.
    Returns the user email.
    """
    if not frappe.db.exists("User", email):
        frappe.get_doc(
            {"doctype": "User", "first_name": first_name, "email": email}
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("HD Agent", {"user": email}):
        frappe.get_doc(
            {"doctype": "HD Agent", "user": email, "agent_name": first_name}
        ).insert(ignore_permissions=True)

    return email


def get_latest_ticket_communication(ticket_name: str):
    """
    Returns the latest Communication doc linked to the given HD Ticket.
    """
    name = frappe.get_all(
        "Communication",
        filters={
            "reference_doctype": "HD Ticket",
            "reference_name": ticket_name,
        },
        pluck="name",
        limit=1,
    )
    if not name:
        return None
    return frappe.get_doc("Communication", name[0])


def add_comment(
    ticket: str,
    content: str = "This is a test comment.",
    comment_by: str | None = None,
    save: bool = True,
):
    """
    Creates a test HD Ticket Comment for a given ticket.
    """
    comment = frappe.get_doc(
        {
            "doctype": "HD Ticket Comment",
            "reference_ticket": ticket,
            "content": content,
            "comment_by": comment_by,
        }
    )
    if save:
        return comment.insert()
    return comment


def make_team(team_name, members=[], disabled=False):
    """Create an HD Team with optional members. A default agent is created if no members are provided."""
    if not members:
        members = [make_agent("default_team_agent@example.com")]

    if frappe.db.exists("HD Team", team_name):
        team = frappe.get_doc("HD Team", team_name)
        team.disabled = disabled
        team.users = []
        for member in members:
            team.append("users", {"user": member})
        team.save(ignore_permissions=True)
        return team

    # Create new team - this will trigger after_insert which creates assignment rule
    team = frappe.get_doc(
        {
            "doctype": "HD Team",
            "team_name": team_name,
        }
    )
    for member in members:
        team.append("users", {"user": member})
    team.disabled = disabled
    team.insert(ignore_permissions=True)
    return team


def make_cc_organization(
    organization_name: str,
    slug: str | None = None,
    email_domains: str = "example.com",
) -> str:
    """Create or return a CC Organization tenant."""
    if frappe.db.exists("CC Organization", organization_name):
        return organization_name
    doc = frappe.get_doc(
        {
            "doctype": "CC Organization",
            "organization_name": organization_name,
            "slug": slug or organization_name.lower().replace(" ", "-"),
            "email_domains": email_domains,
            "active": 1,
        }
    ).insert(ignore_permissions=True)
    return doc.name


def make_cc_organization_member(
    organization: str,
    user: str,
    member_role: str = "Customer",
) -> None:
    """Add user to organisation members table."""
    org = frappe.get_doc("CC Organization", organization)
    for row in org.members:
        if row.user == user:
            return
    org.append(
        "members",
        {
            "user": user,
            "email": frappe.db.get_value("User", user, "email"),
            "member_role": member_role,
            "active": 1,
        },
    )
    org.save(ignore_permissions=True)


def make_cc_project(
    project_name: str,
    organization: str,
) -> str:
    """Create or return a CC Project under an organisation."""
    name = f"{organization}-{project_name}"
    if frappe.db.exists("CC Project", name):
        return name
    doc = frappe.get_doc(
        {
            "doctype": "CC Project",
            "project_name": project_name,
            "cc_organization": organization,
            "active": 1,
        }
    ).insert(ignore_permissions=True)
    return doc.name


def make_cc_project_member(
    project: str,
    user: str,
    member_role: str = "Customer",
) -> None:
    """Add user to a project members table."""
    doc = frappe.get_doc("CC Project", project)
    for row in doc.members:
        if row.user == user:
            if not row.active:
                row.active = 1
                doc.save(ignore_permissions=True)
            return
    doc.append(
        "members",
        {
            "user": user,
            "email": frappe.db.get_value("User", user, "email"),
            "member_role": member_role,
            "active": 1,
        },
    )
    doc.save(ignore_permissions=True)


def make_ticket_builtin_field(
    organization: str,
    fieldname: str = "due_date",
    label: str | None = None,
    options: str = "",
    mandatory: int = 0,
    show_on_create: int = 1,
    show_on_detail: int = 1,
    show_in_list: int = 0,
    enabled: int = 1,
    idx: int = 0,
) -> str:
    """Create or return a CC Ticket Builtin Field for an organisation."""
    from helpdesk.api.ticket_builtin_fields import BUILTIN_FIELD_CATALOG, ensure_org_builtin_fields

    ensure_org_builtin_fields(organization)
    name = f"{organization}-{fieldname}"
    if frappe.db.exists("CC Ticket Builtin Field", name):
        return name
    catalog = BUILTIN_FIELD_CATALOG.get(fieldname, {})
    doc = frappe.get_doc(
        {
            "doctype": "CC Ticket Builtin Field",
            "cc_organization": organization,
            "fieldname": fieldname,
            "label": label or catalog.get("label") or fieldname,
            "options": options or catalog.get("default_options") or "",
            "mandatory": mandatory,
            "show_on_create": show_on_create,
            "show_on_detail": show_on_detail,
            "show_in_list": show_in_list,
            "enabled": enabled,
            "idx": idx,
        }
    ).insert(ignore_permissions=True)
    return doc.name


def make_ticket_form_field(
    organization: str,
    fieldname: str = "site_code",
    label: str = "Site code",
    fieldtype: str = "Text",
    options: str = "",
    mandatory: int = 0,
    show_on_create: int = 1,
    show_on_detail: int = 1,
    show_in_list: int = 0,
    enabled: int = 1,
    idx: int = 0,
) -> str:
    """Create or return a CC Ticket Form Field for an organisation."""
    name = f"{organization}-{fieldname}"
    if frappe.db.exists("CC Ticket Form Field", name):
        return name
    doc = frappe.get_doc(
        {
            "doctype": "CC Ticket Form Field",
            "cc_organization": organization,
            "fieldname": fieldname,
            "label": label,
            "fieldtype": fieldtype,
            "options": options,
            "mandatory": mandatory,
            "show_on_create": show_on_create,
            "show_on_detail": show_on_detail,
            "show_in_list": show_in_list,
            "enabled": enabled,
            "idx": idx,
        }
    ).insert(ignore_permissions=True)
    return doc.name


def upload_test_file(file_name: str) -> str:
    """Upload an image from desk/src/assets/images/ as a standalone private File, returning its name."""
    file_path = frappe.get_app_path(
        "helpdesk", "..", "desk", "src", "assets", "images", file_name
    )
    with open(file_path, "rb") as f:
        content = f.read()
    file_doc = frappe.get_doc(
        {
            "doctype": "File",
            "file_name": file_name,
            "is_private": 1,
            "content": content,
        }
    ).insert(ignore_permissions=True)
    return file_doc.name
