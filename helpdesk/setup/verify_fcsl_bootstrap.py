"""Quick verification after FCSL bootstrap."""

from __future__ import annotations

import frappe


def execute():
    org_name = frappe.db.get_value("CC Organization", {"slug": "firecontrol"}, "name")
    if not org_name:
        print("FAIL: firecontrol org missing")
        return
    org = frappe.get_doc("CC Organization", org_name)
    print(f"org: {org.organization_name} (slug={org.slug})")
    print(f"  nzbn={org.nzbn} gst={org.gst_number}")
    print(f"  invoice={org.invoicing_contact_email}")
    print(f"  members={len(org.members)}")
    counts: dict[str, int] = {}
    for m in org.members:
        key = f"{m.cc_member_role}/{m.member_role}"
        counts[key] = counts.get(key, 0) + 1
    for key, n in sorted(counts.items()):
        print(f"  {key}: {n}")
    demo = frappe.get_all("User", filters={"email": ["like", "%@firecontrol.com%"]}, pluck="email")
    print(f"demo @firecontrol.com users: {demo or 'none'}")
    fields = frappe.get_all(
        "CC Member Profile Field",
        filters={"cc_organization": org_name},
        fields=["fieldname", "label"],
        order_by="idx asc",
    )
    print(f"profile fields: {[f['fieldname'] for f in fields]}")
    from helpdesk.tenant.user_profile_fields import user_profile_dict

    sample = "abu@firecontrol.co.nz"
    if frappe.db.exists("User", sample):
        profile = user_profile_dict(sample)
        print(f"sample {sample}: {profile.get('full_name')} | {profile.get('phone')}")
