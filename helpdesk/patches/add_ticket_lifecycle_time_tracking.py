"""Lifecycle fields (due date, weight, health, confidential, time estimate) on HD Ticket."""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from helpdesk.tenant.db_schema import physical_column_exists


def execute():
    create_custom_fields(
        {
            "HD Ticket": [
                {
                    "fieldname": "due_date",
                    "fieldtype": "Date",
                    "label": "Due Date",
                    "insert_after": "priority",
                    "in_standard_filter": 1,
                },
                {
                    "fieldname": "weight",
                    "fieldtype": "Int",
                    "label": "Weight",
                    "insert_after": "due_date",
                    "description": "Story points or triage weight",
                },
                {
                    "fieldname": "health_status",
                    "fieldtype": "Select",
                    "label": "Health Status",
                    "options": "\nOn Track\nNeeds Attention\nAt Risk",
                    "insert_after": "weight",
                    "in_standard_filter": 1,
                },
                {
                    "fieldname": "is_confidential",
                    "fieldtype": "Check",
                    "label": "Confidential",
                    "default": "0",
                    "insert_after": "health_status",
                },
                {
                    "fieldname": "time_estimate",
                    "fieldtype": "Float",
                    "label": "Time Estimate (hours)",
                    "insert_after": "is_confidential",
                    "precision": "2",
                },
            ],
        },
        ignore_validate=True,
    )

    if not physical_column_exists("HD Ticket", "due_date"):
        import frappe

        frappe.db.sql_ddl(
            "ALTER TABLE `tabHD Ticket` ADD COLUMN `due_date` date DEFAULT NULL"
        )
    if not physical_column_exists("HD Ticket", "weight"):
        import frappe

        frappe.db.sql_ddl(
            "ALTER TABLE `tabHD Ticket` ADD COLUMN `weight` int(11) NOT NULL DEFAULT 0"
        )
    if not physical_column_exists("HD Ticket", "health_status"):
        import frappe

        frappe.db.sql_ddl(
            "ALTER TABLE `tabHD Ticket` ADD COLUMN `health_status` varchar(140) DEFAULT NULL"
        )
    if not physical_column_exists("HD Ticket", "is_confidential"):
        import frappe

        frappe.db.sql_ddl(
            "ALTER TABLE `tabHD Ticket` ADD COLUMN `is_confidential` int(1) NOT NULL DEFAULT 0"
        )
    if not physical_column_exists("HD Ticket", "time_estimate"):
        import frappe

        frappe.db.sql_ddl(
            "ALTER TABLE `tabHD Ticket` ADD COLUMN `time_estimate` decimal(18,2) NOT NULL DEFAULT 0.00"
        )

    import frappe

    frappe.db.commit()
    frappe.clear_cache(doctype="HD Ticket")
