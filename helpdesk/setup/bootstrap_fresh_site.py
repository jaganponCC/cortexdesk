"""Idempotent bootstrap for fresh Docker sites missing after_install data.

Run: bench --site helpdesk.localhost execute helpdesk.setup.bootstrap_fresh_site.execute
"""

from __future__ import annotations


def execute() -> None:
    import frappe

    _run_tenancy_patches()
    _seed_helpdesk_defaults()
    frappe.db.commit()
    print("bootstrap_fresh_site: complete")


def _run_tenancy_patches() -> None:
    from helpdesk.patches.add_cc_organization_tenancy import (
        execute as org_tenancy,
    )
    from helpdesk.patches.add_cc_project_tenancy import (
        execute as project_tenancy,
    )
    from helpdesk.patches.add_ticket_routed_from_fields import (
        execute as routed_fields,
    )
    from helpdesk.patches.add_ticket_notification_watchers import (
        execute as notification_watchers,
    )
    from helpdesk.patches.add_ticketflow_metadata_fields import (
        execute as metadata_fields,
    )

    org_tenancy()
    project_tenancy()
    routed_fields()
    metadata_fields()
    notification_watchers()


def _seed_helpdesk_defaults() -> None:
    from helpdesk.patches.firecontrol_workflow_defaults import (
        execute as firecontrol_defaults,
    )
    from helpdesk.setup.install import (
        add_default_agent_groups,
        add_default_sla,
        add_default_ticket_priorities,
    )
    from helpdesk.setup.seed_firecontrol_demo import execute as seed_demo
    from helpdesk.setup.ticket_type import (
        create_fallback_ticket_type,
        create_ootb_ticket_types,
    )

    firecontrol_defaults()
    add_default_ticket_priorities()
    add_default_sla()
    create_fallback_ticket_type()
    create_ootb_ticket_types()
    add_default_agent_groups()
    from helpdesk.setup.file import create_helpdesk_folder

    create_helpdesk_folder()
    seed_demo()
