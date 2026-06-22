import { test, expect } from "@playwright/test";

test.describe("Phase 2 P0 — saved views & filters", () => {
  test("ticket list shows saved view and filter controls", async ({ page }) => {
    await page.goto("");
    await expect(page.getByLabel(/saved view/i)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("button", { name: /^filters$/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /save view/i })).toBeVisible();
  });

  test("advanced filter dialog opens", async ({ page }) => {
    await page.goto("");
    await page.getByRole("button", { name: /^filters$/i }).click();
    await expect(page.getByText(/advanced filters/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /apply filters/i })).toBeVisible();
  });
});
