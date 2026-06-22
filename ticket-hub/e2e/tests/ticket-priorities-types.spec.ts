import { test, expect } from "@playwright/test";
import { AUTH_FILES } from "../helpers/auth-paths";
import { uniqueSuffix } from "../helpers/test-data";

test.use({ storageState: AUTH_FILES.platformAdmin });

test.describe("Ticket priorities and issue types settings", () => {
  test.beforeEach(async ({ page }) => {
    page.on("dialog", (d) => d.accept());
  });

  test("creates and edits a workspace priority", async ({ page }) => {
    const suffix = uniqueSuffix().replace(/-/g, "_");
    const name = `E2EPri_${suffix}`;

    await page.goto("settings/priorities");
    await expect(
      page.locator(".v-card-title").filter({ hasText: /ticket priorities/i })
    ).toBeVisible();
    await page.getByRole("button", { name: /new priority/i }).click();

    const dialog = page.getByRole("dialog");
    await dialog.getByLabel(/^name$/i).fill(name);
    await dialog.getByRole("button", { name: /^save$/i }).click();
    await expect(dialog).not.toBeVisible({ timeout: 15_000 });

    await expect(page.locator("tr").filter({ hasText: name }).first()).toBeVisible({
      timeout: 15_000,
    });
  });

  test("creates a workspace issue type", async ({ page }) => {
    const suffix = uniqueSuffix();
    const name = `E2E Type ${suffix}`;

    await page.goto("settings/ticket-types");
    await expect(
      page.locator(".v-card-title").filter({ hasText: /types of issue/i })
    ).toBeVisible();
    await page.getByRole("button", { name: /new type/i }).click();

    const dialog = page.getByRole("dialog");
    await dialog.getByLabel(/^name$/i).fill(name);
    await dialog.getByRole("button", { name: /^save$/i }).click();
    await expect(dialog).not.toBeVisible({ timeout: 15_000 });

    await expect(page.locator("tr").filter({ hasText: name }).first()).toBeVisible({
      timeout: 15_000,
    });
  });
});
