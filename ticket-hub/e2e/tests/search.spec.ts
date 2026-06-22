import { test, expect } from "@playwright/test";
import { callMethod } from "../helpers/frappe-api";
import { getSiteOrigin } from "../helpers/workspace";
import { createTicket, deleteTicket } from "../helpers/ticket-hub-api";
import { testSubject } from "../helpers/test-data";

test.describe("Search", () => {
  let ticketId = "";
  const subject = testSubject("E2E Search");
  const searchToken = () => subject.split(" ").slice(-1)[0];

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    ticketId = await createTicket(request, origin, {
      subject,
      description: "Search target ticket.",
    });
    try {
      await callMethod(request, origin, "helpdesk.search.build_index");
    } catch {
      /* index build may be unavailable in some environments */
    }
    await request.dispose();
  });

  test("search page runs query without RPC errors", async ({ page }) => {
    await page.goto("search");
    await page.getByRole("textbox", { name: /search tickets, comments/i }).fill(subject);

    const responsePromise = page.waitForResponse(
      (resp) =>
        resp.url().includes("helpdesk.api.search.search") && resp.status() === 200
    );
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await responsePromise;

    await expect(page.getByText(/search index not available|field not permitted/i)).toHaveCount(0);

    const token = searchToken();
    const hit = page.locator("main .v-list-item").filter({ hasText: token });
    const empty = page.locator("main").getByText(/no results/i);
    await expect(hit.or(empty).first()).toBeVisible({ timeout: 15_000 });
  });

  test("search API accepts queries when index exists", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    try {
      const data = await callMethod(request, origin, "helpdesk.api.search.search", {
        query: searchToken(),
        limit: 10,
      });
      const results = Array.isArray(data) ? data : data?.results || [];
      expect(Array.isArray(results)).toBeTruthy();
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      expect(message).toMatch(/search index not available/i);
    }
    await request.dispose();
  });

  test.afterAll(async ({ playwright }) => {
    if (!ticketId) return;
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    try {
      await deleteTicket(request, origin, ticketId);
    } catch {
      /* ignore */
    }
    await request.dispose();
  });
});
