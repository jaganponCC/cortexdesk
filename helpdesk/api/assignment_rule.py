import frappe
from frappe import _


@frappe.whitelist()
def get_assignment_rules_list():
    if not frappe.has_permission("Assignment Rule", "read"):
        frappe.throw(
            frappe._("You do not have permission to access Assignment Rules"),
            frappe.PermissionError,
        )

    assignment_rules = frappe.get_list(
        "Assignment Rule",
        filters={"document_type": "HD Ticket"},
        fields=["name", "description", "disabled", "priority", "rule"],
        order_by="priority desc, modified desc",
    )

    parents_with_users: set[str] = set()
    if assignment_rules:
        parents_with_users = set(
            frappe.get_all(
                "Assignment Rule User",
                filters={"parent": ["in", [r.name for r in assignment_rules]]},
                pluck="parent",
            )
        )

    for rule in assignment_rules:
        rule["users_exists"] = rule.name in parents_with_users

    return assignment_rules


@frappe.whitelist()
def get_assignment_rule(name: str):
    if not frappe.has_permission("Assignment Rule", "read"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    doc = frappe.get_doc("Assignment Rule", name)
    if doc.document_type != "HD Ticket":
        frappe.throw(_("Invalid assignment rule"))
    return {
        "name": doc.name,
        "description": doc.description,
        "disabled": doc.disabled,
        "priority": doc.priority,
        "rule": doc.rule,
        "assign_condition": doc.assign_condition,
        "unassign_condition": doc.unassign_condition,
        "users": [row.user for row in doc.users],
    }


@frappe.whitelist()
def save_assignment_rule(
    name: str | None = None,
    description: str | None = None,
    disabled: int = 0,
    priority: int | str = 0,
    rule: str = "Round Robin",
    assign_condition: str | None = None,
    unassign_condition: str | None = None,
    users: str | list | None = None,
):
    if not frappe.has_permission("Assignment Rule", "write"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    if isinstance(users, str):
        users = frappe.parse_json(users)
    users = users or []

    if name and frappe.db.exists("Assignment Rule", name):
        doc = frappe.get_doc("Assignment Rule", name)
    else:
        rule_name = (name or "").strip()
        if not rule_name:
            frappe.throw(_("Name is required for a new assignment rule"))
        doc = frappe.new_doc("Assignment Rule")
        doc.document_type = "HD Ticket"
        doc.name = rule_name

    doc.description = description or ""
    doc.disabled = int(disabled)
    doc.priority = int(priority or 0)
    doc.rule = rule or "Round Robin"
    doc.assign_condition = assign_condition or ""
    doc.unassign_condition = unassign_condition or ""
    doc.set("users", [])
    for user in users:
        if user:
            doc.append("users", {"user": user})
    doc.save(ignore_permissions=True)
    return {"name": doc.name}
