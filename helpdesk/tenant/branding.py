"""Display-name normalization for org and product branding."""

from __future__ import annotations

from helpdesk.tenant.constants import (
    CORTEXCRAFT_ORG_DISPLAY_NAME,
    FIRECONTROL_ORG_DISPLAY_NAME,
    FIRECONTROL_ORG_NAME,
)


def normalize_brand_name(name: str | None) -> str | None:
    if not name:
        return name
    if name.strip().lower() == "cortexcraft":
        return CORTEXCRAFT_ORG_DISPLAY_NAME
    return name


def normalize_organization_display_name(
    organization_name: str | None,
    organization_id: str | None = None,
) -> str | None:
    if organization_name:
        if organization_name.strip().lower() == "cortexcraft":
            return CORTEXCRAFT_ORG_DISPLAY_NAME
        if organization_name == FIRECONTROL_ORG_NAME:
            return FIRECONTROL_ORG_DISPLAY_NAME
        return organization_name
    if organization_id == "Cortexcraft":
        return CORTEXCRAFT_ORG_DISPLAY_NAME
    if organization_id == FIRECONTROL_ORG_NAME:
        return FIRECONTROL_ORG_DISPLAY_NAME
    return organization_name or organization_id
