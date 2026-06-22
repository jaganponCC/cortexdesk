import { test, expect } from "@playwright/test";

test.describe("Projects", () => {
  test("projects list loads", async ({ page }) => {
    await page.goto("projects");
    await expect(page.getByRole("heading", { name: /projects/i })).toBeVisible();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });

  test("opens project members dialog when available", async ({ page }) => {
    await page.goto("projects");
    const membersBtn = page.getByRole("button", { name: /members/i }).first();
    if (await membersBtn.isVisible()) {
      await membersBtn.click();
      await expect(page.getByText(/manage project/i)).toBeVisible();
      await page.keyboard.press("Escape");
    }
  });
});
