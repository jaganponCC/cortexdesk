import re

import frappe
from frappe import _
from frappe.model.document import Document


_FIELDNAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


class CCTicketFormField(Document):
    def validate(self):
        self.normalize_fieldname()
        self.validate_fieldname()
        self.validate_options()

    def normalize_fieldname(self):
        if self.fieldname:
            self.fieldname = self.fieldname.strip().lower().replace(" ", "_")

    def validate_fieldname(self):
        if not self.fieldname:
            frappe.throw(_("Fieldname is required"), frappe.ValidationError)
        if not _FIELDNAME_RE.match(self.fieldname):
            frappe.throw(
                _("Fieldname must start with a letter and use lowercase letters, numbers, or underscores."),
                frappe.ValidationError,
            )
        reserved = {
            "name",
            "subject",
            "status",
            "priority",
            "description",
            "cc_organization",
            "cc_project",
        }
        if self.fieldname in reserved:
            frappe.throw(_("Fieldname {0} is reserved.").format(frappe.bold(self.fieldname)))

    def validate_options(self):
        if self.fieldtype in ("Dropdown", "MultiSelect"):
            options = [line.strip() for line in (self.options or "").split("\n") if line.strip()]
            if not options:
                frappe.throw(_("Add at least one option for {0} fields.").format(self.fieldtype))
