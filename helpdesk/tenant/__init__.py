"""CC-Tickets organisation tenancy (tenant-core rules in Python).

Import from submodules directly, e.g. ``helpdesk.tenant.context`` — avoid
eager re-exports here to prevent circular imports during API module load.
"""

__all__ = [
    "TenantResolutionError",
    "get_active_organization",
    "is_in_workspace",
    "require_tenant_context",
    "resolve_tenant_context",
    "set_active_organization",
]
