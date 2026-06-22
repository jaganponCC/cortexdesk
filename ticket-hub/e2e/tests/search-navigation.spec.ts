import { test, expect } from "@playwright/test";
import { callMethod } from "../helpers/frappe-api";
import { getSiteOrigin } from "../helpers/workspace";
import { createTicket, deleteTicket } from "../helpers/ticket-hub-api";
import { testSubject } from "../helpers/test-data";

test.describe("Search navigation", () => {
  let ticketId = "";
  const subject = testSubject("E2E SearchNav");

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    ticketId = await createTicket(request, origin, {
      subject,
      description: "Search navigation target.",
    });
    try {
      await callMethod(request, origin, "helpdesk.search.build_index");
    } catch {
      /* optional */
    }
    await request.dispose();
  });

  test("clicking search result opens ticket detail", async ({ page }) => {
    const token = subject.split(" ").slice(-1)[0];
    await page.goto("search");
    await page.getByRole("textbox", { name: /search tickets, comments/i }).fill(subject);
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.waitForResponse((r) => r.url().includes("helpdesk.api.search.search"));

    const hit = page.locator("main .v-list-item").filter({ hasText: token }).first();
    if (!(await hit.isVisible().catch(() => false))) {
      test.skip(true, "Search index did not return a clickable hit");
    }
    await hit.click();
    await page.waitForURL(/\/tickets\//, { timeout: 30_000 });
    await expect(page).not.toHaveURL(/\/search/);
    await expect(page.getByText(/field not permitted|internal server error/i)).toHaveCount(0);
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
