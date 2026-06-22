"""Read-only tenancy debug. Run: bench --site helpdesk.localhost execute helpdesk.debug_tenancy.execute"""


def execute():
    import frappe

    from helpdesk.tenant.permissions import get_organization_filter_sql, get_scope_organization
    from helpdesk.tenant.session import get_session_organization

    orgs = frappe.get_all(
        "CC Organization",
        fields=["name", "organization_name", "slug", "active"],
        order_by="organization_name asc",
    )
    print("\n=== CC Organizations ===")
    for o in orgs:
        print(o)

    print("\n=== HD Tickets by cc_organization ===")
    rows = frappe.db.sql(
        """
        SELECT IFNULL(cc_organization, '(empty)') AS org, COUNT(*) AS cnt
        FROM `tabHD Ticket`
        GROUP BY IFNULL(cc_organization, '')
        ORDER BY cnt DESC
        """,
        as_dict=True,
    )
    for r in rows:
        print(r)

    print("\n=== Sample tickets ===")
    for t in frappe.get_all(
        "HD Ticket",
        fields=["name", "subject", "cc_organization", "cc_project", "owner"],
        limit=20,
        order_by="modified desc",
    ):
        print(t)

    users = [
        "Administrator",
        "platform@firecontrol.com",
        "agent@firecontrol.com",
    ]
    for u in users:
        if not frappe.db.exists("User", u):
            continue
        frappe.set_user(u)
        print(f"\n=== User: {u} ===")
        print("  session_org:", get_session_organization(u))
        print("  scope_org:", get_scope_organization(u))
        print("  filter_sql:", get_organization_filter_sql(u))
        tickets = frappe.get_list("HD Ticket", fields=["name", "cc_organization"], limit=5)
        print("  get_list (5):", tickets)

    frappe.set_user("Administrator")
    set_active_organization("dancesing")
    frappe.db.commit()
    print("\n=== Administrator in dancesing workspace ===")
    print("  session_org:", get_session_organization("Administrator"))
    print("  filter_sql:", get_organization_filter_sql("Administrator"))
    print(
        "  get_list:",
        frappe.get_list("HD Ticket", fields=["name", "cc_organization"]),
    )
    set_active_organization(None)
    frappe.db.commit()
