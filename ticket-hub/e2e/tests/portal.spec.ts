import { test, expect } from "@playwright/test";

test.describe("Customer portal", () => {
  test("loads native ticket list", async ({ page }) => {
    await page.goto("portal/tickets");
    await expect(page.getByRole("heading", { name: /my support tickets/i })).toBeVisible();
  });

  test("loads native new ticket form", async ({ page }) => {
    await page.goto("portal/tickets/new");
    await expect(page.getByText("New ticket")).toBeVisible();
  });

  test("loads native portal knowledge base", async ({ page }) => {
    await page.goto("portal/kb");
    await expect(page.getByRole("tab", { name: /knowledge base/i })).toBeVisible();
    await expect(page.locator(".helpdesk-embed")).toHaveCount(0);
  });
});
