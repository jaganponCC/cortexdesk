"""Bootstrap local/production site with Fire Control Services Limited + FCSL staff roster.

Wipes tenant data (keeps Administrator), applies Customer Reg Form org details,
seeds member roles/profile fields, imports FSCL Staff List.

Run:
  bench --site <site> execute helpdesk.setup.bootstrap_fcsl_site.execute
  bench --site <site> execute helpdesk.setup.bootstrap_fcsl_site.execute --kwargs "{'dry_run': True}"
  bench --site <site> execute helpdesk.setup.bootstrap_fcsl_site.execute --kwargs "{'skip_wipe': True}"
"""

from __future__ import annotations

import frappe

from helpdesk.setup.import_fcsl_staff_list import (
    apply_customer_reg_to_organization,
    execute as import_fcsl_staff,
)


def execute(dry_run: bool = False, skip_wipe: bool = False, xlsx_path: str | None = None):
    if dry_run:
        print("=== bootstrap_fcsl_site (dry run) ===")
        apply_customer_reg_to_organization(xlsx_path=xlsx_path, dry_run=True)
        import_fcsl_staff(dry_run=True, xlsx_path=xlsx_path)
        return

    if not skip_wipe:
        from helpdesk.setup.reset_production_tenant_data import run_full_reset

        print(">>> Wiping tenant data (Administrator login preserved)...")
        run_full_reset(reseed_cortexcraft=False)

    _ensure_helpdesk_baseline()
    org = apply_customer_reg_to_organization(xlsx_path=xlsx_path)
    print(f">>> Fire Control organisation ready: {org}")
    import_fcsl_staff(xlsx_path=xlsx_path)
    frappe.db.commit()
    frappe.clear_cache()
    print("bootstrap_fcsl_site: complete")


def _ensure_helpdesk_baseline() -> None:
    from helpdesk.patches.add_cc_organization_tenancy import execute as org_tenancy
    from helpdesk.patches.add_cc_project_tenancy import execute as project_tenancy
    from helpdesk.patches.add_ticket_routed_from_fields import execute as routed_fields
    from helpdesk.patches.add_ticket_notification_watchers import execute as notification_watchers
    from helpdesk.patches.add_ticket_custom_form_fields import execute as ticket_custom_form_fields
    from helpdesk.patches.add_ticketflow_metadata_fields import execute as metadata_fields
    from helpdesk.patches.add_user_profile_extended_fields import execute as user_profile_fields
    from helpdesk.patches.firecontrol_workflow_defaults import execute as firecontrol_defaults
    from helpdesk.setup.install import (
        add_default_agent_groups,
        add_default_sla,
        add_default_ticket_priorities,
    )
    from helpdesk.setup.ticket_type import create_fallback_ticket_type, create_ootb_ticket_types

    org_tenancy()
    project_tenancy()
    routed_fields()
    metadata_fields()
    ticket_custom_form_fields()
    user_profile_fields()
    notification_watchers()
    firecontrol_defaults()
    add_default_ticket_priorities()
    add_default_sla()
    create_fallback_ticket_type()
    create_ootb_ticket_types()
    add_default_agent_groups()
    from helpdesk.setup.file import create_helpdesk_folder

    create_helpdesk_folder()
    frappe.db.commit()
