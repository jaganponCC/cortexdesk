import { test, expect } from "@playwright/test";

test.describe("Archive", () => {
  test("archive page loads for administrator", async ({ page }) => {
    await page.goto("archive");
    await expect(page.getByRole("heading", { name: /^archive$/i })).toBeVisible({
      timeout: 15_000,
    });
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });

  test("workspace page no longer shows tenancy server-side note", async ({ page }) => {
    await page.goto("workspace");
    await expect(page.getByText(/tenancy filters apply server-side/i)).toHaveCount(0);
  });
});

test.describe("Saved views", () => {
  test("save view dialog explains what is saved", async ({ page }) => {
    await page.goto("/");
    await page.getByLabel(/more actions/i).click();
    await page.getByRole("menuitem", { name: /save current view/i }).click();
    await expect(page.getByText(/saves the view name, filter rules/i)).toBeVisible();
  });
});
