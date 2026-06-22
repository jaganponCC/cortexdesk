"""Shared User profile serialization for TicketFlow profile and member admin views."""

from __future__ import annotations

import json
import re

import frappe

GENDER_OPTIONS = ("Male", "Female", "Non-binary", "Prefer not to say", "Other")

_PROFILE_FIELDS = (
    "name",
    "email",
    "first_name",
    "last_name",
    "language",
    "mobile_no",
    "phone",
    "user_image",
    "cc_phone_country_code",
    "cc_phone_extension",
    "cc_languages",
    "cc_gender",
)


def _column_exists(fieldname: str) -> bool:
    return frappe.db.has_column("User", fieldname)


def parse_languages(raw) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    text = (raw or "").strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(x).strip() for x in parsed if str(x).strip()]
        except (TypeError, ValueError):
            pass
    if "," in text:
        return [part.strip() for part in text.split(",") if part.strip()]
    return [text]


def serialize_languages(raw) -> list[str]:
    return parse_languages(raw)


def normalize_phone_digits(value: str | None) -> str:
    return re.sub(r"\D+", "", value or "")


def format_national_phone(number: str | None) -> str:
    digits = normalize_phone_digits(number)
    if not digits:
        return ""
    if len(digits) <= 3:
        return digits
    if len(digits) <= 6:
        return f"{digits[:3]} {digits[3:]}"
    if len(digits) <= 10:
        return f"{digits[:3]} {digits[3:6]} {digits[6:]}"
    return f"{digits[:3]} {digits[3:6]} {digits[6:10]} {digits[10:]}"


def format_phone_display(
    country_code: str | None,
    extension: str | None,
    number: str | None,
) -> str:
    code = (country_code or "").strip()
    ext = (extension or "").strip()
    national = format_national_phone(number)
    if not code and not national:
        return ""
    parts: list[str] = []
    if code:
        parts.append(code if code.startswith("+") else f"+{code.lstrip('+')}")
    if ext:
        parts.append(f"ext. {ext}")
    if national:
        parts.append(national)
    return " ".join(parts)


def user_profile_dict(user: str, *, include_private: bool = True) -> dict:
    fields = [f for f in _PROFILE_FIELDS if f != "phone" or include_private]
    if not include_private:
        fields = [f for f in fields if f not in ("email",)]
    fields = [f for f in fields if _column_exists(f)]
    data = frappe.db.get_value("User", user, fields, as_dict=True) or {}
    languages = serialize_languages(data.get("cc_languages")) if _column_exists("cc_languages") else []
    if not languages and data.get("language"):
        languages = [data["language"]]

    phone_number = (data.get("mobile_no") or data.get("phone") or "").strip()
    country_code = (data.get("cc_phone_country_code") or "").strip() if _column_exists("cc_phone_country_code") else ""
    extension = (data.get("cc_phone_extension") or "").strip() if _column_exists("cc_phone_extension") else ""
    gender = (data.get("cc_gender") or "").strip() if _column_exists("cc_gender") else ""

    full_name = " ".join(
        part for part in [(data.get("first_name") or "").strip(), (data.get("last_name") or "").strip()] if part
    )

    return {
        "user": data.get("name") or user,
        "email": data.get("email") or user,
        "first_name": data.get("first_name") or "",
        "last_name": data.get("last_name") or "",
        "full_name": full_name or user,
        "language": data.get("language") or "",
        "languages": languages,
        "gender": gender,
        "phone_country_code": country_code,
        "phone_extension": extension,
        "phone_number": phone_number,
        "phone": format_phone_display(country_code, extension, phone_number),
        "user_image": data.get("user_image") or "",
    }


def apply_user_profile_fields(doc, data: dict) -> None:
    if "first_name" in data and data["first_name"] is not None:
        doc.first_name = (data["first_name"] or "").strip()
    if "last_name" in data and data["last_name"] is not None:
        doc.last_name = (data["last_name"] or "").strip()
    if "user_image" in data and data["user_image"] is not None:
        doc.user_image = (data["user_image"] or "").strip()

    if "languages" in data and data["languages"] is not None and _column_exists("cc_languages"):
        langs = parse_languages(data["languages"])
        doc.cc_languages = json.dumps(langs) if langs else ""
        if langs and doc.meta.get_field("language"):
            doc.language = langs[0]
    elif "language" in data and data["language"] is not None and doc.meta.get_field("language"):
        doc.language = data["language"] or ""

    if "gender" in data and data["gender"] is not None and _column_exists("cc_gender"):
        gender = (data["gender"] or "").strip()
        if gender and gender not in GENDER_OPTIONS:
            frappe.throw(f"Invalid gender value: {gender}")
        doc.cc_gender = gender

    if _column_exists("cc_phone_country_code") and "phone_country_code" in data:
        doc.cc_phone_country_code = (data.get("phone_country_code") or "").strip()
    if _column_exists("cc_phone_extension") and "phone_extension" in data:
        doc.cc_phone_extension = (data.get("phone_extension") or "").strip()

    if "phone_number" in data and data["phone_number"] is not None:
        number = (data["phone_number"] or "").strip()
        if doc.meta.get_field("mobile_no"):
            doc.mobile_no = number
        elif doc.meta.get_field("phone"):
            doc.phone = number
    elif "phone" in data and data["phone"] is not None:
        number = (data["phone"] or "").strip()
        if doc.meta.get_field("mobile_no"):
            doc.mobile_no = number
        elif doc.meta.get_field("phone"):
            doc.phone = number


def list_language_options() -> list[dict]:
    rows = frappe.get_all(
        "Language",
        filters={"enabled": 1},
        fields=["name", "language_name"],
        order_by="language_name asc",
        limit_page_length=0,
    )
    if not rows:
        return [
            {"value": "en", "label": "English"},
            {"value": "mi", "label": "Māori"},
        ]
    return [{"value": row.name, "label": row.language_name or row.name} for row in rows]
