"""Import FCSL staff from FSCL Staff List sheet into Fire Control Services Limited.

Run:
  bench --site <site> execute helpdesk.setup.import_fcsl_staff_list.execute
  bench --site <site> execute helpdesk.setup.import_fcsl_staff_list.execute --kwargs "{'dry_run': True}"
"""

from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import frappe
from frappe.utils.password import update_password

from helpdesk.tenant.login_access import sync_user_login_access
from helpdesk.tenant.membership import apply_member_role_to_user
from helpdesk.tenant.constants import FIRECONTROL_ORG_DISPLAY_NAME, FIRECONTROL_ORG_SLUG
from helpdesk.tenant.member_roles import (
    ensure_member_role,
    get_member_role_by_name,
    resolve_permission_tier,
    seed_default_member_roles,
)
from helpdesk.tenant.member_profile import seed_default_member_profile_fields
from helpdesk.tenant.organizations import (
    resolve_firecontrol_general_project,
    resolve_firecontrol_organization,
)
from helpdesk.tenant.session import set_user_default_organization
from helpdesk.tenant.user_profile_fields import apply_user_profile_fields, format_phone_display

ADMIN_PASSWORD = "admin@firecontrol"
PORTAL_PASSWORD = "firecontrol@2026"

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_REL_NS = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}
_RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

_DEFAULT_CUSTOMER_REG = {
    "organization_name": FIRECONTROL_ORG_DISPLAY_NAME,
    "slug": FIRECONTROL_ORG_SLUG,
    "company_address": "Unit O, 4 Edinburgh Street, Onehunga, Auckland 1061",
    "billing_address": "PO Box 87122, Meadowbank, Auckland",
    "organization_registration_number": "",
    "nzbn": "9429039700506",
    "gst_number": "063-237-752",
    "invoicing_contact_name": "FCSL Accounts Payable",
    "invoicing_contact_email": "AP@FIRECONTROL.CO.NZ",
    "invoicing_contact_phone": "(+64) 9 634 0994",
    "email_domains": "firecontrol.co.nz,firecontrol.com",
}


def parse_customer_reg_form(xlsx_path: str | None = None) -> dict:
    path = Path(xlsx_path) if xlsx_path else _resolve_default_xlsx()
    if path.is_file():
        try:
            return _parse_customer_reg_xlsx(path)
        except Exception as exc:
            frappe.log_error(title="FCSL customer reg parse failed", message=str(exc))
    return dict(_DEFAULT_CUSTOMER_REG)


def _parse_customer_reg_xlsx(path: Path) -> dict:
    data = dict(_DEFAULT_CUSTOMER_REG)
    with zipfile.ZipFile(path) as zf:
        strings = _read_shared_strings(zf)
        sheet_path = _resolve_sheet_path(zf, "Customer Reg Form")
        root = ET.fromstring(zf.read(sheet_path))
        for row_el in root.findall(".//m:row", _NS):
            cells: dict[str, str] = {}
            for cell in row_el.findall("m:c", _NS):
                ref = cell.attrib.get("r", "")
                col_match = re.match(r"([A-Z]+)", ref)
                if not col_match:
                    continue
                col = col_match.group(1)
                value_el = cell.find("m:v", _NS)
                if value_el is None or value_el.text is None:
                    val = ""
                elif cell.attrib.get("t") == "s":
                    val = strings[int(value_el.text)]
                else:
                    val = value_el.text
                cells[col] = val.strip()
            if not any(cells.values()):
                continue
            label_b = (cells.get("B") or "").strip()
            label_c = (cells.get("C") or "").strip()
            value_e = (cells.get("E") or "").strip()
            label = label_b or label_c
            if not label:
                continue
            lower = label.lower()
            if "name of the company" in lower and value_e:
                data["organization_name"] = value_e
            elif "company address" in lower and value_e:
                data["company_address"] = value_e
            elif "billing address" in lower and value_e:
                data["billing_address"] = value_e
            elif "organization registration" in lower and value_e:
                data["organization_registration_number"] = value_e
                nzbn_match = re.search(r"(\d{13,})", value_e.replace(" ", ""))
                if nzbn_match:
                    data["nzbn"] = nzbn_match.group(1)
            elif "gst" in lower or "service tax" in lower:
                if value_e:
                    data["gst_number"] = value_e
            elif label_c.lower().startswith("name") and value_e:
                data["invoicing_contact_name"] = value_e
            elif label_c.lower().startswith("email") and value_e:
                data["invoicing_contact_email"] = value_e
            elif "contact" in label_c.lower() and value_e:
                data["invoicing_contact_phone"] = value_e
    return data


def apply_customer_reg_to_organization(
    xlsx_path: str | None = None,
    dry_run: bool = False,
) -> str:
    """Create or update Fire Control org from Customer Reg Form sheet."""
    from helpdesk.patches.add_cc_organization_tenancy import ensure_firecontrol_organization

    reg = parse_customer_reg_form(xlsx_path)
    if dry_run:
        print("[dry-run] Customer Reg Form -> CC Organization:")
        for key, value in reg.items():
            print(f"  {key}: {value}")
        org = resolve_firecontrol_organization() or reg["organization_name"]
        print(f"  -> org target: {org}")
        return org or ""

    ensure_firecontrol_organization()
    org = resolve_firecontrol_organization()
    if not org:
        frappe.throw("Fire Control organisation could not be created.")

    seed_default_member_roles(org)
    doc = frappe.get_doc("CC Organization", org)
    for field in (
        "organization_name",
        "company_address",
        "billing_address",
        "organization_registration_number",
        "nzbn",
        "gst_number",
        "invoicing_contact_name",
        "invoicing_contact_email",
        "invoicing_contact_phone",
        "email_domains",
    ):
        value = reg.get(field)
        if value:
            doc.set(field, value)
    if reg.get("slug"):
        doc.slug = reg["slug"]
    doc.active = 1
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return org


# Embedded fallback when the workbook is not mounted in the container.
EMBEDDED_STAFF = [
    {"name": "Brett", "staff_type": "Office", "email": "brett@firecontrol.co.nz", "position": "Managing Director", "mobile": ""},
    {"name": "Sandy", "staff_type": "Office", "email": "sandy.rao@firecontrol.co.nz", "position": "General Manager", "mobile": ""},
    {"name": "James D", "staff_type": "Office", "email": "james.d@firecontrol.co.nz", "position": "Sales", "mobile": ""},
    {"name": "Vijay", "staff_type": "Office", "email": "vijay@firecontrol.co.nz", "position": "Scheduling Coordinator", "mobile": ""},
    {"name": "Sangeeta", "staff_type": "Office", "email": "sangeeta@firecontrol.co.nz", "position": "Scheduling Coordinator", "mobile": ""},
    {"name": "Rebecca", "staff_type": "office", "email": "rebecca@firecontrol.co.nz", "position": "Scheduling Coordinator", "mobile": ""},
    {"name": "Clinton", "staff_type": "Office", "email": "services2@firecontrol.co.nz", "position": "Invoicing & Service admin", "mobile": ""},
    {"name": "Michael", "staff_type": "Office", "email": "accounts@firecontrol.co.nz", "position": "Accounts", "mobile": ""},
    {"name": "Lucky", "staff_type": "Office", "email": "bwof2@firecontrol.co.nz", "position": "BWOF", "mobile": ""},
    {"name": "Tara", "staff_type": "Office", "email": "officeadmin@firecontrol.co.nz", "position": "Admin", "mobile": ""},
    {"name": "Anne", "staff_type": "Office", "email": "anne@firecontrol.co.nz", "position": "Admin", "mobile": ""},
    {"name": "Anna", "staff_type": "Office", "email": "anna@firecontrol.co.nz", "position": "Process Coordinator", "mobile": ""},
    {"name": "Abu", "staff_type": "Tech", "email": "abu@firecontrol.co.nz", "position": "Junior FA Tech", "mobile": "021 273 1038"},
    {"name": "Manav", "staff_type": "Tester", "email": "manav@firecontrol.co.nz", "position": "Tester", "mobile": "021 730 113"},
    {"name": "Fritz", "staff_type": "Tech", "email": "fritz@firecontrol.co.nz", "position": "Junior FA Tech", "mobile": "021 930 933"},
    {"name": "James", "staff_type": "Tech", "email": "james@firecontrol.co.nz", "position": "Sprinkler Tech", "mobile": "028 850 03628"},
    {"name": "Nic", "staff_type": "Tech", "email": "nic@firecontrol.co.nz", "position": "Tester/Junior FA", "mobile": "021 530 935"},
    {"name": "Yousuf", "staff_type": "Tester", "email": "yousuf@firecontrol.co.nz", "position": "Tester", "mobile": "021 730 112"},
    {"name": "Vishnel", "staff_type": "Tester", "email": "vishnel@firecontrol.co.nz", "position": "Tester", "mobile": "021 530 931"},
    {"name": "Zac", "staff_type": "Tech", "email": "zac@firecontrol.co.nz", "position": "Tester/Junior FA", "mobile": "021 2800 930"},
    {"name": "Willy", "staff_type": "Tech", "email": "willy@firecontrol.co.nz", "position": "Senior FA Tech", "mobile": "028 850 02455"},
    {"name": "Mark", "staff_type": "Tech", "email": "mark@firecontrol.co.nz", "position": "Portables Tech", "mobile": "021 930 934"},
    {"name": "Norberto", "staff_type": "Tech", "email": "norberto@firecontrol.co.nz", "position": "Senior FA Tech", "mobile": "021 288 6930"},
    {"name": "Jack", "staff_type": "Tech", "email": "jack@firecontrol.co.nz", "position": "Junior FA Tech", "mobile": "021 345 426"},
    {"name": "JB", "staff_type": "Tech", "email": "jb@firecontrol.co.nz", "position": "Senior FA Tech", "mobile": "021 530 831"},
    {"name": "Satnam", "staff_type": "Tech", "email": "satnam@firecontrol.co.nz", "position": "Senior FA Tech", "mobile": "021 249 1130"},
    {"name": "David Robb", "staff_type": "DB contractor", "email": "dbdaveg@gmail.com", "position": "Database Support", "mobile": ""},
    {"name": "Matevz Persak", "staff_type": "Ayone IT", "email": "matevz@ayone.co.nz", "position": "IT Support", "mobile": ""},
    {"name": "Ayone Helpdesk", "staff_type": "Ayone IR", "email": "helpdesk@ayone.co.nz", "position": "IT Support", "mobile": ""},
]


def execute(dry_run: bool = False, xlsx_path: str | None = None):
    org = resolve_firecontrol_organization()
    if not org:
        frappe.throw("Fire Control organisation not found. Run bench migrate first.")

    seed_default_member_profile_fields(org)
    contractor_role = ensure_member_role(org, "Contractor", "Customer", sort_order=4)
    admin_role = get_member_role_by_name(org, "Admin")
    technician_role = get_member_role_by_name(org, "Technician")
    if not admin_role or not technician_role:
        frappe.throw("Default Admin/Technician roles missing for Fire Control organisation.")

    project = resolve_firecontrol_general_project(org)
    rows = load_staff_rows(xlsx_path)
    created = []
    updated = []

    for row in rows:
        email = (row.get("email") or "").strip().lower()
        if not email or "@" not in email:
            continue
        tier, cc_role = resolve_staff_role(row.get("staff_type") or "", org, admin_role, technician_role, contractor_role)
        first_name, last_name = split_name(row.get("name") or email.split("@")[0])
        country_code, phone_number = parse_nz_mobile(row.get("mobile") or "")
        member_profile = {
            "staff_type": (row.get("staff_type") or "").strip(),
            "position": (row.get("position") or "").strip(),
        }

        if dry_run:
            print(f"[dry-run] {email} -> {tier} / {cc_role} | pwd={password_for_member_role(tier)!r} | {member_profile}")
            continue

        is_new_user = not frappe.db.exists("User", email)
        user_name = ensure_user(
            email=email,
            first_name=first_name,
            last_name=last_name,
            member_role=tier,
            phone_country_code=country_code,
            phone_number=phone_number,
        )
        set_staff_password(email, tier)
        upsert_org_member(
            org=org,
            user_name=user_name,
            email=email,
            member_role=tier,
            cc_member_role=cc_role,
            member_profile=member_profile,
            roster_phone=format_phone_display(country_code, "", phone_number),
        )
        if project:
            ensure_project_member(project, user_name, tier)
        set_user_default_organization(user_name, org)
        from helpdesk.tenant.contact import ensure_org_contact

        ensure_org_contact(user_name, email, first_name, last_name, org)
        sync_user_login_access(user_name)
        if is_new_user:
            created.append({"email": email, "role": tier, "cc_member_role": cc_role})
        else:
            updated.append(email)

    if not dry_run:
        frappe.db.commit()
        print(f"\n--- FCSL staff import ({org}) ---")
        print(f"Processed {len(rows)} rows · created {len(created)} users · updated {len(updated)} existing")
        for item in created[:5]:
            print(f"  + {item['email']} ({item['role']})")
        if len(created) > 5:
            print(f"  ... and {len(created) - 5} more new users")
        print(f"Admin password: {ADMIN_PASSWORD}")
        print(f"Technician / Contractor password: {PORTAL_PASSWORD}")
        print("--------------------------------\n")


def sync_names_and_phones(xlsx_path: str | None = None, dry_run: bool = False):
    """Update FCSL roster names and phone numbers without changing roles or passwords."""
    org = resolve_firecontrol_organization()
    if not org:
        frappe.throw("Fire Control organisation not found.")

    rows = load_staff_rows(xlsx_path)
    updated = 0
    for row in rows:
        email = (row.get("email") or "").strip().lower()
        if not email or not frappe.db.exists("User", email):
            continue
        first_name, last_name = split_name(row.get("name") or email.split("@")[0])
        country_code, phone_number = parse_nz_mobile(row.get("mobile") or "")
        roster_phone = format_phone_display(country_code, "", phone_number)
        member_profile = {
            "staff_type": (row.get("staff_type") or "").strip(),
            "position": (row.get("position") or "").strip(),
        }
        if dry_run:
            print(f"[dry-run] {email}: {first_name} {last_name} | {roster_phone or '(no phone)'}")
            continue

        user_doc = frappe.get_doc("User", email)
        user_doc.first_name = first_name or user_doc.first_name
        user_doc.last_name = last_name or user_doc.last_name
        apply_user_profile_fields(
            user_doc,
            {
                "phone_country_code": country_code,
                "phone_number": phone_number,
            },
        )
        user_doc.save(ignore_permissions=True)

        org_doc = frappe.get_doc("CC Organization", org)
        member_row = next((m for m in org_doc.members if m.user == email), None)
        if member_row:
            member_row.email = email
            member_row.phone = roster_phone
            if member_profile:
                member_row.member_profile = {k: v for k, v in member_profile.items() if v}
            org_doc.save(ignore_permissions=True)

        from helpdesk.tenant.contact import ensure_org_contact

        ensure_org_contact(email, email, first_name, last_name, org)
        updated += 1

    if not dry_run:
        frappe.db.commit()
        print(f"\n--- FCSL name/phone sync ({org}) ---")
        print(f"Updated {updated} users from {len(rows)} roster rows")
        print("--------------------------------\n")


def password_for_member_role(member_role: str) -> str:
    if member_role == "Agent":
        return ADMIN_PASSWORD
    return PORTAL_PASSWORD


def set_staff_password(user: str, member_role: str) -> None:
    user_doc = frappe.get_doc("User", user)
    user_doc.flags.ignore_password_policy = True
    update_password(user, password_for_member_role(member_role), logout_all_sessions=True)


def set_passwords(xlsx_path: str | None = None):
    """Set role-based passwords for all FCSL staff without re-importing roster data."""
    org = resolve_firecontrol_organization()
    if not org:
        frappe.throw("Fire Control organisation not found.")
    contractor_role = ensure_member_role(org, "Contractor", "Customer", sort_order=4)
    admin_role = get_member_role_by_name(org, "Admin")
    technician_role = get_member_role_by_name(org, "Technician")
    counts = {"Agent": 0, "Developer": 0, "Customer": 0}
    for row in load_staff_rows(xlsx_path):
        email = (row.get("email") or "").strip().lower()
        if not email or not frappe.db.exists("User", email):
            continue
        tier, _ = resolve_staff_role(
            row.get("staff_type") or "", org, admin_role, technician_role, contractor_role
        )
        set_staff_password(email, tier)
        counts[tier] = counts.get(tier, 0) + 1
    frappe.db.commit()
    print(f"\n--- FCSL staff passwords ({org}) ---")
    print(f"Admins ({ADMIN_PASSWORD}): {counts.get('Agent', 0)}")
    print(f"Technicians ({PORTAL_PASSWORD}): {counts.get('Developer', 0)}")
    print(f"Contractors ({PORTAL_PASSWORD}): {counts.get('Customer', 0)}")
    print("--------------------------------\n")


def load_staff_rows(xlsx_path: str | None = None) -> list[dict]:
    path = Path(xlsx_path) if xlsx_path else _resolve_default_xlsx()
    if path.is_file():
        try:
            return parse_xlsx_staff(path)
        except Exception as exc:
            frappe.log_error(title="FCSL import xlsx parse failed", message=str(exc))
    return list(EMBEDDED_STAFF)


def _resolve_default_xlsx() -> Path:
    base = Path(__file__).resolve()
    for candidate in (
        base.parents[2] / "FCSL Staff list.xlsx",
        base.parents[3] / "FCSL Staff list.xlsx",
        Path("/workspace/FCSL Staff list.xlsx"),
        Path("/mnt/cc-tickets-src/FCSL Staff list.xlsx"),
    ):
        if candidate.is_file():
            return candidate
    return base.parents[3] / "FCSL Staff list.xlsx"


def parse_xlsx_staff(path: Path) -> list[dict]:
    with zipfile.ZipFile(path) as zf:
        strings = _read_shared_strings(zf)
        sheet_path = _resolve_sheet_path(zf, "FSCL Staff List")
        root = ET.fromstring(zf.read(sheet_path))
        rows: list[dict] = []
        for row_el in root.findall(".//m:row", _NS):
            cells: dict[str, str] = {}
            for cell in row_el.findall("m:c", _NS):
                ref = cell.attrib.get("r", "")
                col_match = re.match(r"([A-Z]+)", ref)
                if not col_match:
                    continue
                col = col_match.group(1)
                value_el = cell.find("m:v", _NS)
                if value_el is None or value_el.text is None:
                    val = ""
                elif cell.attrib.get("t") == "s":
                    val = strings[int(value_el.text)]
                else:
                    val = value_el.text
                cells[col] = val.strip()
            if not any(cells.values()):
                continue
            name = cells.get("A", "")
            if name in ("Staff Name", "Testers/Technicians", "Contractors"):
                continue
            email = cells.get("C", "")
            if not email or "@" not in email:
                continue
            rows.append(
                {
                    "name": name.strip(),
                    "staff_type": (cells.get("B", "") or "").strip(),
                    "email": email.strip().lower(),
                    "position": (cells.get("F", "") or "").strip(),
                    "mobile": (cells.get("G", "") or cells.get("H", "") or "").strip(),
                }
            )
        return rows


def _read_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    strings: list[str] = []
    for si in root.findall(".//m:si", _NS):
        parts = [t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")]
        strings.append("".join(parts))
    return strings


def _resolve_sheet_path(zf: zipfile.ZipFile, sheet_name: str) -> str:
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels.findall("r:Relationship", _REL_NS)}
    target = None
    for sheet in workbook.findall(".//m:sheets/m:sheet", _NS):
        if sheet.attrib.get("name") == sheet_name:
            rid = sheet.attrib.get(_RID)
            target = rel_map.get(rid or "")
            break
    if not target:
        target = rel_map[next(iter(rel_map))]
    return "xl/" + target.lstrip("/")


def split_name(full: str) -> tuple[str, str]:
    text = (full or "").strip()
    if not text:
        return "", ""
    parts = text.split(None, 1)
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[1]


def parse_nz_mobile(raw: str) -> tuple[str, str]:
    digits = re.sub(r"\D+", "", raw or "")
    if not digits:
        return "", ""
    if digits.startswith("64"):
        national = digits[2:]
    elif digits.startswith("0"):
        national = digits[1:]
    else:
        national = digits
    return "+64", national


def resolve_staff_role(
    staff_type: str,
    org: str,
    admin_role: str,
    technician_role: str,
    contractor_role: str,
) -> tuple[str, str]:
    normalized = (staff_type or "").strip().lower()
    if normalized in {"office"} or normalized.startswith("office"):
        return "Agent", admin_role
    if normalized in {"tech", "tester"} or normalized.startswith("tech") or normalized.startswith("tester"):
        return "Developer", technician_role
    return "Customer", contractor_role


def ensure_user(
    *,
    email: str,
    first_name: str,
    last_name: str,
    member_role: str,
    phone_country_code: str,
    phone_number: str,
) -> str:
    portal_roles = frozenset({"Customer", "Developer"})
    user_type = "Website User" if member_role in portal_roles else "System User"
    display_name = f"{first_name} {last_name}".strip() or first_name or email

    if frappe.db.exists("User", email):
        user_doc = frappe.get_doc("User", email)
        user_doc.first_name = first_name or user_doc.first_name
        user_doc.last_name = last_name or user_doc.last_name
        user_doc.enabled = 1
        if user_doc.user_type != user_type:
            user_doc.user_type = user_type
    else:
        user_doc = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "send_welcome_email": 0,
                "user_type": user_type,
            }
        )
    apply_user_profile_fields(
        user_doc,
        {
            "phone_country_code": phone_country_code,
            "phone_number": phone_number,
            "gender": "",
        },
    )
    user_doc.flags.ignore_password_policy = True
    user_doc.save(ignore_permissions=True)
    apply_member_role_to_user(email, member_role, agent_name=display_name)
    return email


def upsert_org_member(
    *,
    org: str,
    user_name: str,
    email: str,
    member_role: str,
    cc_member_role: str,
    member_profile: dict,
    roster_phone: str,
) -> None:
    org_doc = frappe.get_doc("CC Organization", org)
    row = next((m for m in org_doc.members if m.user == user_name), None)
    tier = resolve_permission_tier(member_role, cc_member_role)
    payload = {k: v for k, v in member_profile.items() if v}
    if row:
        row.member_role = tier
        row.cc_member_role = cc_member_role
        row.active = 1
        row.email = email
        row.phone = roster_phone
        if payload:
            row.member_profile = payload
    else:
        org_doc.append(
            "members",
            {
                "user": user_name,
                "email": email,
                "phone": roster_phone,
                "cc_member_role": cc_member_role,
                "member_role": tier,
                "member_profile": payload,
                "active": 1,
            },
        )
    org_doc.save(ignore_permissions=True)


def ensure_project_member(project: str, user: str, member_role: str) -> None:
    doc = frappe.get_doc("CC Project", project)
    for row in doc.members:
        if row.user == user:
            row.active = 1
            doc.save(ignore_permissions=True)
            return
    doc.append(
        "members",
        {
            "user": user,
            "email": frappe.db.get_value("User", user, "email"),
            "member_role": member_role,
            "active": 1,
        },
    )
    doc.save(ignore_permissions=True)
