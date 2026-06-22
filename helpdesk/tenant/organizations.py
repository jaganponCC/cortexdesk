from __future__ import annotations

import frappe

from helpdesk.tenant.constants import CORTEXCRAFT_ORG_SLUG, FIRECONTROL_ORG_DISPLAY_NAME, FIRECONTROL_ORG_NAME, FIRECONTROL_ORG_SLUG


def resolve_cortexcraft_organization() -> str | None:
    """CC Organization used for system / administrator tenancy (slug: cortexcraft)."""
    name = frappe.db.get_value(
        "CC Organization", {"slug": CORTEXCRAFT_ORG_SLUG, "active": 1}, "name"
    )
    if name:
        return name
    return frappe.db.get_value(
        "CC Organization",
        {
            "organization_name": ["in", ["CortexCraft", "Cortexcraft"]],
            "active": 1,
        },
        "name",
        order_by="creation asc",
    )


def resolve_firecontrol_organization() -> str | None:
    """CC Organization for the FireControl demo tenant (slug: firecontrol)."""
    for filters in (
        {"slug": FIRECONTROL_ORG_SLUG, "active": 1},
        {"organization_name": FIRECONTROL_ORG_DISPLAY_NAME, "active": 1},
        {"name": FIRECONTROL_ORG_NAME, "active": 1},
    ):
        name = frappe.db.get_value("CC Organization", filters, "name")
        if name:
            return name
    return None


def resolve_firecontrol_general_project(organization: str | None = None) -> str | None:
    """Default General project for the FireControl demo tenant."""
    org = organization or resolve_firecontrol_organization()
    if not org:
        return None
    return frappe.db.get_value(
        "CC Project",
        {"cc_organization": org, "project_name": "General", "active": 1},
        "name",
    ) or frappe.db.get_value(
        "CC Project",
        {"cc_organization": org, "active": 1},
        "name",
    )


def get_project_member_users(project: str) -> list[str]:
    """All active users on a project (any member role)."""
    if not project:
        return []

    return frappe.db.sql(
        """
        SELECT DISTINCT pm.user
        FROM `tabCC Project Member` pm
        INNER JOIN `tabUser` u ON u.name = pm.user AND u.enabled = 1
        WHERE pm.parent = %s AND pm.active = 1
        ORDER BY pm.user
        """,
        (project,),
        pluck=True,
    )


def get_project_agent_users(project: str) -> list[str]:
    """Active HD Agent users with membership in the given project."""
    if not project:
        return []

    return frappe.db.sql(
        """
        SELECT DISTINCT ha.user
        FROM `tabHD Agent` ha
        INNER JOIN `tabCC Project Member` pm ON pm.user = ha.user AND pm.active = 1
        WHERE ha.is_active = 1
            AND pm.parent = %s
        ORDER BY ha.agent_name
        """,
        (project,),
        pluck=True,
    )


def get_organization_agent_users(
    organization: str,
    search: str | None = None,
) -> list[str]:
    """Active HD Agent users with project membership in the given organisation."""
    if not organization:
        return []

    search_clause = ""
    params: list = [organization]
    if search:
        search_clause = " AND (ha.agent_name LIKE %s OR ha.name LIKE %s)"
        params.extend([f"%{search}%", f"%{search}%"])

    return frappe.db.sql(
        f"""
        SELECT DISTINCT ha.user
        FROM `tabHD Agent` ha
        INNER JOIN `tabCC Project Member` pm ON pm.user = ha.user AND pm.active = 1
        INNER JOIN `tabCC Project` p ON p.name = pm.parent AND p.active = 1
        WHERE ha.is_active = 1
            AND p.cc_organization = %s
            {search_clause}
        ORDER BY ha.agent_name
        """,
        tuple(params),
        pluck=True,
    )


def get_default_cortexcraft_project() -> str | None:
    """Default project for routing tickets to the Cortexcraft admin organisation."""
    cortexcraft = resolve_cortexcraft_organization()
    if not cortexcraft:
        return None
    return frappe.db.get_value(
        "CC Project",
        {"cc_organization": cortexcraft, "active": 1},
        "name",
        order_by="creation asc",
    )


def get_projects_for_admin_organization(organization: str) -> list[dict]:
    """Active projects in an organisation (platform admin routing — no membership required)."""
    if not organization:
        return []
    return frappe.get_all(
        "CC Project",
        filters={"cc_organization": organization, "active": 1, "archived": 0},
        fields=["name", "project_name", "cc_organization"],
        order_by="project_name asc",
    )


def can_include_cortexcraft_assignees(user: str | None = None) -> bool:
    """Only platform / global admins may assign tickets to the Cortexcraft admin team."""
    user = user or frappe.session.user
    from helpdesk.tenant.customer import is_portal_customer
    from helpdesk.tenant.membership import is_platform_admin
    from helpdesk.tenant.session import is_global_administrator

    if is_portal_customer(user):
        return False
    return is_platform_admin(user) or is_global_administrator(user)


def get_assignable_agent_users_for_ticket(
    organization: str | None,
    search: str | None = None,
    user: str | None = None,
) -> list[str]:
    """Active HD Agent users with project membership in the ticket organisation only."""
    if not organization:
        return []
    return get_organization_agent_users(organization, search=search)


def _project_assignable_candidates(project: str) -> dict[str, str]:
    """All active project members who may appear on assignee / watcher pickers."""
    candidates: dict[str, str] = {}
    if not project:
        return candidates
    for row in frappe.get_all(
        "CC Project Member",
        filters={"parent": project, "active": 1},
        fields=["user", "member_role"],
    ):
        if not row.user:
            continue
        candidates[row.user] = row.member_role or "Customer"
    return candidates


def _is_explicit_project_member(user_id: str, project: str) -> bool:
    return bool(
        frappe.db.exists(
            "CC Project Member",
            {"parent": project, "user": user_id, "active": 1},
        )
    )


def get_assignable_users_for_ticket(
    organization: str | None,
    project: str | None = None,
    search: str | None = None,
    ticket_id: str | None = None,
    user: str | None = None,
) -> list[dict]:
    """
    People who may be assigned or watch a ticket: active CC Project Members on
    the ticket project only (cross-org users appear only when on that project).
    """
    user = user or frappe.session.user
    if ticket_id:
        ticket_row = frappe.db.get_value(
            "HD Ticket",
            ticket_id,
            ["cc_organization", "cc_project"],
            as_dict=True,
        )
        if ticket_row:
            organization = organization or ticket_row.cc_organization
            project = project or ticket_row.cc_project

    if not project:
        return []

    if organization:
        project_org = frappe.db.get_value("CC Project", project, "cc_organization")
        if project_org and project_org != organization:
            return []

    candidates = _project_assignable_candidates(project)
    if not candidates:
        return []

    search_term = (search or "").strip().lower()
    results: list[dict] = []
    for user_id, member_role in candidates.items():
        if user_id == "Administrator" and not _is_explicit_project_member(
            user_id, project
        ):
            continue
        if not frappe.db.get_value("User", user_id, "enabled"):
            continue
        row = _assignable_user_row(user_id, member_role)
        if search_term and not _matches_assignable_search(row, user_id, search_term):
            continue
        results.append(row)

    role_order = {"Agent": 0, "Developer": 1, "Customer": 2}
    results.sort(
        key=lambda row: (
            role_order.get(row.get("member_role"), 5),
            (row.get("agent_name") or row["name"]).lower(),
        )
    )
    return results[:50]


def _assignable_user_row(user_id: str, member_role: str) -> dict:
    hd_agent = frappe.db.get_value(
        "HD Agent",
        {"user": user_id, "is_active": 1},
        ["name", "agent_name", "user_image"],
        as_dict=True,
    )
    if not hd_agent and member_role in ("Agent", "Developer"):
        from helpdesk.tenant.membership import ensure_hd_agent_for_user, ensure_hd_agent_record

        agent_name = frappe.db.get_value("User", user_id, "full_name") or user_id
        if member_role == "Agent":
            ensure_hd_agent_for_user(user_id, agent_name=agent_name)
        else:
            ensure_hd_agent_record(user_id, agent_name=agent_name, ensure_agent_role=False)
        hd_agent = frappe.db.get_value(
            "HD Agent",
            {"user": user_id, "is_active": 1},
            ["name", "agent_name", "user_image"],
            as_dict=True,
        )
    if hd_agent:
        return {
            "name": hd_agent.name,
            "user": user_id,
            "agent_name": hd_agent.agent_name,
            "user_image": hd_agent.user_image,
            "member_role": member_role,
        }

    return {
        "name": user_id,
        "user": user_id,
        "agent_name": frappe.db.get_value("User", user_id, "full_name") or user_id,
        "user_image": frappe.db.get_value("User", user_id, "user_image"),
        "member_role": member_role,
    }


def _matches_assignable_search(row: dict, user_id: str, term: str) -> bool:
    haystack = " ".join(
        part
        for part in (
            user_id,
            row.get("agent_name"),
            row.get("member_role"),
        )
        if part
    ).lower()
    return term in haystack


def user_may_be_assigned_to_ticket(ticket, assignee: str) -> bool:
    allowed = {
        row.get("user") or row["name"]
        for row in get_assignable_users_for_ticket(
            ticket.cc_organization,
            ticket.cc_project,
            ticket_id=ticket.name,
        )
    }
    return assignee in allowed
