import frappe


@frappe.whitelist(allow_guest=True)
def get_config():
    fields = [
        "brand_name",
        "brand_logo",
        "favicon",
        "prefer_knowledge_base",
        "setup_complete",
        "skip_email_workflow",
        "is_feedback_mandatory",
        "restrict_tickets_by_agent_group",
        "assign_within_team",
        "disable_saved_replies_global_scope",
        "enable_comment_reactions",
    ]
    res = frappe.get_value(doctype="HD Settings", fieldname=fields, as_dict=True)

    from helpdesk.tenant.branding import normalize_brand_name

    res.brand_name = normalize_brand_name(res.brand_name) or "CortexCraft"
    res.favicon = (
        res.favicon
        or frappe.db.get_single_value("Website Settings", "favicon")
        or "/assets/helpdesk/desk/favicon.png"
    )
    return res
