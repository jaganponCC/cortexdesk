import { test, expect } from "@playwright/test";

test.describe("Dashboard", () => {
  test("dashboard charts and period controls render", async ({ page }) => {
    await page.goto("dashboard");
    await expect(page.getByText(/dashboard/i).first()).toBeVisible();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
    const metric = page.locator(".text-h5.font-weight-bold").first();
    await expect(metric).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText(/last 7 days|last 30 days/i).first()).toBeVisible();
  });
});
