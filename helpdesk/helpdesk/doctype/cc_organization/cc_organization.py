import frappe
from frappe import _
from frappe.model.document import Document

from helpdesk.tenant.archive import _ensure_unique_org_identity


class CCOrganization(Document):
    def validate(self):
        self.validate_slug()
        self.validate_unique_identity()

    def after_insert(self):
        self.seed_default_member_roles()

    def seed_default_member_roles(self):
        from helpdesk.tenant.member_roles import seed_default_member_roles

        seed_default_member_roles(self.name)

    def validate_slug(self):
        if self.slug:
            self.slug = self.slug.strip().lower().replace(" ", "-")

    def validate_unique_identity(self):
        if self.is_new():
            _ensure_unique_org_identity(self.organization_name, self.slug or "")
            return
        existing_name = frappe.db.get_value(
            "CC Organization",
            self.name,
            ["organization_name", "slug"],
            as_dict=True,
        )
        if not existing_name:
            return
        if (self.organization_name or "").strip() != (existing_name.organization_name or "").strip():
            _ensure_unique_org_identity(
                self.organization_name, self.slug or "", exclude_name=self.name
            )
        elif (self.slug or "").strip().lower() != (existing_name.slug or "").strip().lower():
            _ensure_unique_org_identity(
                self.organization_name, self.slug or "", exclude_name=self.name
            )
