"""Print User / HD Agent / project membership for an email (read-only)."""

from __future__ import annotations

import frappe


def execute(email: str = ""):
    email = (email or "").strip().lower()
    if not email:
        print("Pass email=... to inspect_user_membership.execute")
        return

    print(f"User exists: {frappe.db.exists('User', email)}")
    if frappe.db.exists("User", email):
        print(
            frappe.db.get_value(
                "User",
                email,
                ["enabled", "user_type", "full_name"],
                as_dict=True,
            )
        )
        print("Roles:", frappe.get_roles(email))

    print(f"HD Agent: {frappe.db.exists('HD Agent', {'user': email})}")
    if frappe.db.exists("HD Agent", {"user": email}):
        print(
            frappe.db.get_value(
                "HD Agent",
                {"user": email},
                ["name", "agent_name", "is_active"],
                as_dict=True,
            )
        )

    org_rows = frappe.db.sql(
        """
        SELECT om.parent AS organization, om.member_role, om.active
        FROM `tabCC Organization Member` om
        WHERE om.user = %s
        """,
        (email,),
        as_dict=True,
    )
    print("Org members:", org_rows)

    project_rows = frappe.db.sql(
        """
        SELECT pm.parent AS project, p.cc_organization, pm.member_role, pm.active
        FROM `tabCC Project Member` pm
        INNER JOIN `tabCC Project` p ON p.name = pm.parent
        WHERE pm.user = %s
        """,
        (email,),
        as_dict=True,
    )
    print("Project members:", project_rows)
