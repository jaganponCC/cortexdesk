import { test, expect } from "@playwright/test";
import { SETTINGS_PAGES } from "../helpers/settings-pages";

test.describe("Settings regression", () => {
  for (const { path, marker } of SETTINGS_PAGES.map((p) => ({
    path: p.path,
    marker: p.marker,
  }))) {
    test(`loads ${path}`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByText(marker).first()).toBeVisible();
      await expect(page.getByText(/field not permitted|internal server error/i)).toHaveCount(0);
    });
  }

  test("email notifications panels render", async ({ page }) => {
    await page.goto("settings/email-notifications");
    await expect(page.getByText(/email notifications/i).first()).toBeVisible();
    await expect(page.locator(".v-expansion-panel").first()).toBeVisible({ timeout: 30_000 });
  });

  test("SLA escalation save control present", async ({ page }) => {
    await page.goto("settings/sla-escalation");
    await expect(page.getByTestId("sla-escalation-enable")).toBeVisible();
    await expect(page.getByTestId("sla-escalation-save")).toBeVisible();
  });

  test("email accounts new dialog opens", async ({ page }) => {
    await page.goto("settings/email-accounts");
    await page.getByTestId("email-account-new").click();
    await expect(page.getByTestId("email-account-email")).toBeVisible();
  });

  test("teams page shows new team button", async ({ page }) => {
    await page.goto("settings/teams");
    await expect(page.getByText(/new team/i)).toBeVisible();
  });

  test("telephony save control present", async ({ page }) => {
    await page.goto("settings/telephony");
    await expect(page.getByTestId("telephony-save")).toBeVisible();
  });

  test("general branding section loads", async ({ page }) => {
    await page.goto("settings/general");
    await page.getByText("Branding", { exact: true }).click();
    await expect(page.getByTestId("general-brand-name")).toBeVisible();
    await expect(page.getByTestId("general-save")).toBeVisible();
  });
});
