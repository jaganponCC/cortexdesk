import { test, expect } from "@playwright/test";

test.describe("Tickets flow", () => {
  test("ticket list page loads", async ({ page }) => {
    await page.goto("");
    await expect(page.getByText(/tickets/i).first()).toBeVisible();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });

  test("create ticket form opens", async ({ page }) => {
    await page.goto("tickets/new");
    await expect(page.getByLabel(/subject/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /create|submit|broadcast/i })).toBeVisible();
  });

  test("dashboard loads charts area", async ({ page }) => {
    await page.goto("dashboard");
    await expect(page.getByText(/dashboard/i).first()).toBeVisible();
  });
});
