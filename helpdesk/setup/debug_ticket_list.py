def execute():
    import frappe

    from helpdesk.api.doc import get_list_data

    fields = [
        "name",
        "subject",
        "status",
        "priority",
        "modified",
        "creation",
        "owner",
        "cc_organization",
        "cc_project",
        "agent_group",
        "agreement_status",
        "_assign",
        "cc_custom_field_values",
    ]

    for user in ("Administrator", "platform@firecontrol.com"):
        frappe.set_user(user)
        rows = frappe.get_list(
            "HD Ticket",
            fields=fields,
            limit=100,
            order_by="modified desc",
        )
        kanban = get_list_data(
            doctype="HD Ticket",
            rows=["name", "subject", "status", "priority", "_assign", "cc_organization"],
            view={
                "view_type": "kanban",
                "kanban_field": "status",
                "group_by_field": "status",
            },
            page_length=200,
        )
        cols = (kanban.get("group_by_field") or {}).get("options") or []
        col_values = {c.get("value") for c in cols}
        data = kanban.get("data") or []
        unmatched = [t for t in data if (t.get("status") or "") not in col_values]
        print(f"\n=== {user} ===")
        print("list_count:", len(rows))
        print("kanban_count:", len(data))
        print("kanban_columns:", [c.get("value") for c in cols[:8]])
        print("ticket_statuses:", sorted({t.get("status") for t in data}))
        print("unmatched_status:", [(t["name"], t.get("status")) for t in unmatched])
