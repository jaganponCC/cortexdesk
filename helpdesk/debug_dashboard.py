"""bench --site helpdesk.localhost execute helpdesk.debug_dashboard.execute"""


def execute():
    import frappe

    from helpdesk.api.dashboard import HelpdeskDashboard, get_dashboard_data
    from helpdesk.tenant.list_filters import get_scoped_organization

    for user in ("agent@firecontrol.com", "platform@firecontrol.com", "Administrator"):
        if not frappe.db.exists("User", user):
            continue
        frappe.set_user(user)
        org = get_scoped_organization()
        print(f"\n=== {user} scoped_org={org} ===")
        try:
            cards = get_dashboard_data("number_card", {})
            print("  number_cards:", [c.get("title") for c in (cards or [])], "values:", [c.get("value") for c in (cards or [])])
        except Exception as e:
            print("  ERROR number_card:", e)
        try:
            master = get_dashboard_data("master", {})
            print("  master charts:", len(master or []), "data lens:", [len(c.get("data") or []) for c in (master or [])])
        except Exception as e:
            print("  ERROR master:", e)
        try:
            mine = get_dashboard_data("number_card", {"agent": user})
            print("  my_stats tickets:", (mine or [{}])[0].get("value"))
        except Exception as e:
            print("  ERROR my_stats:", e)
        try:
            trend = get_dashboard_data("trend", {})
            for c in trend or []:
                print("  trend:", c.get("title"), "rows:", len(c.get("data") or []), "sample:", (c.get("data") or [])[:2])
        except Exception as e:
            print("  ERROR trend:", e)

        dash = HelpdeskDashboard(frappe._dict(from_date="2020-01-01", to_date="2030-01-01"))
        print("  qb_conds org filter:", dash.qb_conds)
