"""CC Organization registration / billing profile fields."""

ORG_PROFILE_FIELDS = (
    "name",
    "organization_name",
    "slug",
    "email_domains",
    "company_address",
    "billing_address",
    "organization_registration_number",
    "nzbn",
    "gst_number",
    "invoicing_contact_name",
    "invoicing_contact_email",
    "invoicing_contact_phone",
)

ORG_PROFILE_WRITABLE_FIELDS = (
    "organization_name",
    "slug",
    "logo",
    "company_address",
    "billing_address",
    "organization_registration_number",
    "nzbn",
    "gst_number",
    "invoicing_contact_name",
    "invoicing_contact_email",
    "invoicing_contact_phone",
)


def org_profile_dict(doc) -> dict:
    data = {field: doc.get(field) for field in ORG_PROFILE_WRITABLE_FIELDS}
    data["name"] = doc.name
    return data


def apply_org_profile(doc, data: dict) -> None:
    for field in ORG_PROFILE_WRITABLE_FIELDS:
        if field in data and data[field] is not None:
            doc.set(field, data[field])
