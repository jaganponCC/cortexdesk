from __future__ import annotations

import frappe


def ensure_user_role(user: str, role: str) -> None:
    """Idempotently assign a role using the Has Role table (avoids login-time cache races)."""
    if not user or user in ("Guest", "Administrator") or not role:
        return
    if not frappe.db.exists("Role", role):
        return
    if frappe.db.exists("Has Role", {"parent": user, "role": role}):
        return
    frappe.get_doc(
        {
            "doctype": "Has Role",
            "parent": user,
            "parenttype": "User",
            "parentfield": "roles",
            "role": role,
        }
    ).insert(ignore_permissions=True)


def _strip_portal_roles(user: str) -> None:
    """Remove portal-only roles when promoting a user to org Admin (Agent)."""
    for role in ("Customer", "Developer"):
        if frappe.db.exists("Has Role", {"parent": user, "role": role}):
            frappe.db.delete("Has Role", {"parent": user, "role": role})


def is_platform_admin(user: str | None = None) -> bool:
    user = user or frappe.session.user
    return "HD Platform Admin" in frappe.get_roles(user) or user == "Administrator"


def can_create_org_member(user: str | None = None) -> bool:
    """Who may create users on the Members page."""
    from helpdesk.tenant.session import get_active_organization, is_global_administrator

    user = user or frappe.session.user
    if is_platform_admin(user) or is_global_administrator(user):
        return True
    roles = frappe.get_roles(user)
    if "Agent Manager" in roles or "System Manager" in roles:
        return True
    org = get_active_organization(user)
    if org and user_can_manage_organization(user, org):
        return True
    return False


def apply_member_role_to_user(
    user: str,
    member_role: str,
    *,
    agent_name: str | None = None,
) -> None:
    """Keep Frappe User type and roles aligned with CC member_role (Admin/Technician/User)."""
    if not user or user in ("Guest", "Administrator"):
        return

    display_name = (
        agent_name
        or frappe.db.get_value("User", user, "full_name")
        or user
    )
    portal_roles = frozenset({"Customer", "Developer"})

    if member_role == "Agent":
        frappe.db.set_value("User", user, "user_type", "System User", update_modified=False)
        ensure_hd_agent_for_user(user, agent_name=display_name)
        ensure_user_role(user, "HD Super Admin")
        _strip_portal_roles(user)
        from helpdesk.setup.portal_home import clear_portal_home_page_cache

        clear_portal_home_page_cache(user)
    elif member_role == "Developer":
        frappe.db.set_value("User", user, "user_type", "Website User", update_modified=False)
        ensure_user_role(user, "Developer")
        ensure_hd_agent_record(user, agent_name=display_name, ensure_agent_role=False)
    elif member_role == "Customer":
        frappe.db.set_value("User", user, "user_type", "Website User", update_modified=False)
        ensure_user_role(user, "Customer")

    if member_role in portal_roles:
        from helpdesk.setup.portal_home import clear_portal_home_page_cache, ensure_portal_user_roles

        ensure_portal_user_roles(user)
        clear_portal_home_page_cache(user)


def ensure_hd_agent_for_user(user: str, agent_name: str | None = None) -> None:
    """Ensure HD Agent + Agent role exist so project email notifications can target the user."""
    ensure_hd_agent_record(user, agent_name=agent_name, ensure_agent_role=True)


def ensure_hd_agent_record(
    user: str,
    agent_name: str | None = None,
    *,
    ensure_agent_role: bool = True,
) -> str | None:
    """Ensure an HD Agent row exists (for assignee picker / notifications). Returns HD Agent name."""
    if not user or user in ("Guest", "Administrator"):
        return None

    if ensure_agent_role:
        ensure_user_role(user, "Agent")

    existing = frappe.db.get_value("HD Agent", {"user": user}, ["name", "is_active"], as_dict=True)
    if existing:
        if not existing.is_active:
            frappe.db.set_value("HD Agent", existing.name, "is_active", 1)
        return existing.name

    display_name = (
        agent_name
        or frappe.db.get_value("User", user, "full_name")
        or user
    )
    doc = frappe.get_doc(
        {
            "doctype": "HD Agent",
            "user": user,
            "agent_name": display_name,
            "is_active": 1,
        }
    ).insert(ignore_permissions=True)
    return doc.name


def get_user_projects(user: str | None = None, organization: str | None = None) -> list[str]:
    """Project names the user may access (active project membership)."""
    user = user or frappe.session.user
    filters: dict = {"active": 1}
    if organization:
        filters["cc_organization"] = organization

    projects = frappe.db.sql(
        """
        SELECT DISTINCT p.name
        FROM `tabCC Project` p
        INNER JOIN `tabCC Project Member` pm ON pm.parent = p.name
        WHERE pm.user = %s
            AND pm.active = 1
            AND p.active = 1
            AND IFNULL(p.archived, 0) = 0
            AND (%s IS NULL OR p.cc_organization = %s)
        ORDER BY p.project_name
        """,
        (user, organization, organization),
        pluck=True,
    )
    return list(projects)


def get_user_member_organizations(user: str | None = None) -> list[str]:
    """Organisations inferred from the user's active project memberships only."""
    user = user or frappe.session.user
    rows = frappe.db.sql(
        """
        SELECT DISTINCT p.cc_organization
        FROM `tabCC Project` p
        INNER JOIN `tabCC Project Member` pm ON pm.parent = p.name
        WHERE pm.user = %s
            AND pm.active = 1
            AND p.active = 1
            AND p.cc_organization IS NOT NULL
        ORDER BY p.cc_organization
        """,
        (user,),
        pluck=True,
    )
    return [r for r in rows if frappe.db.get_value("CC Organization", r, "active")]


def get_switchable_organization_count(user: str | None = None) -> int:
    """How many organisations the user may switch between in the desk UI."""
    from helpdesk.tenant.session import is_global_administrator

    user = user or frappe.session.user
    if is_global_administrator(user) or is_platform_admin(user):
        return frappe.db.count("CC Organization", {"active": 1})
    return len(get_user_member_organizations(user))


def get_accessible_organizations(
    user: str | None = None,
    *,
    workspace_only: bool = False,
) -> list[dict]:
    """
    Organisation records for the desk UI.
    workspace_only=True returns only the active workspace org (hides others in sidebar/banner).
    Frappe Administrator may see every active CC Organization.
    """
    from helpdesk.tenant.session import get_active_organization, is_global_administrator

    user = user or frappe.session.user
    if is_global_administrator(user) or is_platform_admin(user):
        names = frappe.get_all(
            "CC Organization", filters={"active": 1, "archived": 0}, pluck="name"
        )
    else:
        names = get_user_member_organizations(user)
    if not names:
        return []

    if workspace_only and not is_global_administrator(user):
        active = get_active_organization(user)
        if active and active in names:
            names = [active]
        elif len(names) == 1:
            names = [names[0]]

    rows = frappe.get_all(
        "CC Organization",
        filters={"name": ["in", names], "active": 1, "archived": 0},
        fields=["name", "organization_name", "slug", "logo"],
        order_by="organization_name asc",
    )
    from helpdesk.tenant.branding import normalize_organization_display_name

    for row in rows:
        row["organization_name"] = normalize_organization_display_name(
            row.get("organization_name"), row.get("name")
        )
    return rows


def user_has_admin_member_role_in_organization(user: str, organization: str) -> bool:
    """True when the user is an active Admin (member_role Agent) on the org or a project."""
    org = frappe.get_doc("CC Organization", organization)
    for member in org.members:
        if member.user == user and member.active and member.member_role == "Agent":
            return True
    return bool(
        frappe.db.sql(
            """
            SELECT 1
            FROM `tabCC Project Member` pm
            INNER JOIN `tabCC Project` p ON p.name = pm.parent
            WHERE pm.user = %s
              AND pm.active = 1
              AND pm.member_role = 'Agent'
              AND p.cc_organization = %s
              AND p.active = 1
            LIMIT 1
            """,
            (user, organization),
        )
    )


def user_can_manage_organization(user: str, organization: str) -> bool:
    """Roster/member APIs — platform admin, desk managers, and org Admin members."""
    from helpdesk.tenant.session import is_global_administrator

    if not frappe.db.exists("CC Organization", {"name": organization, "active": 1, "archived": 0}):
        return False
    if is_platform_admin(user) or is_global_administrator(user):
        return True
    roles = frappe.get_roles(user)
    if "Agent Manager" in roles or "System Manager" in roles:
        return organization in get_user_member_organizations(user)
    return user_has_admin_member_role_in_organization(user, organization)


def user_can_manage_projects(user: str, organization: str) -> bool:
    """Create, edit, rename, or delete projects — not technicians or customers."""
    return user_can_manage_organization(user, organization)


def user_belongs_to_organization(user: str, organization: str) -> bool:
    return organization in get_user_member_organizations(user)


def user_belongs_to_project(user: str, project: str) -> bool:
    return project in get_user_projects(user)


def ensure_creator_access_to_organization(organization: str, user: str) -> None:
    """Roster + default project so the creator can access the new organisation."""
    from helpdesk.utils import get_email_id

    org = frappe.get_doc("CC Organization", organization)
    if not any(m.user == user for m in org.members):
        org.append(
            "members",
            {
                "user": user,
                "email": get_email_id(user),
                "member_role": "Agent",
                "active": 1,
            },
        )
        org.save(ignore_permissions=True)

    project_name = "General"
    existing = frappe.db.get_value(
        "CC Project",
        {"cc_organization": organization, "project_name": project_name},
        "name",
    )
    if existing:
        project = frappe.get_doc("CC Project", existing)
    else:
        project = frappe.get_doc(
            {
                "doctype": "CC Project",
                "project_name": project_name,
                "cc_organization": organization,
                "active": 1,
            }
        )
    if not any(m.user == user for m in project.members):
        project.append(
            "members",
            {
                "user": user,
                "email": get_email_id(user),
                "member_role": "Agent",
                "active": 1,
            },
        )
    if project.is_new():
        project.insert(ignore_permissions=True)
    else:
        project.save(ignore_permissions=True)


def _project_rows_for_names(project_names: list[str]) -> list[dict]:
    if not project_names:
        return []
    return frappe.get_all(
        "CC Project",
        filters={"name": ["in", project_names], "active": 1},
        fields=["name", "project_name", "cc_organization"],
        order_by="cc_organization asc, project_name asc",
    )


def get_projects_for_ticket_creation(
    user: str | None = None,
    organization: str | None = None,
) -> list[dict]:
    """Organisations and projects the user may use when creating a ticket."""
    user = user or frappe.session.user
    from helpdesk.tenant.customer import get_customer_parent_organization, is_portal_customer
    from helpdesk.tenant.session import get_active_organization

    active_org = get_active_organization(user)
    from helpdesk.tenant.session import get_session_organization, is_global_administrator

    session_org = get_session_organization(user)
    if is_platform_admin(user) and not is_global_administrator(user):
        from helpdesk.tenant.organizations import get_projects_for_admin_organization

        org_filter = organization or session_org
        if org_filter and user_can_manage_organization(user, org_filter):
            return get_projects_for_admin_organization(org_filter)
        project_names = get_user_projects(user, org_filter) if org_filter else []
    elif is_portal_customer(user):
        org_filter = get_customer_parent_organization(user)
        project_names = get_user_projects(user, org_filter) if org_filter else []
    elif is_global_administrator(user):
        org_filter = organization or session_org or active_org
        project_names = get_user_projects(user, org_filter)
    else:
        org_filter = organization or session_org or active_org
        project_names = get_user_projects(user, org_filter)

    return _project_rows_for_names(project_names)


def get_all_projects_for_ticket_creation_picker(user: str | None = None) -> list[dict]:
    """All member projects across orgs — for platform/global admin org picker on create."""
    user = user or frappe.session.user
    return _project_rows_for_names(get_user_projects(user))


def show_organization_picker_on_create(user: str | None = None) -> bool:
    user = user or frappe.session.user
    from helpdesk.tenant.customer import is_portal_customer
    from helpdesk.tenant.session import is_global_administrator

    if is_portal_customer(user):
        return False
    return is_platform_admin(user) or is_global_administrator(user)


def resolve_scope_for_new_ticket(
    user: str,
    explicit_organization: str | None = None,
    explicit_project: str | None = None,
) -> tuple[str, str]:
    from helpdesk.tenant.customer import get_customer_parent_organization, is_portal_customer
    from helpdesk.tenant.session import get_active_organization, is_global_administrator

    from helpdesk.tenant.organizations import (
        get_default_cortexcraft_project,
        get_projects_for_admin_organization,
        resolve_cortexcraft_organization,
    )

    cortexcraft = resolve_cortexcraft_organization()
    if (
        (is_platform_admin(user) or is_global_administrator(user))
        and explicit_organization
        and cortexcraft
        and explicit_organization == cortexcraft
    ):
        project = explicit_project or get_default_cortexcraft_project()
        if not project:
            frappe.throw(
                "No project is configured for the CortexCraft organisation.",
                frappe.ValidationError,
            )
        allowed = get_projects_for_admin_organization(cortexcraft)
        allowed_by_name = {p["name"]: p for p in allowed}
        if project not in allowed_by_name:
            frappe.throw(
                "You do not have access to this project.",
                frappe.PermissionError,
            )
        return cortexcraft, project

    if is_portal_customer(user):
        parent_org = get_customer_parent_organization(user)
        if not parent_org:
            frappe.throw(
                "You must be assigned to at least one project to create a ticket.",
                frappe.PermissionError,
                "PROJECT_NOT_ASSIGNED",
            )
        if explicit_organization and explicit_organization != parent_org:
            frappe.throw(
                "You can only create tickets for your organisation.",
                frappe.PermissionError,
            )
        explicit_organization = parent_org

    allowed = get_projects_for_ticket_creation(user, organization=explicit_organization)
    if not allowed:
        frappe.throw(
            "You must be assigned to at least one project to create a ticket.",
            frappe.PermissionError,
            "PROJECT_NOT_ASSIGNED",
        )

    allowed_by_name = {p["name"]: p for p in allowed}

    project = explicit_project
    if project:
        if project not in allowed_by_name:
            frappe.throw(
                "You do not have access to this project.",
                frappe.PermissionError,
            )
    elif len(allowed) == 1:
        project = allowed[0]["name"]
    else:
        frappe.throw(
            "Select a project to create a ticket.",
            frappe.ValidationError,
            "PROJECT_REQUIRED",
        )

    row = allowed_by_name[project]
    org = explicit_organization or row["cc_organization"] or get_active_organization(user)
    if not org:
        frappe.throw(
            "Select an organisation workspace first.",
            frappe.PermissionError,
            "ORG_CONTEXT_REQUIRED",
        )
    if row["cc_organization"] != org:
        frappe.throw(
            "Project does not belong to the selected organisation.",
            frappe.ValidationError,
        )
    if not user_belongs_to_organization(user, org):
        frappe.throw("You do not have access to this organisation.", frappe.PermissionError)
    return org, project


def resolve_organization_for_new_ticket(
    user: str,
    raised_by: str | None = None,
    explicit_organization: str | None = None,
    explicit_project: str | None = None,
) -> str:
    org, _project = resolve_scope_for_new_ticket(
        user,
        explicit_organization=explicit_organization,
        explicit_project=explicit_project,
    )
    return org


def resolve_project_for_new_ticket(
    user: str,
    explicit_organization: str | None = None,
    explicit_project: str | None = None,
) -> str:
    _org, project = resolve_scope_for_new_ticket(
        user,
        explicit_organization=explicit_organization,
        explicit_project=explicit_project,
    )
    return project
