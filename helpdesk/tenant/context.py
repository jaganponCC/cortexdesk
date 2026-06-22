"""
Python adapter mirroring @cortexcraft/tenant-core resolveTenantContext.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import frappe

from helpdesk.tenant.constants import PLATFORM_ADMIN_ROLE, SESSION_ORG_KEY
from helpdesk.tenant.membership import get_user_member_organizations
from helpdesk.tenant.session import get_session_organization


@dataclass
class TenantResolutionSuccess:
    organization_id: str = ""

    @property
    def ok(self) -> Literal[True]:
        return True


@dataclass
class TenantResolutionError(Exception):
    ok: Literal[False] = False
    status: int = 403
    code: str = ""
    error: str = ""

    def __str__(self) -> str:
        return self.error


def resolve_tenant_context(
    user: str | None = None,
    *,
    organization_id: str | None = None,
    platform_admin_role: str = PLATFORM_ADMIN_ROLE,
) -> TenantResolutionSuccess | TenantResolutionError:
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    oid = organization_id or get_session_organization(user)

    if not oid:
        memberships = get_user_member_organizations(user)
        if len(memberships) == 1:
            oid = memberships[0]

    if not oid:
        if platform_admin_role in roles or user == "Administrator":
            return TenantResolutionError(
                status=403,
                code="ORG_CONTEXT_REQUIRED",
                error="Select an organisation workspace first.",
            )
        return TenantResolutionError(
            status=403,
            code="ORG_NOT_ASSIGNED",
            error="Your account is not assigned to an organisation.",
        )

    if not frappe.db.exists("CC Organization", {"name": oid, "active": 1}):
        return TenantResolutionError(
            status=403,
            code="INVALID_SCOPE",
            error="Invalid or inactive organisation.",
        )

    if user != "Administrator" and platform_admin_role not in roles:
        if oid not in get_user_member_organizations(user):
            return TenantResolutionError(
                status=403,
                code="ORG_NOT_ASSIGNED",
                error="You do not have access to this organisation.",
            )

    return TenantResolutionSuccess(organization_id=oid)


def require_tenant_context(user: str | None = None) -> str:
    result = resolve_tenant_context(user=user)
    if isinstance(result, TenantResolutionError):
        frappe.throw(result.error, frappe.PermissionError, result.code)
    return result.organization_id


def is_in_workspace(user: str | None = None) -> bool:
    user = user or frappe.session.user
    if frappe.session.data.get(SESSION_ORG_KEY):
        return True
    return len(get_user_member_organizations(user)) == 1
