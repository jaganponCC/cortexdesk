"""Simulate standard view filters — bench --site <site> execute helpdesk.setup.debug_view_filters.execute"""


def execute():
    import json

    import frappe

    from helpdesk.api.doc import get_list_data

    views = [
        None,
        "STD-VIEW-PENDING-TICKETS",
        "STD-VIEW-RECENTLY-ASSIGNED-TICKETS",
        "STD-VIEW-SLA-ALERTS",
        "STD-VIEW-KANBAN",
    ]
    users = ["Administrator", "platform@firecontrol.com", "agent@firecontrol.com"]

    for user in users:
        if not frappe.db.exists("User", user):
            continue
        frappe.set_user(user)
        print(f"\n=== {user} ===")
        for view_name in views:
            view = {}
            if view_name:
                if not frappe.db.exists("HD View", view_name):
                    continue
                doc = frappe.get_doc("HD View", view_name)
                view = {
                    "name": doc.name,
                    "view_type": doc.type,
                    "group_by_field": doc.group_by_field,
                }
                filters = json.loads(doc.filters or "{}")
            else:
                filters = {}
                view = {}

            try:
                result = get_list_data(
                    doctype="HD Ticket",
                    filters=filters,
                    view=view or None,
                    is_default=not view_name,
                )
                count = len(result.get("data") or [])
                label = view_name or "default_list"
                print(f"  {label}: {count} rows")
            except Exception as e:
                print(f"  {view_name or 'default'}: ERROR {e}")
