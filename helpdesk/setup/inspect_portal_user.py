import frappe

from helpdesk.tenant.customer import is_portal_customer


def execute(email: str = "test@cortexcraft.ai"):
    print(f"user: {email}")
    print(f"  roles (get_roles): {frappe.get_roles(email)}")
    has_role_rows = frappe.get_all(
        "Has Role",
        filters={"parent": email, "parenttype": "User"},
        fields=["name", "role"],
    )
    print(f"  Has Role rows: {has_role_rows}")
    print(f"  is_portal_customer: {is_portal_customer(email)}")
    print(f"  user_type: {frappe.db.get_value('User', email, 'user_type')}")
