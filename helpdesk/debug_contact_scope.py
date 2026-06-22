"""Read-only contact scope check. bench --site helpdesk.localhost execute helpdesk.debug_contact_scope.execute"""


def execute():
    import frappe

    from helpdesk.tenant.list_filters import merge_ticket_list_filters
    from helpdesk.tenant.session import set_active_organization

    print("\n=== Contacts by cc_organization ===")
    for r in frappe.db.sql(
        """
        SELECT IFNULL(cc_organization, '(empty)') AS org, COUNT(*) AS cnt
        FROM `tabContact`
        GROUP BY IFNULL(cc_organization, '')
        ORDER BY cnt DESC
        """,
        as_dict=True,
    ):
        print(r)

    user = "agent@firecontrol.com"
    if not frappe.db.exists("User", user):
        print("skip: no", user)
        return
    frappe.set_user(user)
    set_active_organization("FireControl")
    filters = merge_ticket_list_filters([])
    scoped = frappe.get_list(
        "Contact",
        filters=filters,
        fields=["name", "email_id", "cc_organization"],
        limit_page_length=50,
    )
    print(f"\n=== {user} in FireControl workspace: {len(scoped)} contacts ===")
    for row in scoped[:10]:
        print(row)
