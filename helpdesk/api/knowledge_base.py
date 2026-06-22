import frappe
from bs4 import BeautifulSoup
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import get_user_info_for_avatar

from helpdesk.utils import agent_only, is_agent


@frappe.whitelist(allow_guest=True)
def get_article(name: str):
    article = frappe.get_doc("HD Article", name).as_dict()

    if not is_agent() and article["status"] != "Published":
        frappe.throw(_("Access denied"), frappe.PermissionError)

    author = get_user_info_for_avatar(article["author"])
    feedback = (
        frappe.db.get_value(
            "HD Article Feedback",
            {"article": name, "user": frappe.session.user},
            "feedback",
        )
        or 0
    )

    return {
        "name": article.name,
        "title": article.title,
        "content": article.content,
        "author": author,
        "creation": article.creation,
        "status": article.status,
        "published_on": article.published_on,
        "modified": article.modified,
        "category_name": frappe.db.get_value(
            "HD Article Category", article.category, "category_name"
        ),
        "category_id": article.category,
        "feedback": int(feedback),
    }


def _category_article_count(category: str | None) -> int:
    if not category:
        return 0
    return frappe.db.count("HD Article", {"category": category})


def _category_display_name(category: str | None) -> str | None:
    if not category:
        return None
    return frappe.db.get_value("HD Article Category", category, "category_name")


@frappe.whitelist()
@agent_only
def delete_articles(articles: list[str] | str):
    articles = frappe.parse_json(articles) if isinstance(articles, str) else (articles or [])
    if not articles:
        frappe.throw(_("No articles selected"), frappe.ValidationError)

    deleted_categories: list[str] = []

    for name in articles:
        article = frappe.get_doc("HD Article", name)
        frappe.has_permission("HD Article", "delete", doc=article, throw=True)

        category_id = article.category
        is_last_in_category = bool(category_id) and _category_article_count(category_id) == 1

        if is_last_in_category and _category_display_name(category_id) == "General":
            frappe.throw(
                _("Cannot delete the last article in the General category."),
                frappe.ValidationError,
            )

        frappe.flags.allow_last_kb_article_delete = True
        try:
            frappe.delete_doc("HD Article", name)
        finally:
            frappe.flags.allow_last_kb_article_delete = False

        if (
            is_last_in_category
            and category_id
            and _category_display_name(category_id) != "General"
            and frappe.db.exists("HD Article Category", category_id)
        ):
            frappe.delete_doc("HD Article Category", category_id)
            deleted_categories.append(category_id)

    return {"ok": True, "deleted_categories": deleted_categories}


@frappe.whitelist()
@agent_only
def delete_category(category: str):
    if not category or not frappe.db.exists("HD Article Category", category):
        frappe.throw(_("Category not found"), frappe.ValidationError)

    doc = frappe.get_doc("HD Article Category", category)
    frappe.has_permission("HD Article Category", "delete", doc=doc, throw=True)

    if doc.category_name == "General":
        frappe.throw(_("General category can't be deleted"), frappe.ValidationError)

    frappe.delete_doc("HD Article Category", category)
    return {"ok": True}


@frappe.whitelist()
@agent_only
def suggest_articles_for_ticket(ticket: str, limit: int = 5):
    """Return published KB articles matching ticket subject keywords."""
    if not frappe.db.exists("HD Ticket", ticket):
        frappe.throw(_("Ticket not found"), frappe.DoesNotExistError)
    frappe.has_permission("HD Ticket", "read", ticket, throw=True)

    subject = frappe.db.get_value("HD Ticket", ticket, "subject") or ""
    words = [w.strip() for w in subject.split() if len(w.strip()) > 2][:4]
    if not words:
        return []

    or_filters = []
    for word in words:
        or_filters.append(["title", "like", f"%{word}%"])

    rows = frappe.get_all(
        "HD Article",
        filters={"status": "Published"},
        or_filters=or_filters,
        fields=["name", "title", "category", "modified"],
        order_by="modified desc",
        limit=min(int(limit or 5), 10),
    )
    for row in rows:
        row["category_name"] = frappe.db.get_value(
            "HD Article Category", row.get("category"), "category_name"
        )
    return rows


@frappe.whitelist()
def create_category(title: str):
    if title.strip().lower() == "general":
        frappe.throw(
            _(
                "General is a reserved category name. Please use a different name to proceed."
            )
        )
    category = frappe.new_doc("HD Article Category", category_name=title).insert()
    article = frappe.new_doc(
        "HD Article", title="New Article", category=category.name
    ).insert()
    return {"article": article.name, "category": category.name}


@frappe.whitelist()
def move_to_category(category: str, articles: list[str]):
    frappe.has_permission("HD Article", "write", throw=True)

    for article in articles:
        try:
            article_category = frappe.db.get_value("HD Article", article, "category")
            category_existing_articles = frappe.db.count(
                "HD Article", {"category": article_category}
            )
            if category_existing_articles == 1:
                frappe.throw(_("Category must have atleast one article"))
                return
            else:
                frappe.db.set_value(
                    "HD Article", article, "category", category, update_modified=False
                )
        except Exception as e:
            frappe.db.rollback()
            frappe.throw(_("Error moving article to category"))


@frappe.whitelist()
def get_categories():
    categories = frappe.get_all(
        "HD Article Category",
        fields=["name", "category_name", "modified"],
    )
    agent = is_agent()
    for c in categories:
        filters: dict = {"category": c.name}
        if not agent:
            filters["status"] = "Published"
        c["article_count"] = frappe.db.count("HD Article", filters=filters)

    categories.sort(key=lambda c: c["article_count"], reverse=True)
    if not agent:
        categories = [c for c in categories if c["article_count"] > 0]
    return categories


@frappe.whitelist()
def get_category_articles(category: str):
    filters: dict = {"category": category}
    if not is_agent():
        filters["status"] = "Published"

    articles = frappe.get_all(
        "HD Article",
        filters=filters,
        fields=["name", "title", "published_on", "modified", "author", "content", "status"],
        order_by="modified desc",
    )
    for article in articles:
        article["author"] = get_user_info_for_avatar(article["author"])
        soup = BeautifulSoup(article["content"] or "", "html.parser")
        article["content"] = str(soup.text)[:100]

    return articles


@frappe.whitelist()
@agent_only
def create_article(category: str, title: str = "New Article"):
    if not category or not frappe.db.exists("HD Article Category", category):
        frappe.throw(_("Category is required"), frappe.ValidationError)
    article = frappe.new_doc(
        "HD Article",
        title=(title or "New Article").strip() or "New Article",
        category=category,
        status="Draft",
    ).insert()
    return {"name": article.name, "category": category}


@frappe.whitelist()
@agent_only
def save_article(name: str, doc: dict | str):
    data = frappe.parse_json(doc) if isinstance(doc, str) else (doc or {})
    article = frappe.get_doc("HD Article", name)
    frappe.has_permission("HD Article", "write", doc=article, throw=True)

    if "title" in data:
        title = (data.get("title") or "").strip()
        if not title:
            frappe.throw(_("Title is required"), frappe.ValidationError)
        article.title = title

    if "content" in data:
        article.content = data.get("content") or ""

    if "status" in data:
        status = data.get("status")
        if status not in ("Draft", "Published", "Archived"):
            frappe.throw(_("Invalid status"), frappe.ValidationError)
        article.status = status

    article.save()
    return article.as_dict()


@frappe.whitelist()
def merge_category(source: str, target: str):
    frappe.has_permission("HD Article Category", "delete", throw=True)

    if source == target:
        frappe.throw(_("Source and target category cannot be same"))
    general_category = get_general_category()
    if source == general_category:
        frappe.throw(_("Cannot merge General category"))
    source_articles = frappe.get_all(
        "HD Article",
        filters={"category": source},
        pluck="name",
    )
    for article in source_articles:
        frappe.db.set_value(
            "HD Article", article, "category", target, update_modified=False
        )

    frappe.delete_doc("HD Article Category", source)


@frappe.whitelist()
def get_general_category():
    return frappe.db.get_value(
        "HD Article Category", {"category_name": "General"}, "name"
    )


@frappe.whitelist()
def get_category_title(category: str):
    return frappe.db.get_value("HD Article Category", category, "category_name")


@frappe.whitelist()
def get_recent_articles(limit: int = 8):
    """Recently updated articles for KB home (GitLab-style landing)."""
    filters: dict = {}
    if not is_agent():
        filters["status"] = "Published"

    rows = frappe.get_all(
        "HD Article",
        filters=filters,
        fields=["name", "title", "modified", "category", "status"],
        order_by="modified desc",
        limit=min(int(limit or 8), 20),
    )
    for row in rows:
        row["category_id"] = row.get("category")
        row["category_name"] = _category_display_name(row.get("category"))
    return rows


def _version_summary(version_name: str) -> dict:
    version = frappe.get_doc("Version", version_name)
    data = frappe.parse_json(version.data) if version.data else {}
    fields: dict[str, object] = {}
    for row in data.get("changed") or []:
        if isinstance(row, (list, tuple)) and len(row) >= 3:
            fields[row[0]] = row[2]
    return {
        "name": version.name,
        "creation": version.creation,
        "owner": version.owner,
        "changed_fields": list(fields.keys()),
        "title": fields.get("title"),
        "status": fields.get("status"),
    }


@frappe.whitelist()
@agent_only
def get_article_versions(name: str, limit: int = 20):
    article = frappe.get_doc("HD Article", name)
    frappe.has_permission("HD Article", "read", doc=article, throw=True)
    version_names = frappe.get_all(
        "Version",
        filters={"ref_doctype": "HD Article", "docname": name},
        pluck="name",
        order_by="creation desc",
        limit=min(int(limit or 20), 50),
    )
    return [_version_summary(v) for v in version_names]


@frappe.whitelist()
@agent_only
def get_article_version(name: str, version: str):
    article = frappe.get_doc("HD Article", name)
    frappe.has_permission("HD Article", "read", doc=article, throw=True)
    if not frappe.db.exists(
        "Version", {"name": version, "ref_doctype": "HD Article", "docname": name}
    ):
        frappe.throw(_("Version not found"), frappe.DoesNotExistError)
    version_doc = frappe.get_doc("Version", version)
    data = frappe.parse_json(version_doc.data) if version_doc.data else {}
    changed: dict[str, dict] = {}
    for row in data.get("changed") or []:
        if isinstance(row, (list, tuple)) and len(row) >= 3:
            changed[row[0]] = {"old": row[1], "new": row[2]}
    return {
        "name": version_doc.name,
        "creation": version_doc.creation,
        "owner": version_doc.owner,
        "changed": changed,
    }


@frappe.whitelist()
@rate_limit(key="article", seconds=60 * 60)
def increment_views(article: str):
    views = frappe.db.get_value("HD Article", article, "views") or 0
    views += 1
    frappe.db.set_value("HD Article", article, "views", views, update_modified=False)


@frappe.whitelist()
@agent_only
def rebuild_kb_search_index():
    """Rebuild Redis article search index (developer_mode only — local/E2E)."""
    from frappe.utils import cint

    if not cint(frappe.conf.developer_mode):
        frappe.throw(_("Not available"), frappe.PermissionError)
    from helpdesk.search import build_index

    build_index()
    return {"ok": True}
