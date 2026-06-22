import { test, expect } from "@playwright/test";
import { uniqueSuffix } from "../helpers/test-data";

test.describe("Projects CRUD", () => {
  test.beforeEach(async ({ page }) => {
    page.on("dialog", (d) => d.accept());
  });

  test("creates and edits a project", async ({ page }) => {
    const name = `E2E Project ${uniqueSuffix()}`;
    const renamed = `${name} Updated`;
    await page.goto("projects");

    const newBtn = page.getByRole("button", { name: /new project/i });
    if (!(await newBtn.isVisible())) {
      test.skip(true, "User cannot manage projects");
    }

    await newBtn.click();
    await page.getByLabel(/project name/i).fill(name);
    await page.getByRole("button", { name: /^create$/i }).click();
    await expect(page.getByText(name).first()).toBeVisible({ timeout: 15_000 });

    const card = page.locator(".v-card").filter({ hasText: name }).first();
    await card.getByRole("button", { name: /edit project/i }).click();
    await page.getByLabel(/project name/i).fill(renamed);
    await page.getByRole("button", { name: /^save$/i }).click();
    await expect(page.getByText(renamed).first()).toBeVisible({ timeout: 15_000 });
  });
});
