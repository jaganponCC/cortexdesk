import frappe
from frappe import _
from frappe.model.document import Document


class CCMemberRole(Document):
    def validate(self):
        self.validate_unique_role_name()

    def validate_unique_role_name(self):
        if not self.role_name or not self.cc_organization:
            return
        existing = frappe.db.get_value(
            "CC Member Role",
            {
                "cc_organization": self.cc_organization,
                "role_name": self.role_name,
                "name": ["!=", self.name],
            },
            "name",
        )
        if existing:
            frappe.throw(
                _("Role name {0} already exists for this organisation.").format(
                    frappe.bold(self.role_name)
                )
            )

    def on_trash(self):
        if self.is_system:
            frappe.throw(_("System roles cannot be deleted."))
