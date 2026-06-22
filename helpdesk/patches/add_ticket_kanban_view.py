import frappe

from helpdesk.setup.default_views import default_views


def execute():
    for view in default_views:
        if view.get("name") != "STD-VIEW-KANBAN":
            continue
        if frappe.db.exists("HD View", view["name"]):
            doc = frappe.get_doc("HD View", view["name"])
            doc.update(
                {
                    "type": view["type"],
                    "group_by_field": view["group_by_field"],
                    "rows": view["rows"],
                    "filters": view["filters"],
                    "label": view["label"],
                    "icon": view["icon"],
                    "route_name": view["route_name"],
                    "order_by": view["order_by"],
                }
            )
            doc.save(ignore_permissions=True)
            return
        doc = frappe.get_doc(view)
        doc.flags.name_set = True
        doc.insert(ignore_permissions=True)
        return
