import { test, expect } from "@playwright/test";
import { pickVuetifySelect, pickVuetifySelectNth } from "../helpers/vuetify";
import { uniqueSuffix } from "../helpers/test-data";

test.describe("Settings CRUD", () => {
  test.beforeEach(async ({ page }) => {
    page.on("dialog", (dialog) => dialog.accept());
  });

  test("creates and deletes a team", async ({ page }) => {
    const teamName = `E2E Team ${uniqueSuffix()}`;
    await page.goto("settings/teams");
    await page.getByRole("button", { name: /new team/i }).click();
    const teamDialog = page.getByRole("dialog");
    await teamDialog.getByLabel(/team name/i).fill(teamName);
    await pickVuetifySelect(page, /^members$/i, undefined, teamDialog);
    await page.getByRole("button", { name: /^save$/i }).click();
    await expect(page.getByText(teamName)).toBeVisible({ timeout: 30_000 });

    const row = page.locator("tr").filter({ hasText: teamName });
    await row.getByRole("button", { name: /delete/i }).click();
    await expect(page.getByText(teamName)).toHaveCount(0, { timeout: 15_000 });
  });

  test("creates and deletes a saved reply (broadcast)", async ({ page }) => {
    const title = `E2E Broadcast ${uniqueSuffix()}`;
    await page.goto("settings/saved-replies");
    await page.getByRole("button", { name: /^new$/i }).click();
    const broadcastDialog = page.getByRole("dialog");
    await broadcastDialog.getByLabel(/^title$/i).fill(title);
    await pickVuetifySelect(page, /^scope$/i, "Global", broadcastDialog);
    await broadcastDialog.getByLabel(/^message$/i).fill("Automated test broadcast message.");
    await page.getByRole("button", { name: /^save$/i }).click();
    await expect(page.getByText(title)).toBeVisible({ timeout: 30_000 });

    const row = page.locator("tr").filter({ hasText: title });
    await row.getByRole("button", { name: /delete/i }).click();
    await expect(page.getByText(title)).toHaveCount(0, { timeout: 15_000 });
  });

  test("opens field dependency create dialog with parent/child fields", async ({ page }) => {
    await page.goto("settings/field-dependencies");
    await page.getByTestId("field-dependency-new").click();
    const depDialog = page.getByRole("dialog");
    await expect(depDialog.getByLabel(/parent field/i)).toBeVisible();
    await expect(depDialog.getByLabel(/child field/i)).toBeVisible();
    await pickVuetifySelectNth(page, /parent field/i, 0, depDialog);
    const childOptions = page.locator(".v-overlay--active.v-menu .v-list-item");
    if ((await childOptions.count()) > 1) {
      await pickVuetifySelectNth(page, /child field/i, 1, depDialog);
      await depDialog
        .getByLabel(/parent → child options mapping/i)
        .fill('{"OptionA":["Child1"]}');
      await page.getByTestId("field-dependency-save").click();
      await expect(depDialog).toBeHidden({ timeout: 15_000 });
    } else {
      await depDialog.getByRole("button", { name: /cancel/i }).click();
    }
    await expect(page.getByTestId("field-dependency-table")).toBeVisible();
  });
});
