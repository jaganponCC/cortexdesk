import { test, expect } from "@playwright/test";

test.describe("Workspace", () => {
  test("workspace page loads for administrator", async ({ page }) => {
    await page.goto("workspace");
    await expect(
      page.getByText(/workspace|organisations/i).first()
    ).toBeVisible();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });
});
