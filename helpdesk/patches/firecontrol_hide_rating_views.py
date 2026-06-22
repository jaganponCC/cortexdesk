import json

import frappe

RATING_KEYS = frozenset({"feedback_rating", "feedback", "feedback_extra"})


def execute():
    """Hide feedback views and align standard ticket list views with FireControl defaults."""
    if frappe.db.exists("HD View", "STD-VIEW-ALL-FEEDBACK"):
        frappe.db.set_value("HD View", "STD-VIEW-ALL-FEEDBACK", "public", 0)

    for view_name in (
        "STD-VIEW-SLA-ALERTS",
        "STD-VIEW-RECENTLY-ASSIGNED-TICKETS",
        "STD-VIEW-PENDING-TICKETS",
    ):
        if not frappe.db.exists("HD View", view_name):
            continue
        doc = frappe.get_doc("HD View", view_name)
        columns = _strip_rating_columns(json.loads(doc.columns or "[]"))
        rows = [row for row in json.loads(doc.rows or "[]") if row not in RATING_KEYS]
        if "raised_by" not in rows and "contact" in rows:
            rows = [
                "raised_by" if row == "contact" else row for row in rows
            ]
        elif "raised_by" not in rows:
            rows.insert(3, "raised_by")
        doc.columns = json.dumps(columns)
        doc.rows = json.dumps(rows)
        doc.save(ignore_permissions=True)

def _strip_rating_columns(columns: list) -> list:
    cleaned = []
    for column in columns:
        if column.get("type") == "Rating" or column.get("key") in RATING_KEYS:
            continue
        if column.get("key") == "contact":
            column = {
                **column,
                "label": "Raised by",
                "key": "raised_by",
                "type": "Data",
                "options": None,
            }
        if column.get("key") == "_assign" and column.get("label") == "Assigned To":
            column = {**column, "label": "Assign to"}
        cleaned.append(column)
    return cleaned
