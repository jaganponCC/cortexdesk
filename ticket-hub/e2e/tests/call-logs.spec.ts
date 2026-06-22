import { test, expect } from "@playwright/test";

test.describe("Call logs", () => {
  test("call logs page loads", async ({ page }) => {
    await page.goto("call-logs");
    await expect(page.getByText(/^call logs$/i).first()).toBeVisible();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });
});
