"""Smoke-test knowledge-base article search."""

import frappe

from helpdesk.api.article import search as article_search
from helpdesk.search import HelpdeskSearch


def execute(query: str = "ticket"):
    hs = HelpdeskSearch()
    print(f"index_exists: {hs.index_exists()}")
    frappe.set_user("test@cortexcraft.ai")
    try:
        results = article_search(query)
        print(f"results for {query!r}: {len(results)} groups")
        for group in results:
            print(f"  {group.get('title')}: {len(group.get('items', []))} items")
    finally:
        frappe.set_user("Administrator")
