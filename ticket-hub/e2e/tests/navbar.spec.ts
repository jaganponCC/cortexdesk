import { test, expect } from "@playwright/test";

test.describe("Navbar layout", () => {
  test("workspace chip shows active organisation", async ({ page }) => {
    await page.goto("");
    await expect(page.getByLabel(/workspace:/i)).toBeVisible();
  });

  test("notifications and user appear in toolbar", async ({ page }) => {
    await page.goto("");
    await expect(page.getByRole("button", { name: /notifications/i })).toBeVisible();
    await expect(page.getByLabel(/signed in as/i)).toBeVisible();
  });
});
