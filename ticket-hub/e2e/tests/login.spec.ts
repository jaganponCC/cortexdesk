import { test, expect } from "@playwright/test";
import { LoginPage } from "../pages/LoginPage";

test.describe("Login screen", () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test("shows login form and redirects to TicketFlow after sign-in", async ({ page }) => {
    const origin = test.info().project.metadata.siteOrigin as string;
    const login = new LoginPage(page);
    await login.goto(origin);
    await expect(login.emailInput()).toBeVisible();
    await expect(login.passwordInput()).toBeVisible();
    await login.login(
      process.env.E2E_AGENT_EMAIL || "Administrator",
      process.env.E2E_AGENT_PASSWORD || "admin"
    );
    await page.waitForURL(/\/ticket_hub\/?/);
    await expect(page.locator(".v-app-bar")).toBeVisible();
  });
});
