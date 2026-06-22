PLATFORM_ADMIN_ROLE = "HD Platform Admin"
PRODUCT_NAME = "CortexDesk"
WORKSPACE_HOST_SUFFIX_PROD = "cortexdesk.cortexcraft.com"
WORKSPACE_HOST_SUFFIX_LOCAL = "cortexdesk.localhost"
LEGACY_WORKSPACE_HOST_SUFFIXES = (
    "helpdesk.cortexcraft.com",
    "helpdesk.localhost",
)
WORKSPACE_HOST_SUFFIXES = (
    WORKSPACE_HOST_SUFFIX_PROD,
    WORKSPACE_HOST_SUFFIX_LOCAL,
    *LEGACY_WORKSPACE_HOST_SUFFIXES,
)
LOCAL_WORKSPACE_HOST_SUFFIXES = frozenset(
    {WORKSPACE_HOST_SUFFIX_LOCAL, "helpdesk.localhost"}
)
CORTEXCRAFT_ORG_SLUG = "cortexcraft"
CORTEXCRAFT_ORG_DISPLAY_NAME = "CortexCraft"
FIRECONTROL_ORG_SLUG = "firecontrol"
FIRECONTROL_ORG_NAME = "FireControl"
FIRECONTROL_ORG_DISPLAY_NAME = "Fire Control Services Limited"
ORGANIZATION_DOCTYPE = "CC Organization"
MEMBER_CHILD_TABLE = "CC Organization Member"
TICKET_ORG_FIELD = "cc_organization"
NOTIFICATION_ORG_FIELD = "cc_organization"
SESSION_ORG_KEY = "cc_active_organization"
