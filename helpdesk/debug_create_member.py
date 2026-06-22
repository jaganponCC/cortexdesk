"""bench --site helpdesk.localhost execute helpdesk.debug_create_member.execute"""


def execute():
    import frappe

    from helpdesk.api.tenant import create_member_user

    frappe.set_user("Administrator")
    try:
        out = create_member_user(
            organization="FireControl",
            email="testmember@example.com",
            first_name="Test",
            member_role="Customer",
            password="admin",
        )
        print("OK:", out)
    except Exception as e:
        print("FAIL:", type(e).__name__, e)
        frappe.log_error(title="debug_create_member")
