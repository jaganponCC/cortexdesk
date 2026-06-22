from __future__ import annotations

import frappe


def physical_column_exists(doctype: str, fieldname: str) -> bool:
    """True when MariaDB has the column (Custom Field metadata alone is not enough)."""
    table = f"tab{doctype}"
    return bool(
        frappe.db.sql(
            """
            SELECT 1
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
                AND TABLE_NAME = %s
                AND COLUMN_NAME = %s
            LIMIT 1
            """,
            (table, fieldname),
        )
    )


def ensure_link_column(doctype: str, fieldname: str) -> None:
    if physical_column_exists(doctype, fieldname):
        return
    frappe.db.sql_ddl(
        f"ALTER TABLE `tab{doctype}` ADD COLUMN `{fieldname}` varchar(140) DEFAULT NULL"
    )


def ensure_long_text_column(doctype: str, fieldname: str) -> None:
    if physical_column_exists(doctype, fieldname):
        return
    frappe.db.sql_ddl(
        f"ALTER TABLE `tab{doctype}` ADD COLUMN `{fieldname}` longtext"
    )
