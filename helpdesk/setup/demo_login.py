"""Redirect portal customers away from Frappe desk profile after login."""

from helpdesk.setup.agent_home import apply_agent_login_redirect
from helpdesk.setup.portal_home import apply_portal_login_redirect
from helpdesk.tenant.login_access import validate_login_access


def on_login(login_manager):
    validate_login_access(login_manager)
    apply_portal_login_redirect(login_manager.user)
    apply_agent_login_redirect(login_manager.user)
    from helpdesk.tenant.host import sync_workspace_session_from_host
    from helpdesk.tenant.session import ensure_agent_workspace

    sync_workspace_session_from_host(login_manager.user)
    ensure_agent_workspace(login_manager.user)
