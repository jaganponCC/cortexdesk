app_name = "helpdesk"
app_title = "CortexCraft"
app_publisher = "CortexCraft"
app_description = "Customer Service Software"
app_icon = "octicon octicon-file-directory"
app_color = "grey"
app_email = "hello@frappe.io"
app_license = "AGPLv3"
required_apps = ["telephony"]
require_type_annotated_api_methods = True

add_to_apps_screen = [
    {
        "name": "helpdesk",
        "logo": "/assets/helpdesk/desk/favicon.png",
        "title": "CortexCraft",
        "route": "/ticket_hub",
        "has_permission": "helpdesk.api.permission.has_app_permission",
    }
]

get_site_info = "helpdesk.activation.get_site_info"

after_install = "helpdesk.setup.install.after_install"
after_migrate = [
    "helpdesk.search.build_index_in_background",
    "helpdesk.search.download_corpus",
]


# Full Text Search
# ------------------

sqlite_search = ["helpdesk.search_sqlite.HelpdeskSearch"]

scheduler_events = {
    "all": [
        "helpdesk.search.build_index_if_not_exists",
        "helpdesk.search.download_corpus",
    ],
    "daily": [
        "helpdesk.helpdesk.doctype.hd_ticket.hd_ticket.close_tickets_after_n_days"
    ],
    "hourly_long": [
        "helpdesk.helpdesk.doctype.hd_ticket.hd_ticket.update_sla_status_in_ticket"
    ],
    "cron": {
        "*/10 * * * *": [
            "helpdesk.helpdesk.doctype.hd_ticket.sla_escalation.process_sla_escalations"
        ],
    },
}


website_route_rules = [
    {
        "from_route": "/helpdesk/<path:app_path>",
        "to_route": "helpdesk",
    },
    {
        "from_route": "/ticket_hub/<path:app_path>",
        "to_route": "ticket_hub",
    },
    {
        "from_route": "/desk",
        "to_route": "desk",
    },
    {
        "from_route": "/desk/<path:app_path>",
        "to_route": "desk",
    },
]

user_invitation = {
    "allowed_roles": {
        "Agent Manager": ["Agent", "Agent Manager"],
        "System Manager": ["Agent", "Agent Manager", "System Manager"],
    },
    "after_accept": "helpdesk.helpdesk.hooks.user_invitation.after_accept",
}

doc_events = {
    "Contact": {
        "before_insert": "helpdesk.overrides.contact.before_insert",
    },
    "Assignment Rule": {
        "on_trash": "helpdesk.extends.assignment_rule.on_assignment_rule_trash",
        "validate": "helpdesk.extends.assignment_rule.on_assignment_rule_validate",
    },
    "ToDo": {
        "after_insert": "helpdesk.extends.todo.on_todo_after_insert",
    },
    "HD Ticket": {
        "after_insert": [
            "helpdesk.api.ticket_webhooks.on_ticket_event",
            "helpdesk.api.ticket_automation.on_ticket_event",
        ],
        "on_update": [
            "helpdesk.api.ticket_webhooks.on_ticket_event",
            "helpdesk.api.ticket_automation.on_ticket_event",
        ],
    },
}

has_permission = {
    "HD Ticket": "helpdesk.helpdesk.doctype.hd_ticket.hd_ticket.has_permission",
    "HD Saved Reply": "helpdesk.helpdesk.doctype.hd_saved_reply.hd_saved_reply.has_permission",
    "HD Article": "helpdesk.helpdesk.doctype.hd_article.hd_article.has_permission",
    "HD Article Category": "helpdesk.helpdesk.doctype.hd_article_category.hd_article_category.has_permission",
    "Contact": "helpdesk.tenant.contact.has_permission",
    "CC Project": "helpdesk.tenant.cc_doctype_permissions.cc_project_has_permission",
    "CC Organization": "helpdesk.tenant.cc_doctype_permissions.cc_organization_has_permission",
}

permission_query_conditions = {
    "HD Ticket": "helpdesk.helpdesk.doctype.hd_ticket.hd_ticket.permission_query",
    "HD Saved Reply": "helpdesk.helpdesk.doctype.hd_saved_reply.hd_saved_reply.permission_query",
    "HD Notification": "helpdesk.helpdesk.doctype.hd_notification.hd_notification_permissions.permission_query",
    "Contact": "helpdesk.tenant.contact.permission_query",
    "CC Project": "helpdesk.tenant.cc_doctype_permissions.cc_project_permission_query",
    "CC Organization": "helpdesk.tenant.cc_doctype_permissions.cc_organization_permission_query",
}

# DocType Class
# ---------------
# Override standard doctype classes
override_doctype_class = {
    "Email Account": "helpdesk.overrides.email_account.CustomEmailAccount",
    "Customer": "helpdesk.integrations.erpnext.customer.CustomCustomer",
    "User Permission": "helpdesk.integrations.erpnext.user_permission.CustomUserPermission",
    "DocShare": "helpdesk.integrations.erpnext.doc_share.CustomDocShare",
}

ignore_links_on_delete = [
    "HD Notification",
    "HD Ticket Comment",
]

doctype_list_js = {
    "Customer": "public/erpnext/customer_list.js",
}

# setup wizard
# setup_wizard_requires = "assets/helpdesk/js/setup_wizard.js"
# setup_wizard_stages = "helpdesk.setup.setup_wizard.get_setup_stages"
setup_wizard_complete = "helpdesk.setup.setup_wizard.setup_complete"


# Testing
# ---------------

before_tests = "helpdesk.test_utils.before_tests"
auth_hooks = ["helpdesk.auth.authenticate"]
on_login = ["helpdesk.setup.demo_login.on_login"]

before_request = ["helpdesk.tenant.host.before_request"]
get_website_user_home_page = "helpdesk.setup.portal_home.get_portal_home_page"
role_home_page = {
    "Customer": ["helpdesk/my-tickets"],
    "Developer": ["helpdesk/my-tickets"],
}
