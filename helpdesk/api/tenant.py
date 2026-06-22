import frappe
from frappe import _

from helpdesk.tenant.context import require_tenant_context
from helpdesk.tenant.dashboard_scope import user_views_org_wide_dashboard
from helpdesk.tenant.customer import get_customer_parent_organization, is_portal_customer
from helpdesk.tenant.login_access import sync_user_login_access
from helpdesk.tenant.membership import (
    ensure_creator_access_to_organization,
    get_accessible_organizations,
    get_all_projects_for_ticket_creation_picker,
    get_projects_for_ticket_creation,
    get_switchable_organization_count,
    get_user_member_organizations,
    get_user_projects,
    can_create_org_member,
    is_platform_admin,
    show_organization_picker_on_create,
    user_can_manage_organization,
    user_can_manage_projects,
    user_belongs_to_organization,
    user_belongs_to_project,
)
from helpdesk.tenant.organization_profile import apply_org_profile, org_profile_dict
from helpdesk.tenant.member_roles import (
    resolve_member_role_label,
    resolve_permission_tier,
    sync_member_row_roles,
)
from helpdesk.tenant.organizations import (
    get_assignable_users_for_ticket,
    get_default_cortexcraft_project,
    get_projects_for_admin_organization,
    resolve_cortexcraft_organization,
    user_may_be_assigned_to_ticket,
)
from helpdesk.tenant.admin_access import (
    can_access_organisations_nav,
    can_manage_org_ticket_settings,
    is_super_admin,
)
from helpdesk.tenant.session import (
    ensure_agent_workspace,
    ensure_global_administrator_workspace,
    get_active_organization,
    get_session_organization,
    is_global_administrator,
    is_in_workspace,
    organization_is_active,
    set_active_organization,
)
from helpdesk.utils import agent_only, get_email_id


def _can_manage_ticket_statuses(user: str) -> bool:
    return can_manage_org_ticket_settings(user)


def _can_manage_ticket_form_fields(user: str) -> bool:
    return can_manage_org_ticket_settings(user)


def _can_manage_projects(user: str) -> bool:
    org = get_active_organization(user) or get_session_organization(user)
    if not org:
        return False
    return user_can_manage_projects(user, org)


def _can_manage_members(user: str) -> bool:
    org = get_active_organization(user) or get_session_organization(user)
    if not org:
        return False
    return user_can_manage_organization(user, org)


HELPDESK_ADMIN_MEMBER_ROLES = frozenset({"Agent", "Developer"})


def _can_list_scoped_helpdesk_admins(user: str) -> bool:
    if is_global_administrator(user) or is_platform_admin(user):
        return True
    if "Agent Manager" in frappe.get_roles(user) or "System Manager" in frappe.get_roles(user):
        return True
    return _can_manage_members(user)


def _organizations_for_helpdesk_admin_list(user: str) -> list[dict]:
    if is_global_administrator(user):
        return get_accessible_organizations(user, workspace_only=False)
    rows = [
        row
        for row in get_accessible_organizations(user, workspace_only=False)
        if user_can_manage_organization(user, row["name"])
    ]
    if rows:
        return rows
    org = get_active_organization(user) or get_session_organization(user)
    if org and user_can_manage_organization(user, org):
        return frappe.get_all(
            "CC Organization",
            filters={"name": org, "active": 1, "archived": 0},
            fields=["name", "organization_name", "slug"],
        )
    return []


def _parse_active_only_filter(active_only) -> int | None:
    if active_only is None or active_only == "":
        return None
    return 1 if int(active_only) else 0


def _serialize_org_member(row, organization: str) -> dict:
    from helpdesk.tenant.member_profile import flatten_member_profile, parse_member_profile
    from helpdesk.tenant.user_profile_fields import user_profile_dict

    profile = user_profile_dict(row.user)
    roster_phone = row.get("phone") or ""
    member_profile = parse_member_profile(getattr(row, "member_profile", None))
    flat_profile = flatten_member_profile(row)
    return {
        "user": row.user,
        "email": row.email or profile.get("email") or row.user,
        "first_name": profile.get("first_name") or "",
        "last_name": profile.get("last_name") or "",
        "full_name": profile.get("full_name") or row.user,
        "phone": profile.get("phone") or roster_phone,
        "phone_country_code": profile.get("phone_country_code") or "",
        "phone_extension": profile.get("phone_extension") or "",
        "phone_number": profile.get("phone_number") or roster_phone,
        "languages": profile.get("languages") or [],
        "gender": profile.get("gender") or "",
        "user_image": profile.get("user_image") or "",
        "cc_member_role": row.get("cc_member_role") or "",
        "member_role": row.member_role,
        "role_label": resolve_member_role_label(row.member_role, row.get("cc_member_role")),
        "active": row.active,
        "member_profile": member_profile,
        **flat_profile,
    }


def _parse_profile_payload(profile: dict | str | None) -> dict:
    if not profile:
        return {}
    return frappe.parse_json(profile) if isinstance(profile, str) else profile


def _resolve_workspace_scope(organization: str | None = None) -> str:
    """Use an active org id; recover when the client still sends a deleted workspace."""
    user = frappe.session.user
    if organization and organization_is_active(organization):
        return organization
    ensure_global_administrator_workspace(user)
    ensure_agent_workspace(user)
    return require_tenant_context(user)


def _merge_admin_workspace_projects(user: str, projects: list[dict]) -> list[dict]:
    """Platform/global admins see all projects in orgs they manage (create/edit pickers)."""
    if not (is_platform_admin(user) or is_global_administrator(user)):
        return projects

    existing = {p["name"] for p in projects}
    orgs: set[str] = set()
    session_org = get_session_organization(user)
    if session_org:
        orgs.add(session_org)
    for row in get_accessible_organizations(user, workspace_only=False):
        if user_can_manage_organization(user, row["name"]):
            orgs.add(row["name"])

    for org in orgs:
        for row in get_projects_for_admin_organization(org):
            if row["name"] not in existing:
                projects.append(row)
                existing.add(row["name"])
    return projects


def _user_has_org_project_admin_scope(user: str, organization: str | None) -> bool:
    """Platform/global admins and org Agent Managers may assign any org project."""
    if not organization:
        return False
    if is_platform_admin(user) or is_global_administrator(user):
        return user_can_manage_organization(user, organization)
    if "Agent Manager" in frappe.get_roles(user):
        return user_can_manage_organization(user, organization)
    return False


def projects_editable_for_ticket(user: str, organization: str | None) -> list[dict]:
    """Projects the user may assign on a ticket in the given organisation."""
    if not organization:
        return []
    if _user_has_org_project_admin_scope(user, organization):
        return get_projects_for_admin_organization(organization)
    return get_projects_for_ticket_creation(user, organization=organization)


def can_edit_ticket_project(user: str, organization: str | None) -> bool:
    if not organization:
        return False
    editable = projects_editable_for_ticket(user, organization)
    return len(editable) > 1


def validate_ticket_project_change(user: str, organization: str | None, project: str) -> None:
    if not project:
        frappe.throw(_("Project is required"))
    if not organization:
        frappe.throw(_("Ticket organisation is required to set a project"))
    project_org = frappe.db.get_value("CC Project", project, "cc_organization")
    if project_org != organization:
        frappe.throw(_("Project must belong to the ticket organisation"))
    allowed = {p["name"] for p in projects_editable_for_ticket(user, organization)}
    if project not in allowed:
        frappe.throw(_("Not permitted to set this project"), frappe.PermissionError)


@frappe.whitelist()
def get_workspace_context():
    user = frappe.session.user
    from helpdesk.tenant.host import (
        get_host_workspace_organization,
        get_workspace_login_branding,
        sync_workspace_session_from_host,
        user_may_access_workspace_host,
    )
    from helpdesk.tenant.session import (
        ensure_agent_workspace,
        ensure_global_administrator_workspace,
        sync_session_organization_from_user,
    )

    host_org = get_host_workspace_organization()
    workspace_host_denied = bool(
        host_org and not user_may_access_workspace_host(user, host_org.name)
    )

    if not workspace_host_denied:
        if host_org:
            sync_workspace_session_from_host(user)
        else:
            sync_session_organization_from_user(user)
        ensure_agent_workspace(user)
        ensure_global_administrator_workspace(user)

    host_branding = get_workspace_login_branding()

    active_org = get_active_organization(user)
    workspace_branding = None
    if active_org:
        workspace_branding = frappe.db.get_value(
            "CC Organization",
            active_org,
            ["name", "organization_name", "slug", "logo", "login_accent_color"],
            as_dict=True,
        )

    from helpdesk.tenant.session import ticket_tenancy_ready

    return {
        "active_organization": active_org,
        "session_organization": get_session_organization(user),
        "tenancy_ready": ticket_tenancy_ready(),
        "organizations": get_accessible_organizations(user, workspace_only=True),
        "member_organizations": get_user_member_organizations(user),
        "switchable_organization_count": get_switchable_organization_count(user),
        "projects": get_projects_for_ticket_creation(user),
        "is_platform_admin": is_platform_admin(user),
        "is_global_administrator": user == "Administrator",
        "is_super_admin": is_super_admin(user),
        "can_access_organisations_nav": can_access_organisations_nav(user),
        "is_in_workspace": is_in_workspace(user),
        "roles": frappe.get_roles(user),
        "can_manage_ticket_statuses": _can_manage_ticket_statuses(user),
        "can_manage_ticket_form_fields": _can_manage_ticket_form_fields(user),
        "can_manage_projects": _can_manage_projects(user),
        "can_manage_members": _can_manage_members(user),
        "can_view_org_wide_dashboard": user_views_org_wide_dashboard(
            user, active_org
        ),
        "cortexcraft_organization": resolve_cortexcraft_organization(),
        "csrf_token": frappe.sessions.get_csrf_token(),
        "workspace_host": host_branding if host_branding.get("scoped") else None,
        "workspace_branding": workspace_branding,
        "workspace_host_denied": workspace_host_denied,
        "workspace_host_organization_name": (
            host_org.get("organization_name") if host_org and workspace_host_denied else None
        ),
    }


@frappe.whitelist()
def get_ticket_creation_context():
    """Projects (and orgs) the current user may create tickets for."""
    user = frappe.session.user
    show_org_picker = show_organization_picker_on_create(user)
    if show_org_picker:
        projects = get_all_projects_for_ticket_creation_picker(user)
    else:
        projects = get_projects_for_ticket_creation(user)

    orgs = sorted({p["cc_organization"] for p in projects if p.get("cc_organization")})
    parent_org = get_customer_parent_organization(user) if is_portal_customer(user) else None
    if parent_org:
        orgs = [parent_org]
        projects = [p for p in projects if p.get("cc_organization") == parent_org]
    parent_org_label = None
    if parent_org:
        parent_org_label = frappe.db.get_value(
            "CC Organization", parent_org, "organization_name"
        ) or parent_org

    organization_options: list[dict] = []
    if show_org_picker:
        project_orgs = {p["cc_organization"] for p in projects if p.get("cc_organization")}
        for row in get_accessible_organizations(user, workspace_only=False):
            if row["name"] in project_orgs:
                organization_options.append(
                    {
                        "value": row["name"],
                        "label": row["organization_name"] or row["name"],
                    }
                )
        cortexcraft = resolve_cortexcraft_organization()
        if cortexcraft and (is_platform_admin(user) or is_global_administrator(user)):
            if not any(o["value"] == cortexcraft for o in organization_options):
                organization_options.append(
                    {
                        "value": cortexcraft,
                        "label": frappe.db.get_value(
                            "CC Organization", cortexcraft, "organization_name"
                        )
                        or cortexcraft,
                        "is_admin_org": True,
                    }
                )
            admin_projects = get_projects_for_admin_organization(cortexcraft)
            existing = {p["name"] for p in projects}
            for row in admin_projects:
                if row["name"] not in existing:
                    projects.append(row)

    projects = _merge_admin_workspace_projects(user, projects)
    orgs = sorted({p["cc_organization"] for p in projects if p.get("cc_organization")})

    return {
        "projects": projects,
        "organizations": orgs,
        "organization_options": organization_options,
        "show_organization_picker": show_org_picker,
        "parent_organization": parent_org,
        "parent_organization_label": parent_org_label,
        "is_portal_customer": is_portal_customer(user),
        "can_create_ticket": bool(projects),
        "form_scripts": _get_ticket_form_scripts(apply_on_new_page=True),
    }


def _get_ticket_form_scripts(apply_on_new_page: bool = False):
    from helpdesk.helpdesk.doctype.hd_form_script.hd_form_script import get_form_script

    return get_form_script("HD Ticket", apply_on_new_page=apply_on_new_page) or []


@frappe.whitelist()
@agent_only
def get_ticket_editable_projects(ticket_id: str):
    """Projects the current user may assign when editing a ticket."""
    doc = frappe.db.get_value(
        "HD Ticket",
        ticket_id,
        ["name", "cc_organization", "cc_project"],
        as_dict=True,
    )
    if not doc:
        frappe.throw(_("Ticket not found"))

    user = frappe.session.user
    frappe.has_permission("HD Ticket", "write", doc.name, throw=True)
    projects = projects_editable_for_ticket(user, doc.cc_organization)
    return {
        "projects": projects,
        "can_edit_project": can_edit_ticket_project(user, doc.cc_organization),
        "current_project": doc.cc_project,
    }


@frappe.whitelist()
@agent_only
def get_assignable_agents(
    organization: str | None = None,
    ticket_id: str | None = None,
    project: str | None = None,
    search: str | None = None,
):
    """Agents who may be assigned on this ticket (project members when project is set)."""
    if ticket_id:
        ticket = frappe.db.get_value(
            "HD Ticket",
            ticket_id,
            ["cc_organization", "cc_project"],
            as_dict=True,
        )
        if ticket:
            organization = organization or ticket.cc_organization
            project = project or ticket.cc_project

    return get_assignable_users_for_ticket(
        organization,
        project=project,
        search=search,
        ticket_id=ticket_id,
        user=frappe.session.user,
    )


@frappe.whitelist()
@agent_only
def route_ticket_to_cortexcraft(ticket_id: str):
    """Move a ticket to the Cortexcraft admin organisation (platform / global admins only)."""
    user = frappe.session.user
    if not is_platform_admin(user) and not is_global_administrator(user):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    cortexcraft = resolve_cortexcraft_organization()
    if not cortexcraft:
        frappe.throw(_("CortexCraft organisation is not configured on this site."))

    project = get_default_cortexcraft_project()
    if not project:
        frappe.throw(_("No active project exists for the CortexCraft organisation."))

    doc = frappe.get_doc("HD Ticket", ticket_id)
    source_org = doc.get("cc_organization")
    if source_org == cortexcraft:
        frappe.throw(_("Ticket is already under Administration."))

    doc.cc_routed_from_organization = source_org
    doc.cc_routed_from_project = doc.get("cc_project")
    doc.cc_organization = cortexcraft
    doc.cc_project = project
    doc.save(ignore_permissions=True)
    return {
        "name": doc.name,
        "cc_organization": doc.cc_organization,
        "cc_project": doc.cc_project,
        "cc_routed_from_organization": doc.cc_routed_from_organization,
    }


@frappe.whitelist()
@agent_only
def route_ticket_from_administration(ticket_id: str):
    """Return a ticket from Cortexcraft administration to its origin organisation."""
    from helpdesk.tenant.membership import user_can_manage_organization
    from helpdesk.tenant.session import get_session_organization

    user = frappe.session.user
    if not is_platform_admin(user) and not is_global_administrator(user):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    cortexcraft = resolve_cortexcraft_organization()
    if not cortexcraft:
        frappe.throw(_("CortexCraft organisation is not configured on this site."))

    doc = frappe.get_doc("HD Ticket", ticket_id)
    if doc.get("cc_organization") != cortexcraft:
        frappe.throw(_("Ticket is not under Administration."))

    source_org = doc.get("cc_routed_from_organization")
    if not source_org:
        frappe.throw(_("This ticket has no origin organisation to return to."))

    workspace = get_session_organization(user)
    if workspace and source_org != workspace and not is_global_administrator(user):
        frappe.throw(_("You can only return tickets routed from your active workspace."))

    if not user_can_manage_organization(user, source_org):
        frappe.throw(_("Not permitted for this organisation"), frappe.PermissionError)

    source_project = doc.get("cc_routed_from_project")
    doc.cc_organization = source_org
    if source_project and frappe.db.exists("CC Project", source_project):
        doc.cc_project = source_project
    doc.cc_routed_from_organization = None
    doc.cc_routed_from_project = None
    doc.save(ignore_permissions=True)
    return {
        "name": doc.name,
        "cc_organization": doc.cc_organization,
        "cc_project": doc.cc_project,
    }


@frappe.whitelist()
def list_switchable_organizations():
    """All organisations the user may switch to (Frappe Administrator / Organisations page only)."""
    user = frappe.session.user
    if not is_global_administrator(user):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return get_accessible_organizations(user, workspace_only=False)


@frappe.whitelist()
def switch_organization(organization: str | None = None):
    user = frappe.session.user
    if organization:
        if not user_can_manage_organization(user, organization) and organization not in get_user_member_organizations(
            user
        ):
            frappe.throw(_("You do not have access to this organisation"), frappe.PermissionError)
        set_active_organization(organization)
    else:
        if not is_platform_admin(user):
            frappe.throw(_("Only platform admins can clear workspace"), frappe.PermissionError)
        set_active_organization(None)
    frappe.db.commit()
    return get_workspace_context()


@frappe.whitelist()
def list_members(organization: str | None = None):
    organization = _resolve_workspace_scope(organization)
    if not user_can_manage_organization(frappe.session.user, organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    org = frappe.get_doc("CC Organization", organization)
    return [_serialize_org_member(m, organization) for m in org.members]


@frappe.whitelist()
def get_organization_member_profile(organization: str, user: str):
    """Full profile for an organisation member (org admins only)."""
    organization = _resolve_workspace_scope(organization)
    if not user_can_manage_organization(frappe.session.user, organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    org = frappe.get_doc("CC Organization", organization)
    if not any(m.user == user for m in org.members):
        frappe.throw(_("User is not a member of this organisation"))
    from helpdesk.tenant.user_profile_fields import GENDER_OPTIONS, list_language_options, user_profile_dict

    profile = user_profile_dict(user)
    roster = next((m for m in org.members if m.user == user), None)
    if roster and roster.get("phone") and not profile.get("phone_number"):
        profile["phone_number"] = roster.phone
        profile["phone"] = roster.phone
    profile["member_role"] = roster.member_role if roster else ""
    profile["cc_member_role"] = (roster.get("cc_member_role") if roster else "") or ""
    profile["role_label"] = resolve_member_role_label(
        roster.member_role if roster else "",
        roster.get("cc_member_role") if roster else None,
    )
    profile["active"] = bool(roster.active) if roster else False
    profile["gender_options"] = list(GENDER_OPTIONS)
    profile["language_options"] = list_language_options()
    from helpdesk.tenant.member_profile import list_profile_field_defs, parse_member_profile

    profile["member_profile"] = parse_member_profile(getattr(roster, "member_profile", None) if roster else None)
    profile["member_profile_fields"] = list_profile_field_defs(organization)
    return profile


@frappe.whitelist()
def update_organization_member_profile(
    organization: str,
    user: str,
    profile: dict | str | None = None,
):
    """Org admins may edit a member's user profile and org roster fields."""
    organization = _resolve_workspace_scope(organization)
    if not user_can_manage_organization(frappe.session.user, organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    org = frappe.get_doc("CC Organization", organization)
    row = next((m for m in org.members if m.user == user), None)
    if not row:
        frappe.throw(_("User is not a member of this organisation"))
    if not frappe.db.exists("User", user):
        frappe.throw(_("User account not found"))

    from helpdesk.tenant.member_profile import apply_member_profile
    from helpdesk.tenant.user_profile_fields import apply_user_profile_fields, format_phone_display

    data = frappe.parse_json(profile) if isinstance(profile, str) else (profile or {})
    user_doc = frappe.get_doc("User", user)
    user_doc.flags.ignore_password_policy = True
    user_patch = {
        key: data[key]
        for key in (
            "first_name",
            "last_name",
            "gender",
            "languages",
            "phone_country_code",
            "phone_extension",
            "phone_number",
            "user_image",
        )
        if key in data
    }
    if user_patch:
        apply_user_profile_fields(user_doc, user_patch)
        user_doc.save(ignore_permissions=True)

    if "member_profile" in data:
        apply_member_profile(row, data.get("member_profile") or {})

    phone_country_code = data.get("phone_country_code")
    phone_extension = data.get("phone_extension")
    phone_number = data.get("phone_number")
    if any(v is not None for v in (phone_country_code, phone_extension, phone_number)):
        row.phone = format_phone_display(
            phone_country_code or user_doc.get("cc_phone_country_code"),
            phone_extension or user_doc.get("cc_phone_extension"),
            phone_number or user_doc.get("mobile_no"),
        )

    org.save(ignore_permissions=True)
    return get_organization_member_profile(organization, user)


@frappe.whitelist()
def list_projects(organization: str | None = None, include_inactive: int = 0):
    organization = _resolve_workspace_scope(organization)
    user = frappe.session.user
    member_projects = get_user_projects(user, organization)
    if not (
        user_can_manage_projects(user, organization)
        or user_belongs_to_organization(user, organization)
        or member_projects
    ):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    filters = {"cc_organization": organization, "archived": 0}
    if not include_inactive:
        filters["active"] = 1
    if not user_can_manage_projects(user, organization):
        if not member_projects:
            return []
        filters["name"] = ["in", member_projects]
    return frappe.get_all(
        "CC Project",
        filters=filters,
        fields=["name", "project_name", "description", "cc_organization", "active"],
        order_by="project_name asc",
    )


@frappe.whitelist()
def add_member(organization: str, user: str, member_role: str = "Customer"):
    org = _require_org_manage(organization)
    email = get_email_id(user)
    if any(m.user == user for m in org.members):
        frappe.throw(_("User is already a member of this organisation"))
    org.append("members", {"user": user, "email": email, "member_role": member_role, "active": 1})
    org.save(ignore_permissions=True)
    return list_members(organization)


@frappe.whitelist()
def remove_member(organization: str, user: str):
    org = _require_org_manage(organization)
    org.members = [m for m in org.members if m.user != user]
    org.save(ignore_permissions=True)
    _remove_user_from_organization_projects(organization, user)
    sync_user_login_access(user)
    return list_members(organization)


@frappe.whitelist()
def update_organization_member(
    organization: str,
    user: str,
    member_role: str | None = None,
    cc_member_role: str | None = None,
    phone: str | None = None,
    active: int | None = None,
    member_profile: dict | str | None = None,
):
    org = _require_org_manage(organization)
    row = next((m for m in org.members if m.user == user), None)
    if not row:
        frappe.throw(_("User is not a member of this organisation"))
    if cc_member_role is not None:
        row.cc_member_role = cc_member_role or None
        sync_member_row_roles(row, organization)
        member_role = row.member_role
    elif member_role is not None:
        row.member_role = member_role
        sync_member_row_roles(row, organization)
        member_role = row.member_role
    if phone is not None:
        row.phone = phone
    if member_profile is not None:
        from helpdesk.tenant.member_profile import apply_member_profile

        payload = frappe.parse_json(member_profile) if isinstance(member_profile, str) else member_profile
        apply_member_profile(row, payload or {})
    if active is not None:
        row.active = 1 if int(active) else 0
    org.save(ignore_permissions=True)
    if member_role is not None or active is not None:
        _sync_organization_member_to_projects(
            organization,
            user,
            member_role=member_role,
            cc_member_role=row.get("cc_member_role"),
            active=row.active,
        )
    if (member_role is not None or cc_member_role is not None) and row.active:
        from helpdesk.tenant.membership import apply_member_role_to_user

        apply_member_role_to_user(
            user,
            row.member_role,
            agent_name=frappe.db.get_value("User", user, "full_name"),
        )
    sync_user_login_access(user)
    return list_members(organization)


@frappe.whitelist()
def list_scoped_helpdesk_admins(active_only: int | None = None):
    """Helpdesk staff (Admin/Technician tiers) with one row per organisation membership."""
    user = frappe.session.user
    if not _can_list_scoped_helpdesk_admins(user):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    from helpdesk.tenant.user_profile_fields import user_profile_dict

    active_filter = _parse_active_only_filter(active_only)
    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for org in _organizations_for_helpdesk_admin_list(user):
        doc = frappe.get_doc("CC Organization", org["name"])
        for member in doc.members:
            if member.member_role not in HELPDESK_ADMIN_MEMBER_ROLES:
                continue
            pair = (doc.name, member.user)
            if pair in seen:
                continue
            seen.add(pair)
            if active_filter == 1 and not member.active:
                continue
            if active_filter == 0 and member.active:
                continue
            profile = user_profile_dict(member.user)
            rows.append(
                {
                    "row_key": f"{doc.name}::{member.user}",
                    "organization": doc.name,
                    "organization_name": org.get("organization_name") or doc.name,
                    "user": member.user,
                    "name": member.user,
                    "agent_name": profile.get("full_name") or member.user,
                    "user_image": profile.get("user_image") or "",
                    "is_active": int(member.active or 0),
                    "member_role": member.member_role,
                    "cc_member_role": member.get("cc_member_role") or "",
                    "role_label": resolve_member_role_label(
                        member.member_role, member.get("cc_member_role")
                    ),
                }
            )

    rows.sort(key=lambda row: ((row["agent_name"] or "").lower(), row["organization_name"].lower()))
    return rows


@frappe.whitelist()
def update_scoped_helpdesk_admin_active(
    organization: str,
    user: str,
    active: int | bool,
):
    """Toggle org-scoped helpdesk admin/technician membership without affecting other orgs."""
    return update_organization_member(
        organization=organization,
        user=user,
        active=1 if int(active) else 0,
    )


@frappe.whitelist()
def get_organization_profile(organization: str | None = None):
    user = frappe.session.user
    org = organization or get_active_organization(user) or get_session_organization(user)
    if not org:
        frappe.throw(_("Select a workspace first"))
    if not user_can_manage_organization(user, org):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    doc = frappe.get_doc("CC Organization", org)
    return org_profile_dict(doc)


@frappe.whitelist()
def update_organization(organization: str | None = None, profile: dict | str | None = None):
    user = frappe.session.user
    org = organization or get_active_organization(user) or get_session_organization(user)
    if not org:
        frappe.throw(_("Select a workspace first"))
    if not user_can_manage_organization(user, org):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    data = _parse_profile_payload(profile)
    doc = frappe.get_doc("CC Organization", org)
    apply_org_profile(doc, data)
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return org_profile_dict(doc)


@frappe.whitelist()
def create_organization(
    organization_name: str,
    slug: str,
    email_domains: str = "",
    profile: dict | str | None = None,
):
    if not is_platform_admin(frappe.session.user):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    from helpdesk.tenant.archive import _ensure_unique_org_identity

    slug = slug.strip().lower()
    _ensure_unique_org_identity(organization_name, slug)
    payload = _parse_profile_payload(profile)
    doc = frappe.get_doc(
        {
            "doctype": "CC Organization",
            "organization_name": organization_name,
            "slug": slug,
            "email_domains": email_domains or payload.get("email_domains") or "",
            "active": 1,
        }
    )
    apply_org_profile(doc, payload)
    doc.insert(ignore_permissions=True)
    ensure_creator_access_to_organization(doc.name, frappe.session.user)
    set_active_organization(doc.name)
    frappe.db.commit()
    return org_profile_dict(doc)


@frappe.whitelist()
def create_project(
    organization: str,
    project_name: str,
    description: str = "",
    members: list | None = None,
):
    if not user_can_manage_projects(frappe.session.user, organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    doc = frappe.get_doc(
        {
            "doctype": "CC Project",
            "project_name": project_name.strip(),
            "description": (description or "").strip(),
            "cc_organization": organization,
            "active": 1,
        }
    )
    for row in members or []:
        doc.append(
            "members",
            {
                "user": row.get("user"),
                "member_role": row.get("member_role") or "Customer",
                "active": 1,
            },
        )
    doc.insert(ignore_permissions=True)
    from helpdesk.tenant.membership import ensure_hd_agent_for_user

    for row in doc.members:
        if row.active and row.member_role == "Agent" and row.user:
            ensure_hd_agent_for_user(row.user)
    return {"name": doc.name}


@frappe.whitelist()
def update_project(
    project: str,
    project_name: str | None = None,
    description: str | None = None,
    active: int | None = None,
):
    doc = frappe.get_doc("CC Project", project)
    if not user_can_manage_projects(frappe.session.user, doc.cc_organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    if project_name is not None:
        doc.project_name = project_name.strip()
    if description is not None and doc.meta.get_field("description"):
        doc.description = (description or "").strip()
    if active is not None:
        doc.active = 1 if int(active) else 0
    doc.save(ignore_permissions=True)
    return {"name": doc.name, "project_name": doc.project_name, "description": doc.get("description") or "", "active": doc.active}


@frappe.whitelist()
def delete_project(project: str):
    from helpdesk.tenant.archive import permanently_delete_project

    return permanently_delete_project(project)


@frappe.whitelist()
def archive_project(project: str):
    from helpdesk.tenant.archive import archive_project as _archive_project

    return _archive_project(project)


@frappe.whitelist()
def restore_project(project: str):
    from helpdesk.tenant.archive import restore_project as _restore_project

    return _restore_project(project)


@frappe.whitelist()
def archive_organization(organization: str):
    from helpdesk.tenant.archive import archive_organization as _archive_organization

    result = _archive_organization(organization)
    return {**result, "context": get_workspace_context()}


@frappe.whitelist()
def restore_organization(organization: str):
    from helpdesk.tenant.archive import restore_organization as _restore_organization

    return _restore_organization(organization)


@frappe.whitelist()
def permanently_delete_organization(organization: str):
    from helpdesk.tenant.archive import permanently_delete_organization as _delete

    result = _delete(organization)
    return {**result, "context": get_workspace_context()}


@frappe.whitelist()
def list_archived_organizations():
    from helpdesk.tenant.archive import list_archived_organizations as _list

    return _list()


@frappe.whitelist()
def list_archived_projects(organization: str | None = None):
    from helpdesk.tenant.archive import list_archived_projects as _list

    return _list(organization=organization)


def _serialize_project_members(doc) -> list[dict]:
    return [
        {
            "user": m.user,
            "email": m.email or get_email_id(m.user),
            "member_role": m.member_role,
            "active": m.active,
        }
        for m in doc.members
    ]


def _require_project_view(project: str):
    doc = frappe.get_doc("CC Project", project)
    user = frappe.session.user
    if user_can_manage_projects(user, doc.cc_organization):
        return doc
    if user_belongs_to_project(user, project):
        return doc
    frappe.throw(_("Not permitted"), frappe.PermissionError)


def _require_project_manage(project: str):
    doc = frappe.get_doc("CC Project", project)
    if not user_can_manage_projects(frappe.session.user, doc.cc_organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return doc


def _require_org_manage(organization: str):
    if not user_can_manage_organization(frappe.session.user, organization):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return frappe.get_doc("CC Organization", organization)


def _remove_user_from_organization_projects(organization: str, user: str) -> None:
    for project in frappe.get_all(
        "CC Project", filters={"cc_organization": organization}, pluck="name"
    ):
        doc = frappe.get_doc("CC Project", project)
        if not any(m.user == user for m in doc.members):
            continue
        doc.members = [m for m in doc.members if m.user != user]
        doc.save(ignore_permissions=True)


def _sync_organization_member_to_projects(
    organization: str,
    user: str,
    *,
    member_role: str | None = None,
    cc_member_role: str | None = None,
    active: int | None = None,
) -> None:
    for project in frappe.get_all(
        "CC Project", filters={"cc_organization": organization}, pluck="name"
    ):
        doc = frappe.get_doc("CC Project", project)
        row = next((m for m in doc.members if m.user == user), None)
        if not row:
            continue
        changed = False
        if member_role is not None and row.member_role != member_role:
            row.member_role = member_role
            changed = True
        if cc_member_role is not None and row.get("cc_member_role") != cc_member_role:
            row.cc_member_role = cc_member_role
            changed = True
        if active is not None and row.active != active:
            row.active = active
            changed = True
        if changed:
            doc.save(ignore_permissions=True)


@frappe.whitelist()
def get_project(project: str):
    doc = _require_project_view(project)
    return {
        "name": doc.name,
        "project_name": doc.project_name,
        "description": doc.get("description") or "",
        "cc_organization": doc.cc_organization,
        "active": doc.active,
        "members": _serialize_project_members(doc),
    }


def _get_organization_member_role(organization: str, user: str) -> str:
    org = frappe.get_doc("CC Organization", organization)
    for row in org.members:
        if row.user == user:
            if not row.active:
                frappe.throw(
                    _("Enable this user on the Members page before adding them to a project")
                )
            return row.member_role or "Customer"
    frappe.throw(_("User must be added on the Members page before joining a project"))


@frappe.whitelist()
def add_project_member(project: str, user: str, member_role: str | None = None):
    doc = _require_project_manage(project)
    if any(m.user == user for m in doc.members):
        frappe.throw(_("User is already a member of this project"))
    resolved_role = _get_organization_member_role(doc.cc_organization, user)
    doc.append(
        "members",
        {
            "user": user,
            "email": get_email_id(user),
            "member_role": resolved_role,
            "active": 1,
        },
    )
    doc.save(ignore_permissions=True)
    if resolved_role == "Agent":
        from helpdesk.tenant.membership import ensure_hd_agent_for_user

        ensure_hd_agent_for_user(user)
    sync_user_login_access(user)
    return get_project(project)


@frappe.whitelist()
def remove_project_member(project: str, user: str):
    doc = _require_project_manage(project)
    doc.members = [m for m in doc.members if m.user != user]
    doc.save(ignore_permissions=True)
    sync_user_login_access(user)
    return get_project(project)


@frappe.whitelist()
def update_project_member(
    project: str,
    user: str,
    member_role: str | None = None,
    active: int | None = None,
):
    doc = _require_project_manage(project)
    row = next((m for m in doc.members if m.user == user), None)
    if not row:
        frappe.throw(_("User is not a member of this project"))
    if member_role is not None and member_role != row.member_role:
        frappe.throw(_("Change member role on the Members page, not from project assignment"))
    if active is not None:
        row.active = 1 if int(active) else 0
    doc.save(ignore_permissions=True)
    if row.member_role == "Agent" and row.active:
        from helpdesk.tenant.membership import ensure_hd_agent_for_user

        ensure_hd_agent_for_user(user)
    sync_user_login_access(user)
    return get_project(project)


@frappe.whitelist()
def reset_member_password(organization: str, user: str, password: str):
    """Set a new password for an organisation member (Members page)."""
    if not can_create_org_member(frappe.session.user):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    if not user_can_manage_organization(frappe.session.user, organization):
        frappe.throw(_("Not permitted for this organisation"), frappe.PermissionError)
    org = frappe.get_doc("CC Organization", organization)
    if not any(m.user == user for m in org.members):
        frappe.throw(_("User is not a member of this organisation"))
    pwd = (password or "").strip()
    if not pwd:
        frappe.throw(_("Password is required"))
    if not frappe.db.exists("User", user):
        frappe.throw(_("User account not found"))
    from frappe.utils.password import update_password

    user_doc = frappe.get_doc("User", user)
    user_doc.flags.ignore_password_policy = True
    update_password(user, pwd, logout_all_sessions=True)
    return {"user": user}


@frappe.whitelist()
def create_member_user(
    organization: str,
    email: str,
    first_name: str,
    member_role: str = "Customer",
    cc_member_role: str | None = None,
    last_name: str = "",
    password: str | None = None,
    phone: str | None = None,
    phone_country_code: str | None = None,
    phone_extension: str | None = None,
    phone_number: str | None = None,
    project: str | None = None,
    member_profile: dict | str | None = None,
):
    """Create a User, optional org roster entry, and project membership."""
    user = frappe.session.user
    if not can_create_org_member(user):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    if not user_can_manage_organization(user, organization):
        frappe.throw(_("Not permitted for this organisation"), frappe.PermissionError)
    email = (email or "").strip().lower()
    if not email or "@" not in email:
        frappe.throw(_("A valid email is required"))

    if cc_member_role:
        member_role = resolve_permission_tier(member_role, cc_member_role)
    elif not cc_member_role:
        from helpdesk.tenant.member_roles import get_member_role_for_tier

        cc_member_role = get_member_role_for_tier(organization, member_role)

    portal_roles = frozenset({"Customer", "Developer"})
    user_type = "Website User" if member_role in portal_roles else "System User"

    display_name = f"{first_name} {last_name}".strip() or first_name or email

    if frappe.db.exists("User", email):
        user_name = email
    else:
        doc = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": first_name,
                "last_name": last_name or "",
                "send_welcome_email": 0,
                "user_type": user_type,
            }
        )
        doc.flags.ignore_password_policy = True
        doc.insert(ignore_permissions=True)
        user_name = doc.name
        pwd = password or "admin"
        from frappe.utils.password import update_password

        update_password(user_name, pwd, logout_all_sessions=False)

    from helpdesk.tenant.user_profile_fields import apply_user_profile_fields, format_phone_display

    user_doc = frappe.get_doc("User", user_name)
    apply_user_profile_fields(
        user_doc,
        {
            "phone_country_code": phone_country_code,
            "phone_extension": phone_extension,
            "phone_number": phone_number or phone,
            "gender": "",
        },
    )
    user_doc.save(ignore_permissions=True)
    roster_phone = format_phone_display(
        phone_country_code,
        phone_extension,
        phone_number or phone,
    )

    from helpdesk.tenant.membership import apply_member_role_to_user

    apply_member_role_to_user(user_name, member_role, agent_name=display_name)

    from helpdesk.tenant.member_profile import apply_member_profile, serialize_member_profile

    profile_payload = serialize_member_profile(
        frappe.parse_json(member_profile) if isinstance(member_profile, str) else (member_profile or {})
    )

    org = frappe.get_doc("CC Organization", organization)
    existing_row = next((m for m in org.members if m.user == user_name), None)
    if existing_row:
        existing_row.member_role = member_role
        existing_row.cc_member_role = cc_member_role
        existing_row.active = 1
        if roster_phone or phone:
            existing_row.phone = (roster_phone or phone or "").strip()
        if profile_payload:
            apply_member_profile(existing_row, profile_payload)
        org.save(ignore_permissions=True)
    else:
        member_row = {
            "user": user_name,
            "email": email,
            "phone": (roster_phone or phone or "").strip(),
            "cc_member_role": cc_member_role,
            "member_role": member_role,
            "active": 1,
        }
        if profile_payload:
            member_row["member_profile"] = profile_payload
        org.append("members", member_row)
        org.save(ignore_permissions=True)
    target_project = project
    if not target_project:
        projects = frappe.get_all(
            "CC Project",
            filters={"cc_organization": organization, "active": 1},
            pluck="name",
            limit=1,
        )
        target_project = projects[0] if projects else None
    if target_project:
        add_project_member(target_project, user_name, member_role)
    from helpdesk.tenant.session import set_user_default_organization

    set_user_default_organization(user_name, organization)
    from helpdesk.tenant.contact import ensure_org_contact

    ensure_org_contact(user_name, email, first_name, last_name or "", organization)
    sync_user_login_access(user_name)
    frappe.db.commit()
    return {"user": user_name, "email": email, "member_role": member_role, "project": target_project}
