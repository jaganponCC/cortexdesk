import frappe


def create_helpdesk_folder():
    if frappe.db.exists(
        "File", {"file_name": "Helpdesk", "is_folder": 1, "folder": "Home"}
    ):
        return
    f = frappe.new_doc("File")
    f.file_name = "Helpdesk"
    f.is_folder = 1
    f.folder = "Home"
    f.insert(ignore_permissions=True)
