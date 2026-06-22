import json
import uuid
from datetime import timedelta
from email.utils import parseaddr

import frappe
from bs4 import BeautifulSoup
from frappe import _
from frappe.core.page.permission_manager.permission_manager import remove
from frappe.desk.form.assign_to import add as assign
from frappe.desk.form.assign_to import clear as clear_all_assignments
from frappe.desk.form.assign_to import get as get_assignees
from frappe.model.document import Document
from frappe.permissions import add_permission, update_permission_property
from frappe.query_builder import DocType, Order
from frappe.utils import add_to_date, getdate, now_datetime
from pypika.functions import Count
from pypika.queries import Query
from pypika.terms import Criterion

from helpdesk.helpdesk.doctype.hd_settings.helpers import (
    get_default_email_content,
    is_email_content_empty,
)
from helpdesk.helpdesk.doctype.hd_ticket_activity.hd_ticket_activity import (
    log_ticket_activity,
)
from helpdesk.helpdesk.email_utils import (
    default_outgoing_email_account,
    default_ticket_outgoing_email_account,
    get_agent_notification_reply_to,
    get_user_mailbox,
    outgoing_email_ready,
)
from helpdesk.helpdesk.ticket_urls import get_ticket_hub_ticket_url
from helpdesk.utils import (
    agent_only,
    capture_event,
    get_agents_team,
    get_customer,
    get_doc_room,
    is_admin,
    is_agent,
    publish_event,
)

from ..hd_notification.utils import clear as clear_notifications
from ..hd_service_level_agreement.utils import get_sla


class HDTicket(Document):
    @property
    def default_open_status(self):
        return frappe.db.get_value(
            "HD Service Level Agreement",
            self.sla,
            "default_ticket_status",
        ) or frappe.db.get_single_value("HD Settings", "default_ticket_status")

    @property
    def ticket_reopen_status(self):
        return frappe.db.get_value(
            "HD Service Level Agreement",
            self.sla,
            "ticket_reopen_status",
        ) or frappe.db.get_single_value("HD Settings", "ticket_reopen_status")

    def publish_update(self):
        room = get_doc_room("HD Ticket", self.name)
        publish_event(
            "helpdesk:ticket-update", room=room, data={"ticket_id": self.name}
        )

    def autoname(self):
        return self.name

    def before_insert(self):
        self.generate_key()

    def before_validate(self):
        self.check_update_perms()
        self.set_ticket_type()
        self.set_raised_by()
        self.set_priority()
        self.set_first_responded_on()
        self.set_feedback_values()
        self.set_default_status()
        self.set_status_category()
        self.set_sla()

        self.set_contact()
        self.set_customer()
        self.set_cc_scope()

    def set_cc_scope(self):
        # Column added by a migration patch; skip silently during initial install.
        if not frappe.db.has_column("User", "cc_default_organization"):
            return
        if self.get("cc_organization") and self.get("cc_project") and not self.is_new():
            return
        from helpdesk.tenant.membership import is_platform_admin, resolve_scope_for_new_ticket
        from helpdesk.tenant.session import get_active_organization

        user = frappe.session.user
        if not self.is_new() and (user == "Administrator" or is_platform_admin(user)):
            active = get_active_organization(user)
            if active and not self.get("cc_organization"):
                self.cc_organization = active
            return
        org, project = resolve_scope_for_new_ticket(
            user,
            explicit_organization=self.get("cc_organization"),
            explicit_project=self.get("cc_project"),
        )
        self.cc_organization = org
        self.cc_project = project

    def validate(self):
        self.validate_feedback()
        self.validate_resolution_on_close()
        self.validate_close_permission()
        self.validate_custom_form_fields()
        self.validate_builtin_form_fields()

    def validate_builtin_form_fields(self):
        if frappe.flags.get("kanban_field_update"):
            return
        from helpdesk.api.ticket_builtin_fields import validate_ticket_builtin_values

        validate_ticket_builtin_values(self)

    def validate_custom_form_fields(self):
        if frappe.flags.get("kanban_field_update"):
            return
        from helpdesk.api.ticket_form_fields import validate_ticket_custom_values

        validate_ticket_custom_values(self)

    def validate_close_permission(self):
        if self.is_new() or self.flags.get("ignore_validate"):
            return
        before = self.get_doc_before_save()
        if not before or not self.has_value_changed("status"):
            return
        from helpdesk.ticket_close import (
            is_closed_ticket_status,
            validate_ticket_close_permission,
        )

        if not is_closed_ticket_status(self.status):
            return
        if is_closed_ticket_status(before.status):
            return
        validate_ticket_close_permission(self)

    def validate_resolution_on_close(self):
        if self.is_new() or self.flags.get("ignore_validate"):
            return

        from helpdesk.tenant.customer import is_portal_customer

        if is_portal_customer(frappe.session.user):
            return

        before = self.get_doc_before_save()
        if not before or not self.has_value_changed("status"):
            return

        new_category = frappe.db.get_value("HD Ticket Status", self.status, "category")
        old_category = (
            frappe.db.get_value("HD Ticket Status", before.status, "category")
            if before.status
            else "Open"
        )
        if new_category != "Resolved" or old_category == "Resolved":
            return

        if self.feedback_rating or self.feedback:
            return

        if self._resolution_note_is_present():
            return

        frappe.throw(
            _(
                "Add resolution details or post a comment/reply before marking this ticket as {0}."
            ).format(self.status),
            frappe.ValidationError,
        )

    def _resolution_note_is_present(self):
        if self._has_text_content(self.resolution_details):
            return True
        if self.has_agent_replied:
            return True
        return self._has_substantive_ticket_comment()

    def _has_text_content(self, value: str | None) -> bool:
        if not value:
            return False
        from frappe.utils import strip_html

        return bool(strip_html(value).strip())

    def _has_substantive_ticket_comment(self):
        comments = frappe.get_all(
            "HD Ticket Comment",
            filters={"reference_ticket": self.name},
            pluck="content",
        )
        return any(self._has_text_content(comment) for comment in comments)

    def before_save(self):
        self.apply_sla()
        if not self.is_new():
            self.handle_ticket_activity_update()

        self.handle_email_feedback()

        if self.is_new():
            self.raised_outside_working_hours = (
                self.is_currently_outside_working_hours()
            )

    def _get_rendered_template(
        self, content: str, default_content: str, args: dict[str, str] | None = None
    ):
        if args is None:
            args = dict()
        template_args = {
            "doc": self.as_dict(),
        }
        for key, value in args.items():
            template_args[key] = value
        return frappe.render_template(
            default_content if is_email_content_empty(content) else content,
            template_args,
        )

    def handle_email_feedback(self):
        if (
            self.is_new()
            or self.via_customer_portal
            or self.feedback_rating
            or not self.has_value_changed("status")
            or not self.key
        ):
            return

        [is_email_feedback_enabled, email_feedback_status] = frappe.get_cached_value(
            "HD Settings",
            "HD Settings",
            ["enable_email_ticket_feedback", "send_email_feedback_on_status"],
        )

        send_feedback_email = int(is_email_feedback_enabled) and (
            email_feedback_status == self.status
            or email_feedback_status == ""
            and self.status == "Closed"
        )

        if not send_feedback_email:
            return

        last_communication = self.get_last_communication()

        url = f"{frappe.utils.get_url()}/ticket-feedback/new?key={self.key}"
        feedback_email_content = frappe.db.get_single_value(
            "HD Settings", "feedback_email_content"
        )
        default_feedback_email_content = get_default_email_content("share_feedback")
        try:
            frappe.sendmail(
                recipients=[self.raised_by],
                subject=f"Re: {self.subject}",
                message=self._get_rendered_template(
                    feedback_email_content,
                    default_feedback_email_content,
                    {"url": url},
                ),
                reference_doctype="HD Ticket",
                reference_name=self.name,
                now=True,
                in_reply_to=last_communication.name if last_communication else None,
                email_headers={"X-Auto-Generated": "hd-email-feedback"},
            )
            frappe.msgprint(_("Feedback email has been sent to the customer"))
        except Exception as e:
            frappe.throw(_("Could not send feedback email,due to: {0}").format(e))

    def after_insert(self):

        # Telemetry Event
        self.capture_ticket_created_telemetry_events()
        if self.subject != "Welcome to Helpdesk":
            log_ticket_activity(self.name, "created this ticket")
        publish_event("helpdesk:new-ticket")
        ticket_name = self.name
        created_by = frappe.session.user
        send_ack_email = frappe.db.get_single_value(
            "HD Settings", "send_acknowledgement_email"
        )
        frappe.db.after_commit.add(
            lambda tn=ticket_name, cu=created_by: notify_ticket_created(
                tn, acting_user=cu
            )
        )
        if not frappe.flags.initial_sync and send_ack_email:
            frappe.db.after_commit.add(
                lambda tn=ticket_name: send_ticket_acknowledgement(tn)
            )

        attachments = self.get("attachments") or []
        if self.get("description") or attachments:
            self.create_communication_via_contact(
                self.description or "",
                attachments=attachments,
                new_ticket=True,
            )
            self.handle_inline_media_new_ticket()

    def capture_ticket_created_telemetry_events(self):
        if self.subject == "Welcome to Helpdesk":
            return

        capture_event("ticket_created")
        if not self.via_customer_portal:
            capture_event("ticket_created_via_email")
        if self.via_customer_portal and not is_agent():
            capture_event("ticket_created_via_customer")

        if self.ticket_split_from:
            log_ticket_activity(
                self.name,
                "split the ticket from #{0}".format(self.ticket_split_from),
            )
            capture_event("ticket_split")

    def on_update(self):
        # flake8: noqa
        if self.status_category == "Open":
            if (
                self.get_doc_before_save()
                and self.get_doc_before_save().status_category != "Open"
            ):
                agents = self.get_assigned_agents()
                if agents:
                    for agent in agents:
                        if agent.name == frappe.session.user:
                            continue
                        self.notify_agent(agent.name, "Reaction")

        self.remove_assignment_if_not_in_team()
        if self._has_notification_watchers_field():
            self.sync_notification_watchers_from_changes()
        self.schedule_ticket_update_notifications()
        self.publish_update()
        self.capture_update_telemetry_events()

    def notify_agent(
        self,
        agent,
        notification_type="Assignment",
        message=None,
        acting_user=None,
    ):
        skip_user = acting_user if acting_user is not None else frappe.session.user
        if not agent or agent == skip_user:
            return
        if self._notification_exists(agent, notification_type):
            return
        doc = frappe.get_doc(
            frappe._dict(
                doctype="HD Notification",
                user_from=acting_user or frappe.session.user,
                reference_ticket=self.name,
                user_to=agent,
                notification_type=notification_type,
                message=message,
            )
        )
        doc.insert(ignore_permissions=True)
        self.add_notification_watcher(agent)
        self.send_agent_notification_email(agent, notification_type)

    def _has_notification_watchers_field(self) -> bool:
        from helpdesk.tenant.db_schema import physical_column_exists

        return physical_column_exists("HD Ticket", "notification_watchers")

    def add_notification_watcher(self, user):
        if not user or not self._has_notification_watchers_field():
            return
        watchers = set(self.get_notification_watcher_users())
        watchers.add(user)
        self.notification_watchers = json.dumps(sorted(watchers))
        frappe.db.set_value(
            "HD Ticket",
            self.name,
            "notification_watchers",
            self.notification_watchers,
            update_modified=False,
        )

    def get_notification_watcher_users(self):
        if not self._has_notification_watchers_field():
            return []
        raw = getattr(self, "notification_watchers", None)
        try:
            return [user for user in json.loads(raw or "[]") if user]
        except json.JSONDecodeError:
            return []

    def collect_stakeholder_users(self, organization=None, project=None):
        from helpdesk.tenant.organizations import (
            get_organization_agent_users,
            get_project_agent_users,
            get_project_member_users,
        )

        users: set[str] = set()
        project = project or getattr(self, "cc_project", None)
        organization = organization or getattr(self, "cc_organization", None)
        if project:
            users.update(get_project_member_users(project))
        elif organization:
            users.update(get_organization_agent_users(organization))
        for agent in self.get_assigned_agents() or []:
            if agent.get("name"):
                users.add(agent.name)
        raised = parseaddr(self.raised_by)[1] or self.raised_by
        if raised:
            users.add(raised)
        return users

    def sync_notification_watchers_from_changes(self):
        if not self._has_notification_watchers_field():
            return
        before = self.get_doc_before_save()
        if not before:
            return

        watchers = set(self.get_notification_watcher_users())
        watchers.update(
            self.collect_stakeholder_users(
                getattr(before, "cc_organization", None),
                getattr(before, "cc_project", None),
            )
        )
        watchers.update(
            self.collect_stakeholder_users(
                getattr(self, "cc_organization", None),
                getattr(self, "cc_project", None),
            )
        )
        self.notification_watchers = json.dumps(sorted(watchers))
        frappe.db.set_value(
            "HD Ticket",
            self.name,
            "notification_watchers",
            self.notification_watchers,
            update_modified=False,
        )

    def send_reply_email_to_agent(
        self, message: str = "Please check the latest update on the portal."
    ):
        if not outgoing_email_ready():
            return

        recipients = self.get_notification_recipient_emails(
            exclude_user=frappe.session.user
        )
        if not recipients:
            assigned_agents = self.get_assigned_agents()
            if not assigned_agents:
                return
            recipients = []
            seen: set[str] = set()
            for agent in assigned_agents:
                mailbox = get_user_mailbox(agent.get("name"))
                if mailbox and mailbox not in seen:
                    seen.add(mailbox)
                    recipients.append(mailbox)

        email_content = frappe.db.get_single_value(
            "HD Settings", "reply_email_to_agent_content"
        )
        default_email_content = get_default_email_content("reply_to_agents")
        rendered_message = self._get_rendered_template(
            email_content,
            default_email_content,
            {
                "ticket_url": self.agent_ticket_url(),
                "message": message,
            },
        )

        for recipient in recipients:
            try:
                frappe.sendmail(
                    recipients=[recipient],
                    subject=f"Re: {self.subject} - #{self.name}",
                    message=rendered_message,
                    reference_doctype="HD Ticket",
                    reference_name=self.name,
                    now=True,
                    **self._agent_email_sendmail_kwargs(),
                )
            except Exception as e:
                frappe.log_error(
                    message=(
                        f"Failed to send reply email to {recipient} "
                        f"for ticket {self.name}: {e}"
                    ),
                    title="Reply Email To Agent Failed",
                )

    def get_notification_recipient_emails(self, exclude_user=None):
        emails: list[str] = []
        seen: set[str] = set()
        for user in self.get_notification_watcher_users():
            if exclude_user and user == exclude_user:
                continue
            mailbox = get_user_mailbox(user)
            if mailbox and mailbox not in seen:
                seen.add(mailbox)
                emails.append(mailbox)
        return emails

    TRACKED_UPDATE_FIELDS = ("status", "priority", "cc_organization", "cc_project")

    def schedule_ticket_update_notifications(self):
        before = self.get_doc_before_save()
        if not before:
            return

        changes = {}
        labels = {
            "status": _("Status"),
            "priority": _("Priority"),
            "cc_organization": _("Organization"),
            "cc_project": _("Project"),
        }
        for field in self.TRACKED_UPDATE_FIELDS:
            if self.has_value_changed(field):
                changes[field] = {
                    "label": labels[field],
                    "from": before.get(field) or "—",
                    "to": self.get(field) or "—",
                }
        if not changes:
            return

        ticket_name = self.name
        changed_by = frappe.session.user
        frappe.db.after_commit.add(
            lambda tn=ticket_name, ch=changes, cb=changed_by: notify_ticket_updated(
                tn, ch, cb
            )
        )

    def send_ticket_update_emails(self, changes, changed_by):
        if self.skip_email_workflow() or not outgoing_email_ready():
            return
        if not frappe.db.get_single_value("HD Settings", "enable_ticket_update_email"):
            return

        recipients = self.get_notification_recipient_emails(exclude_user=changed_by)
        if not recipients:
            return

        email_content = frappe.db.get_single_value(
            "HD Settings", "ticket_update_email_content"
        )
        default_email_content = get_default_email_content("ticket_update")
        changes_html = "<br />".join(
            f"<strong>{data['label']}:</strong> {frappe.utils.escape_html(str(data['from']))} → {frappe.utils.escape_html(str(data['to']))}"
            for data in changes.values()
        )
        changed_by_name = (
            frappe.db.get_value("User", changed_by, "full_name") or changed_by
        )
        rendered = self._get_rendered_template(
            email_content,
            default_email_content,
            {
                "ticket_url": self.agent_ticket_url(),
                "changes_html": changes_html,
                "changed_by_name": changed_by_name,
            },
        )
        subject = _("Ticket #{0} updated: {1}").format(self.name, self.subject)

        for recipient in recipients:
            try:
                frappe.sendmail(
                    recipients=[recipient],
                    subject=subject,
                    message=rendered,
                    reference_doctype="HD Ticket",
                    reference_name=self.name,
                    now=True,
                    **self._agent_email_sendmail_kwargs(),
                )
            except Exception as e:
                frappe.log_error(
                    message=(
                        f"Failed to send ticket update email to {recipient} "
                        f"for ticket {self.name}: {e}"
                    ),
                    title="Ticket Update Email Failed",
                )

    def _notification_exists(self, agent, notification_type):
        filters = {
            "reference_ticket": self.name,
            "user_to": agent,
            "notification_type": notification_type,
        }
        if notification_type == "Assignment":
            filters["read"] = 0
        return frappe.db.exists("HD Notification", filters)

    def notify_project_agents_new_ticket(self, acting_user=None):
        if self.subject == "Welcome to Helpdesk":
            return

        from helpdesk.tenant.organizations import (
            get_organization_agent_users,
            get_project_agent_users,
            get_project_member_users,
        )

        acting = acting_user or frappe.session.user
        project = getattr(self, "cc_project", None)
        organization = getattr(self, "cc_organization", None)
        if project:
            stakeholders = get_project_member_users(project)
            agent_users = set(get_project_agent_users(project))
        elif organization:
            stakeholders = get_organization_agent_users(organization)
            agent_users = set(stakeholders)
        else:
            return

        assignees = {
            a.get("name")
            for a in (self.get_assigned_agents() or [])
            if a.get("name")
        }
        for user in stakeholders:
            if not user or user == acting or user in assignees:
                continue
            if user in agent_users:
                self.notify_agent(user, "New Ticket", acting_user=acting_user)
            else:
                self.send_new_ticket_email_to_stakeholder(user)

    def send_new_ticket_email_to_stakeholder(self, user: str):
        """Email project members who are not HD Agents (customers, developers, etc.)."""
        if self.skip_email_workflow() or not outgoing_email_ready():
            return
        if not frappe.db.get_single_value(
            "HD Settings", "enable_new_ticket_email_to_agent"
        ):
            return
        recipient = get_user_mailbox(user)
        if not recipient:
            return
        email_content = frappe.db.get_single_value(
            "HD Settings", "new_ticket_email_to_agent_content"
        )
        default_email_content = get_default_email_content("new_ticket_to_agent")
        subject = _("New ticket #{0}: {1}").format(self.name, self.subject)
        try:
            frappe.sendmail(
                recipients=[recipient],
                subject=subject,
                message=self._get_rendered_template(
                    email_content,
                    default_email_content,
                    {
                        "ticket_url": self.agent_ticket_url(),
                    },
                ),
                reference_doctype="HD Ticket",
                reference_name=self.name,
                now=True,
                **self._agent_email_sendmail_kwargs(),
            )
        except Exception as e:
            frappe.log_error(
                message=(
                    f"Failed to send new-ticket email to {recipient} "
                    f"for ticket {self.name}: {e}"
                ),
                title="New Ticket Stakeholder Email Failed",
            )

    def capture_update_telemetry_events(self):
        capture_event("ticket_updated")

        if self.has_value_changed("status"):
            capture_event("ticket_status_updated")
        if (
            self.has_value_changed("status_category")
            and self.status_category == "Resolved"
        ):
            capture_event("ticket_resolved")

    def set_ticket_type(self):
        if self.ticket_type:
            return
        self.ticket_type = (
            frappe.db.get_single_value("HD Settings", "default_ticket_type") or ""
        )

    def set_raised_by(self):
        if self.raised_by:
            return
        self.raised_by = frappe.session.user

    def set_contact(self):
        email_id = parseaddr(self.raised_by)[1]
        # flake8: noqa
        if email_id:
            if not self.contact:
                contact = frappe.db.get_value("Contact", {"email_id": email_id})
                if contact:
                    self.contact = contact

    def set_customer(self):
        """
        Update `Customer` if does not exist already. `Contact` is assumed
        to be set beforehand.
        """
        # Skip if `Customer` is already set
        if self.customer:
            return

        if self.contact:
            customer = get_customer(self.contact)

            # let agent assign the customer when one contact has more than one customer
            if len(customer) == 1:
                self.customer = customer[0]

    def set_priority(self):
        if self.priority:
            return
        self.priority = frappe.get_cached_value(
            "HD Ticket Type", self.ticket_type, "priority"
        ) or frappe.get_cached_value("HD Settings", "HD Settings", "default_priority")

    def set_first_responded_on(self):
        if self.is_new():
            return
        if self.first_responded_on:
            return

        old_status_category = (
            self.get_doc_before_save().status_category
            if self.get_doc_before_save()
            else None
        )
        is_closed_or_resolved = (
            old_status_category == "Open" and self.status_category == "Resolved"
        )

        if self.status_category == "Paused" or is_closed_or_resolved:
            self.first_responded_on = frappe.utils.now_datetime()

    def set_feedback_values(self):
        if not self.feedback:
            return
        feedback_option = frappe.get_doc("HD Ticket Feedback Option", self.feedback)
        self.feedback_rating = feedback_option.rating

    @property
    def has_agent_replied(self):
        return frappe.db.exists(
            "Communication",
            {
                "reference_doctype": "HD Ticket",
                "reference_name": self.name,
                "sent_or_received": "Sent",
            },
        )

    def validate_feedback(self):
        is_feedback_mandatory = frappe.get_cached_value(
            "HD Settings", "HD Settings", "is_feedback_mandatory"
        )
        if (
            self.feedback_rating
            or self.status_category != "Resolved"
            or is_agent()
            or not self.has_agent_replied
            or not is_feedback_mandatory
        ):
            return

        frappe.throw(
            _("Ticket must be resolved with a feedback"), frappe.ValidationError
        )

    def check_update_perms(self):
        if self.is_new() or is_agent() or not self.via_customer_portal:
            return
        old_doc = self.get_doc_before_save()
        is_closed = old_doc.status == "Closed"
        is_rated = bool(old_doc.feedback)
        if is_closed or is_rated:
            text = _("Closed or rated tickets cannot be updated by non-agents")
            frappe.throw(text, frappe.PermissionError)

    def handle_ticket_activity_update(self):
        """
        Handles the ticket activity update.
        Should be called inside on_update
        """
        field_maps = {
            "status": "status",
            "priority": "priority",
            "agent_group": "team",
            "ticket_type": "type",
            "contact": "contact",
            "sla": "SLA",
        }
        for field in [
            "status",
            "priority",
            "agent_group",
            "contact",
            "ticket_type",
            "sla",
        ]:
            if self.has_value_changed(field):
                value = self.as_dict()[field]
                if not value:
                    msg = f"cleared {field_maps[field]}"
                else:
                    msg = f"set {field_maps[field]} to {value}"

                log_ticket_activity(self.name, msg)

    def generate_key(self):
        self.key = uuid.uuid4()

    def remove_assignment_if_not_in_team(self):
        """
        Removes the assignment if the agent is not in the team.
        Should be called inside on_update
        """
        if self.is_new():
            return
        if not self.agent_group or (hasattr(self, "_assign") and not self._assign):
            return
        if self.has_value_changed("agent_group") and self.status_category == "Open":
            current_assigned_agent = self.get_assigned_agent()
            if not current_assigned_agent:
                return
            is_agent_in_assigned_team = self.agent_in_assigned_team(
                current_assigned_agent, self.agent_group
            )

            if (
                not is_agent_in_assigned_team
            ) and self.users_present_in_team_assignment_rule():
                clear_all_assignments("HD Ticket", self.name)

    def agent_in_assigned_team(self, agent, team):
        return frappe.db.exists(
            "HD Team Member",
            {
                "parent": team,
                "user": agent,
            },
        )

    def users_present_in_team_assignment_rule(self):
        if not self.agent_group:
            return False

        assignment_rule = frappe.db.get_value(
            "HD Team", self.agent_group, "assignment_rule"
        )
        if not assignment_rule:
            return False

        is_disabled = frappe.db.get_value(
            "Assignment Rule", assignment_rule, "disabled"
        )
        if is_disabled:
            return False

        users = frappe.get_all(
            "Assignment Rule User", filters={"parent": assignment_rule}
        )
        if not users:
            return False

        return True

    def set_single_assignee(self, user: str | None):
        """Replace ticket assignee; at most one user may be assigned."""
        clear_all_assignments("HD Ticket", self.name)
        if user:
            assign(
                {
                    "assign_to": [user],
                    "doctype": "HD Ticket",
                    "name": self.name,
                    "description": "",
                }
            )

    @frappe.whitelist()
    @agent_only
    def assign_agent(self, agent: str):
        self.set_single_assignee(agent)

    def get_assigned_agents(self):
        assignees = get_assignees({"doctype": "HD Ticket", "name": self.name})
        if len(assignees) > 0:
            names = [assignee.owner for assignee in assignees]
            return frappe.get_all("HD Agent", filters={"name": ["in", names]})

    def get_assigned_agent(self):
        # TODO: deprecate this
        # for some reason _assign is not set, maybe a framework bug?
        if hasattr(self, "_assign") and self._assign:
            assignees = json.loads(self._assign)
            if len(assignees) > 0:
                # TODO: temporary fix, remove this when only agents can be assigned to ticket
                exists = frappe.db.exists("HD Agent", assignees[0])
                if exists:
                    return assignees[0]

        assignees = get_assignees({"doctype": "HD Ticket", "name": self.name})
        if len(assignees) > 0:
            # TODO: temporary fix, remove this when only agents can be assigned to ticket
            return frappe.db.exists("HD Agent", assignees[0].owner)

        return None

    def on_trash(self):
        activities = frappe.db.get_all("HD Ticket Activity", {"ticket": self.name})
        for activity in activities:
            frappe.db.delete("HD Ticket Activity", activity)

        comments = frappe.db.get_all(
            "HD Ticket Comment", {"reference_ticket": self.name}
        )
        for comment in comments:
            frappe.db.delete("HD Ticket Comment", comment)

    def skip_email_workflow(self):
        skip: str = frappe.get_value("HD Settings", None, "skip_email_workflow") or "0"

        return bool(int(skip))

    def _resolve_sender_email(self, email_account_name, from_email_id):
        if not email_account_name:
            sender_email = self.sender_email()
            return sender_email, (sender_email.name if sender_email else None)

        if not frappe.db.exists("Email Account", email_account_name):
            frappe.throw(_("No Email Account found for {0}").format(from_email_id))

        sender_email = frappe._dict(name=email_account_name, email_id=from_email_id)
        return sender_email, email_account_name

    def instantly_send_email(self):
        check: str = (
            frappe.get_value("HD Settings", None, "instantly_send_email") or "0"
        )

        return bool(int(check))

    @frappe.whitelist()
    def get_last_communication(self):
        filters = {
            "reference_doctype": "HD Ticket",
            "reference_name": ["=", str(self.name)],
        }

        try:
            communication = frappe.get_last_doc(
                "Communication",
                filters=filters,
            )

            return communication
        except Exception:
            return None

    def last_communication_email(self):
        if not (communication := self.get_last_communication()):
            return

        if not communication.email_account:
            return

        email_account = frappe.get_doc("Email Account", communication.email_account)

        if not email_account.enable_outgoing:
            return

        return email_account

    def sender_email(self):
        """
        Find an email to use as sender. Fall back through multiple choices

        :return: `Email Account`
        """
        if email_account := self.last_communication_email():
            return email_account

        if email_account := default_ticket_outgoing_email_account():
            return email_account

        if email_account := default_outgoing_email_account():
            return email_account

    @property
    def portal_uri(self):
        root_uri = frappe.utils.get_url()
        return f"{root_uri}/helpdesk/my-tickets/{self.name}"

    def agent_ticket_url(self) -> str:
        return get_ticket_hub_ticket_url(self.name, self.cc_organization)

    def _agent_email_sendmail_kwargs(self) -> dict:
        reply_to = get_agent_notification_reply_to()
        return {"reply_to": reply_to} if reply_to else {}

    @frappe.whitelist()
    def new_comment(self, content: str, attachments: list[str] = []):
        if not is_agent():
            frappe.throw(
                _("You are not permitted to add a comment"), frappe.PermissionError
            )
        c = frappe.new_doc("HD Ticket Comment")
        c.commented_by = frappe.session.user
        c.content = content
        c.is_pinned = False
        c.reference_ticket = self.name
        c.save()
        for attachment in attachments:
            file_url = self._resolve_attachment_file_url(attachment)
            if file_url:
                self.attach_file_with_doc(
                    "HD Ticket Comment", c.name, file_url
                )

    @frappe.whitelist()
    @agent_only
    def reply_via_agent(
        self,
        message: str,
        from_email: dict | None = None,
        to: str | None = None,
        cc: str | None = None,
        bcc: str | None = None,
        attachments: list[str] = [],
    ):
        if not is_agent():
            frappe.throw(
                _("You are not permitted to reply as an agent"), frappe.PermissionError
            )
        skip_email_workflow = self.skip_email_workflow()
        medium = "" if skip_email_workflow else "Email"
        subject = f"Re: {self.subject}"
        from_email_id = from_email.get("email_id") if from_email else None
        email_account_name = from_email.get("email_account") if from_email else None
        sender = from_email_id or frappe.session.user
        recipients = to

        sender_email = None
        if not skip_email_workflow:
            sender_email, email_account_name = self._resolve_sender_email(
                email_account_name, from_email_id
            )

        if recipients == "Administrator":
            recipients = frappe.get_value("User", "Administrator", "email")

        communication = frappe.get_doc(
            {
                "bcc": bcc,
                "cc": cc,
                "communication_medium": medium,
                "communication_type": "Communication",
                "content": message,
                "doctype": "Communication",
                "email_account": email_account_name,
                "email_status": "Open",
                "recipients": recipients,
                "reference_doctype": "HD Ticket",
                "reference_name": self.name,
                "sender": sender,
                "sent_or_received": "Sent",
                "status": "Linked",
                "subject": subject,
            }
        )

        last_communication = self.get_last_communication()
        if last_communication and last_communication.message_id:
            communication.in_reply_to = last_communication.name

        communication.insert(ignore_permissions=True)
        capture_event("agent_replied")

        _attachments = []

        for attachment in attachments:
            file_url = frappe.db.get_value("File", attachment, "file_url")
            self.attach_file_with_doc("Communication", communication.name, file_url)
            self.attach_file_with_doc("HD Ticket", self.name, file_url)
            _attachments.append({"file_url": file_url})

        if skip_email_workflow or not frappe.db.get_single_value(
            "HD Settings", "enable_reply_email_via_agent"
        ):
            return

        if not sender_email or not outgoing_email_ready():
            return

        message = self.parse_content(message)

        reply_to_email = sender_email.email_id
        rendered_template: str | None = None
        if self.via_customer_portal:
            email_content = frappe.db.get_single_value(
                "HD Settings", "reply_via_agent_email_content"
            )
            default_email_content = get_default_email_content("reply_via_agent")
            try:
                rendered_template = self._get_rendered_template(
                    email_content,
                    default_email_content,
                    {"message": message, "ticket_url": self.portal_uri},
                )
            except Exception as e:
                frappe.throw(_("Could not an email due to: {0}").format(e))

        send_delayed = True
        send_now = False

        if self.instantly_send_email():
            send_delayed = False
            send_now = True

        try:
            frappe.sendmail(
                attachments=_attachments,
                bcc=bcc,
                cc=cc,
                communication=communication.name,
                delayed=send_delayed,
                expose_recipients="header",
                message=rendered_template if rendered_template is not None else message,
                as_markdown=True,
                now=send_now,
                recipients=recipients,
                reference_doctype="HD Ticket",
                reference_name=self.name,
                reply_to=reply_to_email,
                sender=reply_to_email,
                subject=subject,
                with_container=False,
                in_reply_to=(
                    last_communication.name if last_communication.name else None
                ),
            )
        except Exception as e:
            frappe.throw(_(e))

    @frappe.whitelist()
    # flake8: noqa
    def create_communication_via_contact(
        self, message: str, attachments: list[dict] = [], new_ticket: bool = False
    ):
        if not new_ticket and frappe.db.get_single_value(
            "HD Settings", "enable_reply_email_to_agent"
        ):
            self.add_notification_watcher(frappe.session.user)
            self.send_reply_email_to_agent(message)

        # if self.status_category == "Paused" and not new_ticket:
        if not new_ticket:
            self.status = self.ticket_reopen_status
            self.save(ignore_permissions=True)

        c = frappe.new_doc("Communication")
        c.communication_type = "Communication"
        c.communication_medium = "Email"
        c.sent_or_received = "Received"
        c.email_status = "Open"
        c.subject = f"Re: {self.subject}"
        c.sender = frappe.session.user
        c.content = message
        c.status = "Linked"
        c.reference_doctype = "HD Ticket"
        c.reference_name = self.name
        c.ignore_permissions = True
        c.ignore_mandatory = True
        c.save(ignore_permissions=True)

        _attachments = self.get("attachments") or attachments or []
        if not len(_attachments):
            return
        file_names = self._resolve_attachment_file_names(_attachments)
        if not file_names:
            return
        QBFile = frappe.qb.DocType("File")
        condition_name = [QBFile.name == name for name in file_names]
        frappe.qb.update(QBFile).set(QBFile.attached_to_name, c.name).set(
            QBFile.attached_to_doctype, "Communication"
        ).where(Criterion.any(condition_name)).run()

        # attach files to ticket
        file_urls = frappe.get_all(
            "File", filters={"attached_to_name": c.name}, pluck="file_url"
        )
        for url in file_urls:
            self.attach_file_with_doc("HD Ticket", self.name, url)

    def handle_inline_media_new_ticket(self):
        soup = BeautifulSoup(self.description, "html.parser")
        files = []  # List of file URLs
        for tag in soup.find_all(["img", "video"]):
            if tag.has_attr("src"):
                src = tag["src"]
                files.append(src)
        for f in files:
            file = frappe.db.exists(
                "File",
                {
                    "file_url": f,
                    "attached_to_doctype": ["is", "Not Set"],
                    "owner": frappe.session.user,
                },
            )
            if file:
                doc = frappe.get_doc("File", file)
                doc.attached_to_doctype = "HD Ticket"
                doc.attached_to_name = self.name
                doc.save()

    def send_agent_notification_email(self, agent, notification_type):
        if self.skip_email_workflow() or notification_type not in (
            "New Ticket",
            "Assignment",
        ):
            return

        if not outgoing_email_ready():
            frappe.log_error(
                message=(
                    "Outbound email is not ready (missing default outgoing account "
                    "or awaiting password). Skipped "
                    f"{notification_type} email for {agent} on ticket {self.name}."
                ),
                title="Agent Notification Email Skipped",
            )
            return

        if notification_type == "New Ticket":
            if not frappe.db.get_single_value(
                "HD Settings", "enable_new_ticket_email_to_agent"
            ):
                return
            content_field = "new_ticket_email_to_agent_content"
            default_type = "new_ticket_to_agent"
            subject = _("New ticket #{0}: {1}").format(self.name, self.subject)
        else:
            if not frappe.db.get_single_value(
                "HD Settings", "enable_assignment_email_to_agent"
            ):
                return
            content_field = "assignment_email_to_agent_content"
            default_type = "assignment_to_agent"
            subject = _("Assigned to ticket #{0}: {1}").format(self.name, self.subject)

        if not agent or not frappe.db.get_value("User", agent, "enabled"):
            return

        recipient = get_user_mailbox(agent)
        if not recipient:
            return

        email_content = frappe.db.get_single_value("HD Settings", content_field)
        default_email_content = get_default_email_content(default_type)

        try:
            frappe.sendmail(
                recipients=[recipient],
                subject=subject,
                message=self._get_rendered_template(
                    email_content,
                    default_email_content,
                    {
                        "ticket_url": self.agent_ticket_url(),
                    },
                ),
                reference_doctype="HD Ticket",
                reference_name=self.name,
                now=True,
                **self._agent_email_sendmail_kwargs(),
            )
        except Exception as e:
            frappe.log_error(
                message=(
                    f"Failed to send {notification_type} email to {recipient} "
                    f"for ticket {self.name}: {e}"
                ),
                title=f"Agent {notification_type} Email Failed",
            )

    def send_acknowledgement_email(self):
        if self.skip_email_workflow() or not outgoing_email_ready():
            return

        recipient = parseaddr(self.raised_by)[1] or get_user_mailbox(self.raised_by)
        if not recipient:
            return

        acknowledgement_email_content = frappe.db.get_single_value(
            "HD Settings", "acknowledgement_email_content"
        )
        default_acknowledgement_email_content = get_default_email_content(
            "acknowledgement"
        )

        try:
            frappe.sendmail(
                recipients=[recipient],
                subject=_("Ticket #{0}: We've received your request").format(self.name),
                message=self._get_rendered_template(
                    acknowledgement_email_content,
                    default_acknowledgement_email_content,
                    {
                        "ticket_url": self.portal_uri(),
                    },
                ),
                reference_doctype="HD Ticket",
                reference_name=self.name,
                now=True,
                expose_recipients="header",
                email_headers={"X-Auto-Generated": "hd-acknowledgement"},
            )
        except Exception as e:
            frappe.log_error(
                message=(
                    f"Could not send acknowledgement email for ticket {self.name} "
                    f"to {recipient}: {e}"
                ),
                title="Acknowledgement Email Failed",
            )

    @frappe.whitelist()
    def mark_seen(self):
        self.add_viewed(
            unique_views=True, force=True
        )  # Document class method, no way to add unique_views via document settings, hence used force and unique_views=True
        self.add_seen()
        clear_notifications(ticket=self.name)

    def get_escalation_rule(self):
        filters = [
            {
                "priority": self.priority,
                "team": self.agent_group,
                "ticket_type": self.ticket_type,
            },
            {
                "priority": self.priority,
                "team": self.agent_group,
            },
            {
                "priority": self.priority,
                "ticket_type": self.ticket_type,
            },
            {
                "team": self.agent_group,
                "ticket_type": self.ticket_type,
            },
            {
                "priority": self.priority,
            },
            {
                "team": self.agent_group,
            },
            {
                "ticket_type": self.ticket_type,
            },
        ]

        for i in range(len(filters)):
            try:
                f = {
                    **filters[i],
                    "is_enabled": True,
                }
                rule = frappe.get_last_doc("HD Escalation Rule", filters=f)
                if rule:
                    return rule
            except Exception:
                pass

    def set_sla(self):
        """
        Find an SLA to apply to this ticket.
        """
        if sla := get_sla(self):
            self.sla = sla.name

    def apply_sla(self):
        """
        Apply SLA if set.
        """
        if sla := frappe.get_last_doc("HD Service Level Agreement", {"name": self.sla}):
            sla.apply(self)

    def get_sla(self):
        return frappe.get_doc("HD Service Level Agreement", {"name": self.sla})

    def is_currently_outside_working_hours(self):
        """Return True if current time is outside this SLA's working hours."""

        sla = self.get_sla()
        current_date = getdate()
        now = now_datetime()

        current_td = timedelta(
            hours=now.hour,
            minutes=now.minute,
            seconds=now.second,
            microseconds=now.microsecond,
        )

        day_name = current_date.strftime("%A")
        Holiday = DocType("HD Holiday")

        # Check holidays for this SLA
        holidays = (
            frappe.qb.from_(Holiday)
            .select(Holiday.holiday_date)
            .where(Holiday.parent == sla.name)
            .run(pluck=True)
        )

        if current_date in holidays:
            return True

        working_hours = sla.get_working_hours()
        # No working hours today
        if day_name not in working_hours:
            return True

        start_time, end_time = working_hours[day_name]

        # Outside working hours
        if not (start_time <= current_td < end_time):
            return True
        return False

    def set_default_status(self):
        if self.is_new():
            self.status = self.default_open_status

    def set_status_category(self):
        self.status_category = self.status_category or frappe.get_value(
            "HD Ticket Status",
            self.status,
            "category",
        )

    # `on_communication_update` is a special method exposed from `Communication` doctype.
    # It is called when a communication is updated. Beware of changes as this effectively
    # is an external dependency. Refer `communication.py` of Frappe framework for more.
    # Since this is called from communication itself, `c` is the communication doc.
    def on_communication_update(self, c):
        # If communication is incoming, then it is a reply from customer, and ticket must
        # be reopened.
        # handle re opening tickets for email
        if c.sent_or_received == "Received":
            # check if agent has replied

            if self.has_agent_replied:
                self.status = self.ticket_reopen_status
            else:
                self.status = self.default_open_status
            # if received that means customer has replied
            self.last_customer_response = frappe.utils.now_datetime()
        # If communication is outgoing, it must be a reply from agent
        if c.sent_or_received == "Sent":
            # Ignore system notifications
            if c.communication_type and c.communication_type == "Automated Message":
                return
            # Set first response date if not set already
            self.first_responded_on = (
                self.first_responded_on or frappe.utils.now_datetime()
            )
            self.last_agent_response = frappe.utils.now_datetime()

            # TODO: remove this feature once we add automation feature
            if frappe.db.get_single_value("HD Settings", "auto_update_status"):
                self.status = frappe.db.get_single_value(
                    "HD Settings", "update_status_to"
                )

        # Fetch description from communication if not set already. This might not be needed
        # anymore as a communication is created when a ticket is created.
        self.description = self.description or c.content
        # Save the ticket, allowing for hooks to run.
        self.save()

    def attach_file_with_doc(self, doctype, docname, file_url):
        if frappe.db.exists(
            "File",
            {
                "file_url": file_url,
                "attached_to_doctype": doctype,
                "attached_to_name": docname,
            },
        ):
            return
        file_doc = frappe.new_doc("File")
        file_doc.attached_to_doctype = doctype
        file_doc.attached_to_name = docname
        file_doc.file_url = file_url
        file_doc.save(ignore_permissions=True)

    @staticmethod
    def _resolve_attachment_file_names(attachments: list) -> list[str]:
        names: list[str] = []
        for attachment in attachments or []:
            if isinstance(attachment, str):
                if frappe.db.exists("File", attachment):
                    names.append(attachment)
                continue
            name = attachment.get("name") if isinstance(attachment, dict) else None
            if name and frappe.db.exists("File", name):
                names.append(name)
                continue
            file_url = attachment.get("file_url") if isinstance(attachment, dict) else None
            if file_url:
                file_name = frappe.db.get_value("File", {"file_url": file_url}, "name")
                if file_name:
                    names.append(file_name)
        return names

    @staticmethod
    def _resolve_attachment_file_url(attachment) -> str | None:
        if isinstance(attachment, dict):
            if attachment.get("file_url"):
                return attachment["file_url"]
            if attachment.get("name"):
                return frappe.db.get_value("File", attachment["name"], "file_url")
            return None
        if isinstance(attachment, str):
            if attachment.startswith("/"):
                return attachment
            return frappe.db.get_value("File", attachment, "file_url")
        return None

    @staticmethod
    def default_list_data(show_customer_portal_fields=False):
        columns = [
            {
                "label": "ID",
                "type": "Int",
                "key": "name",
                "width": "auto",
            },
            {
                "label": "Subject",
                "type": "Data",
                "key": "subject",
                "width": "25rem",
            },
            {
                "label": "Status",
                "type": "Select",
                "key": "status",
                "width": "8rem",
            },
            {
                "label": "Raised by",
                "type": "Data",
                "key": "raised_by",
                "width": "12rem",
            },
            {
                "label": "Assign to",
                "type": "MultipleAvatar",
                "key": "_assign",
                "width": "8rem",
            },
            {
                "label": "Priority",
                "type": "Link",
                "options": "HD Ticket Priority",
                "key": "priority",
                "width": "8rem",
            },
            {
                "label": "Type",
                "type": "Link",
                "options": "HD Ticket Type",
                "key": "ticket_type",
                "width": "10rem",
            },
            {
                "label": "Project",
                "type": "Link",
                "options": "CC Project",
                "key": "cc_project",
                "width": "10rem",
            },
            {
                "label": "Created",
                "type": "Datetime",
                "key": "creation",
                "width": "10rem",
            },
            {
                "label": "Updated",
                "type": "Datetime",
                "key": "modified",
                "width": "10rem",
            },
            {
                "label": "Closed",
                "type": "Datetime",
                "key": "resolution_date",
                "width": "10rem",
            },
        ]
        customer_portal_columns = [
            {
                "label": "ID",
                "type": "Int",
                "key": "name",
                "width": "5rem",
            },
            {
                "label": "Subject",
                "type": "Data",
                "key": "subject",
                "width": "22rem",
            },
            {
                "label": "Status",
                "type": "Select",
                "key": "status",
                "width": "11rem",
            },
            {
                "label": "Priority",
                "type": "Link",
                "options": "HD Ticket Priority",
                "key": "priority",
                "width": "10rem",
            },
            {
                "label": "First response",
                "type": "Datetime",
                "key": "response_by",
                "width": "8rem",
            },
            {
                "label": "Resolution",
                "type": "Datetime",
                "key": "resolution_by",
                "width": "8rem",
            },
            {
                "label": "Team",
                "type": "Link",
                "options": "HD Team",
                "key": "agent_group",
                "width": "10rem",
            },
            {
                "label": "Created",
                "type": "Datetime",
                "key": "creation",
                "options": "Contact",
                "width": "8rem",
            },
        ]
        rows = [
            "name",
            "subject",
            "status",
            "raised_by",
            "priority",
            "ticket_type",
            "cc_project",
            "modified",
            "creation",
            "_assign",
            "resolution_date",
        ]
        return {
            "columns": (
                customer_portal_columns if show_customer_portal_fields else columns
            ),
            "rows": rows,
        }

    def parse_content(self, content):
        """
        Finds 'src' attribute of img/video and replaces it  with 'embed' attribute
        embed tag is important because framework replaces it with <img src="cid:content_id">
        this in turn is displayed as an image in the mail sent to the customer
        """
        if not content:
            return ""

        soup = BeautifulSoup(content, "html.parser")

        for tag in soup.find_all(["img", "video"]):
            if tag.name == "img":
                tag["embed"] = tag.get("src")
            elif tag.name == "video":
                tag["embed"] = tag.get("src")

        return str(soup)

    @staticmethod
    def filter_standard_fields(fields):
        for f in fields:
            if f["name"] in customer_not_allowed_fields:
                fields.remove(f)
        return fields


# Check if `user` has access to this specific ticket (`doc`). This implements extra
# permission checks which is not possible with standard permission system. This function
# is being called from hooks. `doc` is the ticket to check against
def has_permission(doc, user=None, ptype=None):
    if not user:
        user = frappe.session.user

    if ptype == "create" and doc.is_new():
        from helpdesk.tenant.permissions import can_create_ticket

        return can_create_ticket(user, doc)

    from helpdesk.tenant.permissions import (
        is_ticket_assigned_to_user,
        ticket_organization_access,
    )
    from helpdesk.tenant.session import is_global_administrator

    if (
        doc.contact == user
        or doc.raised_by == user
        or doc.owner == user
        or doc.customer in get_customer(user)
    ):
        if ticket_organization_access(doc, user, ptype=ptype):
            return True

    if is_global_administrator(user):
        return ticket_organization_access(doc, user, ptype=ptype)

    if not ticket_organization_access(doc, user, ptype=ptype):
        return False

    if not is_agent(user):
        return False

    enable_restrictions = frappe.db.get_single_value(
        "HD Settings", "restrict_tickets_by_agent_group"
    )
    if not enable_restrictions:
        return True
    show_tickets_without_team = frappe.db.get_single_value(
        "HD Settings", "do_not_restrict_tickets_without_an_agent_group"
    )
    if show_tickets_without_team and not doc.get("agent_group"):
        return True

    from helpdesk.tenant.permissions import user_has_project_ticket_access

    if user_has_project_ticket_access(doc, user):
        return True

    if is_ticket_assigned_to_user(doc, user):
        return True

    teams = get_agents_team()
    if any([team.get("ignore_restrictions") for team in teams]):
        return True

    team_names = [t.team_name for t in teams]
    exists = frappe.db.exists(
        "HD Team Member", {"parent": ["in", team_names], "user": frappe.session.user}
    )
    if exists and doc.get("agent_group") in team_names:
        return True

    return False


# Custom perms for list query. Only the `WHERE` part
# https://frappeframework.com/docs/user/en/python-api/hooks#modify-list-query
def permission_query(user):
    from helpdesk.tenant.permissions import (
        append_agent_ticket_scope,
        append_organization_filter,
        get_agent_ticket_list_sql,
        get_organization_filter_sql,
    )

    if not user:
        user = frappe.session.user
    from helpdesk.tenant.session import is_global_administrator, ticket_tenancy_ready

    if not ticket_tenancy_ready():
        return "1=0"

    org_filter = get_organization_filter_sql(user)
    if is_global_administrator(user):
        if not org_filter or org_filter == "__no_org__":
            return "1=0"
        return f"`tabHD Ticket`.cc_organization = {org_filter}"

    customer = get_customer(user)
    query = "(`tabHD Ticket`.owner = {user} OR `tabHD Ticket`.contact = {user} OR `tabHD Ticket`.raised_by = {user})".format(
        user=frappe.db.escape(user)
    )
    for c in customer:
        query += " OR `tabHD Ticket`.customer={customer}".format(
            customer=frappe.db.escape(c)
        )

    if not is_agent(user):
        return append_organization_filter(query, user)

    enable_restrictions = frappe.db.get_single_value(
        "HD Settings", "restrict_tickets_by_agent_group"
    )
    if not enable_restrictions:
        return get_agent_ticket_list_sql(user)

    show_tickets_without_team = frappe.db.get_single_value(
        "HD Settings", "do_not_restrict_tickets_without_an_agent_group"
    )

    teams = get_agents_team()

    if show_tickets_without_team:
        query += " OR (`tabHD Ticket`.agent_group is null OR `tabHD Ticket`.agent_group = '')"

    # If agent belongs to the team which has ignore_permission set to 1.
    # that means this team can see all the tickets without any restriction,
    # Event the other team's tickets.
    if any(team.get("ignore_restrictions") for team in teams):
        all_teams = frappe.get_all("HD Team", pluck="name")
        if not all_teams:
            return append_agent_ticket_scope(query, user)
        all_teams = ", ".join(f"'{team}'" for team in all_teams)
        query += f" OR (`tabHD Ticket`.agent_group in ({all_teams}))".format(
            all_teams=all_teams
        )
        if not show_tickets_without_team:
            query += " OR (`tabHD Ticket`.agent_group is null)"
        return append_agent_ticket_scope(query, user)

    query += (
        " OR (JSON_SEARCH(`tabHD Ticket`._assign, 'all', {user}) IS NOT NULL)".format(
            user=frappe.db.escape(user)
        )
    )

    team_names = [t.get("team_name") for t in teams]

    if not team_names:
        return append_agent_ticket_scope(query, user)

    team_names = ", ".join(f"'{team}'" for team in team_names)
    query += f" OR (`tabHD Ticket`.agent_group in ({team_names}))".format(
        team_names=team_names
    )
    return append_agent_ticket_scope(query, user)


def set_guest_ticket_creation_permission():
    doctype = "HD Ticket"
    add_permission(doctype, "Guest", 0)

    role = "Guest"
    permlevel = 0
    ptype = ["read", "write", "create", "if_owner"]

    for p in ptype:
        # update permissions
        update_permission_property(doctype, role, permlevel, p, 1)


def remove_guest_ticket_creation_permission():
    doctype = "HD Ticket"
    role = "Guest"
    permlevel = 0
    remove(doctype, role, permlevel, 1)


customer_not_allowed_fields = ["customer"]


def close_tickets_after_n_days():
    if frappe.db.get_single_value("HD Settings", "auto_close_tickets") == 0:
        return

    status, days_threshold = frappe.db.get_value(
        "HD Settings", "HD Settings", ["auto_close_status", "auto_close_after_days"]
    )

    tickets_to_close = (
        frappe.db.sql(
            """
                SELECT t.name
                FROM `tabHD Ticket` t
                INNER JOIN (
                    SELECT reference_name, MAX(communication_date) as last_communication_date
                    FROM `tabCommunication` 
                    WHERE reference_doctype = 'HD Ticket'
                    GROUP BY reference_name
                ) latest_comm ON t.name = latest_comm.reference_name
                WHERE t.status = %(status)s
                AND latest_comm.last_communication_date < DATE_SUB(NOW(), INTERVAL %(days_threshold)s DAY)
            """,
            {"days_threshold": days_threshold, "status": status},
            pluck="name",
        )
        or []
    )
    tickets_to_close = list(set(tickets_to_close))

    # cant do set_value because SLA will not be applied as setting directly to db and doc is not running.
    for ticket in tickets_to_close:
        doc = frappe.get_doc("HD Ticket", ticket)
        doc.status = "Closed"
        doc.flags.ignore_validate = True
        try:
            doc.save(ignore_permissions=True)
            # activity log for auto closing the ticket
            log_ticket_activity(
                doc.name,
                f"automatically closed the ticket after {days_threshold} day{'s' if days_threshold > 1 else ''} of inactivity",
            )
        except Exception as e:
            frappe.log_error(
                message=f"Failed to auto close ticket {doc.name} after {days_threshold} days. Error: {e}",
                title="Auto Close Ticket Failed",
            )
            continue

        frappe.db.commit()  # nosemgrep


def update_sla_status_in_ticket():
    stale_tickets = frappe.get_all(
        "HD Ticket",
        filters={
            "status_category": ["=", "Open"],
            "sla": ["is", "set"],
        },
        pluck="name",
    )
    for ticket in stale_tickets:
        doc = frappe.get_doc("HD Ticket", ticket)
        sla = frappe.get_doc("HD Service Level Agreement", doc.sla)
        sla.handle_agreement_status(doc)
        try:
            frappe.db.set_value(
                "HD Ticket",
                doc.name,
                "agreement_status",
                doc.agreement_status,
                update_modified=False,
            )

        except Exception as e:
            frappe.log_error(
                message=f"Failed to update agreement status for ticket {doc.name}. Error: {e}",
                title="Update SLA Status Failed",
            )
            continue
        frappe.db.commit()  # nosemgrep


def notify_ticket_created(ticket_name: str, acting_user: str | None = None):
    """Notify project agents and assignees after a new ticket is committed."""
    ticket = frappe.get_doc("HD Ticket", ticket_name)
    if ticket._has_notification_watchers_field():
        watchers = sorted(ticket.collect_stakeholder_users())
        frappe.db.set_value(
            "HD Ticket",
            ticket_name,
            "notification_watchers",
            json.dumps(watchers),
            update_modified=False,
        )
    ticket.notify_project_agents_new_ticket(acting_user=acting_user)
    for agent in ticket.get_assigned_agents() or []:
        ticket.notify_agent(agent.name, "Assignment", acting_user=acting_user)


def notify_ticket_updated(ticket_name: str, changes: dict, changed_by: str):
    ticket = frappe.get_doc("HD Ticket", ticket_name)
    ticket.send_ticket_update_emails(changes, changed_by)


def send_ticket_acknowledgement(ticket_name: str):
    """Send customer acknowledgement after ticket create (post-commit)."""
    ticket = frappe.get_doc("HD Ticket", ticket_name)
    ticket.send_acknowledgement_email()
