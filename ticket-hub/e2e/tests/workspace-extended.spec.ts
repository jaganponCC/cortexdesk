import { test, expect } from "@playwright/test";

test.describe("Workspace extended", () => {
  test("shows organisations and enter workspace control", async ({ page }) => {
    await page.goto("workspace");
    await expect(page.getByText(/workspace/i).first()).toBeVisible();
    const enterBtn = page.getByRole("button", { name: /enter workspace/i }).first();
    if (await enterBtn.isVisible()) {
      await enterBtn.click();
      await expect(page.getByLabel(/workspace:/i)).toBeVisible({ timeout: 15_000 });
    } else {
      await expect(page.getByRole("button", { name: /current workspace/i }).first()).toBeVisible();
    }
  });

  test("new organisation form opens for administrator", async ({ page }) => {
    await page.goto("workspace");
    const newOrg = page.getByRole("button", { name: /new organisation/i });
    if (await newOrg.isVisible()) {
      await newOrg.click();
      await expect(page.getByLabel(/^name$/i)).toBeVisible();
      await expect(page.getByLabel(/slug/i)).toBeVisible();
    }
  });
});
