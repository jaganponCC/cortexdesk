import type { APIRequestContext } from "@playwright/test";
import { callMethod } from "./frappe-api";

export async function rebuildKbSearchIndex(
  request: APIRequestContext,
  origin: string
): Promise<void> {
  await callMethod(request, origin, "helpdesk.api.knowledge_base.rebuild_kb_search_index");
}

export async function waitForArticleSearch(
  request: APIRequestContext,
  origin: string,
  query: string,
  timeoutMs = 60_000
): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const results = await callMethod<unknown[]>(request, origin, "helpdesk.api.article.search", {
      query,
    });
    if (Array.isArray(results) && results.length > 0) {
      return;
    }
    await new Promise((resolve) => setTimeout(resolve, 1500));
  }
  throw new Error(`Search index did not return results for: ${query}`);
}
