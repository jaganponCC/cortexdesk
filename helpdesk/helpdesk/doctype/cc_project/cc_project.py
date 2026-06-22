import frappe
from frappe import _
from frappe.model.document import Document


class CCProject(Document):
    def validate(self):
        self.validate_unique_name_per_org()

    def after_insert(self):
        self.add_managing_creator_as_agent()

    def after_save(self):
        self.ensure_agent_records_for_members()

    def add_managing_creator_as_agent(self):
        from helpdesk.tenant.membership import is_platform_admin, user_can_manage_projects
        from helpdesk.utils import get_email_id

        user = frappe.session.user
        if not user or user in ("Guest", "Administrator"):
            return
        roles = frappe.get_roles(user)
        if not (
            is_platform_admin(user)
            or "Agent Manager" in roles
            or "System Manager" in roles
            or "Agent" in roles
        ):
            return
        if not user_can_manage_projects(user, self.cc_organization):
            return
        if any(m.user == user for m in self.members):
            return
        doc = frappe.get_doc("CC Project", self.name)
        doc.append(
            "members",
            {
                "user": user,
                "email": get_email_id(user),
                "member_role": "Agent",
                "active": 1,
            },
        )
        doc.save(ignore_permissions=True)

    def ensure_agent_records_for_members(self):
        from helpdesk.tenant.membership import ensure_hd_agent_for_user

        for row in self.members:
            if row.active and row.member_role == "Agent" and row.user:
                ensure_hd_agent_for_user(row.user)

    def validate_unique_name_per_org(self):
        if not self.cc_organization or not self.project_name:
            return
        existing = frappe.db.exists(
            "CC Project",
            {
                "cc_organization": self.cc_organization,
                "project_name": self.project_name,
                "name": ["!=", self.name or ""],
            },
        )
        if existing:
            frappe.throw(
                _("Project {0} already exists for organisation {1}").format(
                    self.project_name, self.cc_organization
                )
            )
