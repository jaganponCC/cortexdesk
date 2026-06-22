"""Add jagan.pon@cortexcraft.ai to the Fire Control workspace (org + General project).

Run:
  bench --site <site> execute helpdesk.setup.ensure_jagan_firecontrol_membership.execute
"""

from __future__ import annotations

import frappe

from helpdesk.patches.add_cc_project_tenancy import ensure_firecontrol_default_project
from helpdesk.tenant.constants import FIRECONTROL_ORG_SLUG
from helpdesk.tenant.member_roles import get_member_role_for_tier, seed_default_member_roles
from helpdesk.tenant.membership import apply_member_role_to_user
from helpdesk.tenant.organizations import resolve_firecontrol_general_project, resolve_firecontrol_organization
from helpdesk.test_utils import make_cc_organization_member, make_cc_project_member

EMAIL = "jagan.pon@cortexcraft.ai"
MEMBER_ROLE = "Agent"


def execute():
    org = resolve_firecontrol_organization()
    if not org:
        frappe.throw(
            f"Fire Control organisation (slug: {FIRECONTROL_ORG_SLUG}) not found. Run bench migrate first."
        )
    seed_default_member_roles(org)
    ensure_firecontrol_default_project()
    project = resolve_firecontrol_general_project(org)
    if not project:
        frappe.throw("Fire Control General project could not be created.")

    cc_role = get_member_role_for_tier(org, MEMBER_ROLE)
    org_doc = frappe.get_doc("CC Organization", org)
    row = next((m for m in org_doc.members if m.user == EMAIL), None)
    if row:
        row.member_role = MEMBER_ROLE
        row.active = 1
        if cc_role:
            row.cc_member_role = cc_role
    else:
        org_doc.append(
            "members",
            {
                "user": EMAIL,
                "email": EMAIL,
                "member_role": MEMBER_ROLE,
                "cc_member_role": cc_role,
                "active": 1,
            },
        )
    org_doc.save(ignore_permissions=True)

    make_cc_project_member(project, EMAIL, MEMBER_ROLE)
    apply_member_role_to_user(EMAIL, MEMBER_ROLE, agent_name="Jagan Pon")
    frappe.db.commit()
    print(f"Added {EMAIL} to Fire Control ({org}) project {project}")
