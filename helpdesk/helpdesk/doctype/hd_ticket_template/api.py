from typing import Literal

import frappe

# from frappe import _
from pypika import JoinType

from helpdesk.helpdesk.doctype.hd_form_script.hd_form_script import get_form_script
from helpdesk.utils import check_permissions

DOCTYPE_TEMPLATE = "HD Ticket Template"
DOCTYPE_TEMPLATE_FIELD = "HD Ticket Template Field"
DOCTYPE_TICKET = "HD Ticket"


@frappe.whitelist()
def list_templates():
    check_permissions(DOCTYPE_TEMPLATE, None)
    return frappe.get_all(
        DOCTYPE_TEMPLATE,
        fields=["name", "template_name", "modified"],
        order_by="template_name asc",
        limit=100,
    )


@frappe.whitelist()
def get_one(name: str):
    check_permissions(DOCTYPE_TEMPLATE, None)
    doc = frappe.db.get_value(
        DOCTYPE_TEMPLATE,
        name,
        ["name", "template_name", "about", "description_template"],
        as_dict=True,
    )
    if not doc:
        return {"about": None, "fields": []}

    fields = get_fields_meta(name)

    return {
        "name": doc.name,
        "template_name": doc.template_name or doc.name,
        "about": doc.about,
        "fields": fields,
        "description_template": doc.description_template,
        "_form_script": get_form_script(
            "HD Ticket", apply_on_new_page=True, is_customer_portal=False
        ),
    }


def get_fields_meta(template: str):
    fields = get_fields(template, "DocField")
    fields.extend(get_fields(template, "Custom Field"))
    fields = sorted(fields, key=lambda x: x.idx)
    return fields


def get_fields(template: str, fetch: Literal["Custom Field", "DocField"]):
    QBField = frappe.qb.DocType(DOCTYPE_TEMPLATE_FIELD)
    QBFetch = frappe.qb.DocType(fetch)
    fields = (
        frappe.qb.from_(QBField)
        .select(QBField.star)
        .where(QBField.parent == template)
        .where(QBField.parentfield == "fields")
        .where(QBField.parenttype == DOCTYPE_TEMPLATE)
    )
    where_parent = QBFetch.parent == DOCTYPE_TICKET
    if fetch == "Custom Field":
        where_parent = QBFetch.dt == DOCTYPE_TICKET
    result = (
        frappe.qb.from_(fields)
        .select(
            QBFetch.description,
            QBFetch.fieldtype,
            QBFetch.label,
            QBFetch.options,
            QBFetch.link_filters,
            QBFetch.depends_on,
            QBFetch.mandatory_depends_on,
            fields.fieldname,
            fields.hide_from_customer,
            fields.required,
            fields.url_method,
            fields.placeholder,
            fields.idx,
        )
        .join(QBFetch, JoinType.inner)
        .on(QBFetch.fieldname == fields.fieldname)
        .where(where_parent)
        .orderby(fields.idx)
        .run(as_dict=True)
    )
    docfields = ["link_filters", "depends_on", "mandatory_depends_on"]
    ticket_meta = frappe.get_meta(DOCTYPE_TICKET)
    for field in result:
        meta_field = ticket_meta.get_field(field.fieldname)
        if not meta_field:
            continue
        for df in docfields:
            if meta_field.get(df):
                field[df] = meta_field.get(df)
    return result
