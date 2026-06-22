import { test, expect } from "@playwright/test";
import { SETTINGS_PAGES } from "../helpers/settings-pages";
import { pickVuetifySelect, pickVuetifySelectNth } from "../helpers/vuetify";
import { uniqueSuffix, testEmail } from "../helpers/test-data";

test.describe("Settings complete coverage", () => {
  test.beforeEach(async ({ page }) => {
    page.on("dialog", (d) => d.accept());
  });

  for (const { path, label } of SETTINGS_PAGES) {
    test(`loads ${label} (${path})`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByText(/field not permitted|internal server error/i)).toHaveCount(0);
    });
  }

  test("profile save updates first name", async ({ page }) => {
    await page.goto("settings/profile");
    const field = page.getByLabel(/first name/i);
    const original = await field.inputValue();
    const stamp = uniqueSuffix();
    await field.fill(`${original} ${stamp}`.trim());
    await page.getByRole("button", { name: /^save$/i }).click();
    await expect(page.getByText(/profile saved/i)).toBeVisible({ timeout: 15_000 });
    await field.fill(original);
    await page.getByRole("button", { name: /^save$/i }).click();
  });

  test("general settings save", async ({ page }) => {
    await page.goto("settings/general");
    await page.getByTestId("general-save").click();
    await expect(page.getByText(/field not permitted|internal server error/i)).toHaveCount(0);
  });

  test("agents page shows agent table", async ({ page }) => {
    await page.goto("settings/agents");
    await expect(page.locator(".v-data-table")).toBeVisible();
    await expect(page.locator(".v-data-table tbody tr").first()).toBeVisible({
      timeout: 15_000,
    });
  });

  test("invite agents form accepts email input", async ({ page }) => {
    await page.goto("settings/invite");
    const email = testEmail("e2e-invite");
    await page.getByLabel(/emails/i).fill(email);
    await expect(page.getByRole("button", { name: /send invites/i })).toBeEnabled();
    await page.getByRole("button", { name: /send invites/i }).click();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });

  test("creates and deletes ticket status", async ({ page }) => {
    const label = `E2E Status ${uniqueSuffix()}`;
    await page.goto("settings/statuses");
    await page.getByRole("button", { name: /new status/i }).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel(/label \(admin view\)/i).fill(label);
    await pickVuetifySelect(page, /category/i, "Open", dialog);
    await dialog.getByRole("button", { name: /^save$/i }).click();
    await expect(page.locator("tr").filter({ hasText: label }).first()).toBeVisible({
      timeout: 15_000,
    });

    const row = page.locator("tr").filter({ hasText: label }).first();
    const deleteBtn = row.getByRole("button", { name: /delete/i });
    if (await deleteBtn.isVisible().catch(() => false)) {
      await deleteBtn.click();
      await page.getByRole("dialog").getByRole("button", { name: /^delete$/i }).click();
      await expect(page.locator("tr").filter({ hasText: label })).toHaveCount(0, {
        timeout: 15_000,
      });
    }
  });

  test("opens SLA policy create dialog", async ({ page }) => {
    await page.goto("settings/sla");
    await page.getByRole("button", { name: /^new$/i }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByLabel(/service level/i)).toBeVisible();
    await dialog.getByLabel(/service level/i).fill(`E2E SLA ${uniqueSuffix()}`);
    await dialog.getByRole("button", { name: /cancel/i }).click();
  });

  test("SLA escalation save", async ({ page }) => {
    await page.goto("settings/sla-escalation");
    await page.getByTestId("sla-escalation-save").click();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });

  test("opens holiday list create dialog", async ({ page }) => {
    await page.goto("settings/holidays");
    await page.getByRole("button", { name: /^new$/i }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByLabel(/^name$/i)).toBeVisible();
    await dialog.getByRole("button", { name: /cancel/i }).click();
  });

  test("opens assignment rule create dialog", async ({ page }) => {
    await page.goto("settings/assignment-rules");
    await page.getByRole("button", { name: /^new$/i }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByLabel(/^name$/i)).toBeVisible();
    await dialog.getByRole("button", { name: /cancel/i }).click();
  });

  test("field dependency create when multiple fields exist", async ({ page }) => {
    await page.goto("settings/field-dependencies");
    await page.getByTestId("field-dependency-new").click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByLabel(/parent field/i)).toBeVisible();
    await expect(dialog.getByLabel(/child field/i)).toBeVisible();
    await pickVuetifySelectNth(page, /parent field/i, 0, dialog);
    await pickVuetifySelectNth(page, /child field/i, 1, dialog);
    await dialog.getByLabel(/parent → child options mapping/i).fill('{"OptionA":["Child1"]}');
    await page.getByTestId("field-dependency-save").click();
    await expect(dialog).toBeHidden({ timeout: 15_000 });
    await expect(page.getByTestId("field-dependency-table")).toBeVisible();
  });

  test("email account dialog save", async ({ page }) => {
    const email = testEmail("e2e-mailacct");
    await page.goto("settings/email-accounts");
    await page.getByTestId("email-account-new").click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel(/set password later/i).click();
    await dialog.getByLabel(/email address/i).fill(email);
    await dialog.getByTestId("email-account-save").click();
    await expect(dialog).toBeHidden({ timeout: 30_000 });
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });

  test("email notification panel save", async ({ page }) => {
    await page.goto("settings/email-notifications");
    await page.locator(".v-expansion-panel-title").first().click();
    const save = page.locator('[data-testid^="email-notification-save-"]').first();
    await expect(save).toBeVisible({ timeout: 15_000 });
    await save.click();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });

  test("telephony save", async ({ page }) => {
    await page.goto("settings/telephony");
    await page.getByTestId("telephony-save").click();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });
});
