import { test, expect } from "@playwright/test";
import { LoginPage } from "../pages/LoginPage";
import { AUTH_FILES } from "../helpers/auth-paths";

test.describe("Auth session", () => {
  test.describe("Invalid login", () => {
    test.use({ storageState: { cookies: [], origins: [] } });

    test("shows error for bad credentials", async ({ page }) => {
      const origin = test.info().project.metadata.siteOrigin as string;
      const login = new LoginPage(page);
      await login.goto(origin);
      await login.login("not-a-real-user@example.com", "wrong-password-xyz");
      await expect(
        page.getByText(/invalid|incorrect|does not exist|login failed/i).first()
      ).toBeVisible({ timeout: 15_000 });
    });
  });

  test("logout returns to login and restores session for later tests", async ({ page }) => {
    const origin = test.info().project.metadata.siteOrigin as string;
    const email = process.env.E2E_AGENT_EMAIL || "Administrator";
    const password = process.env.E2E_AGENT_PASSWORD || "admin";

    await page.goto("");
    await page.getByRole("listitem", { name: /log out/i }).click();
    await page.waitForURL(/\/login/, { timeout: 30_000 });
    await expect(page.getByRole("textbox", { name: /email/i }).first()).toBeVisible();

    const login = new LoginPage(page);
    await login.login(email, password);
    await page.waitForURL(/\/ticket_hub\/?/, { timeout: 30_000 });
    await page.context().storageState({ path: AUTH_FILES.administrator });
  });
});
