import { test as setup, expect } from "@playwright/test";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const authFile = path.join(__dirname, "../.auth/agent.json");

setup("authenticate agent", async ({ page, baseURL }) => {
  const user = process.env.E2E_AGENT_USER || "Administrator";
  const password = process.env.E2E_AGENT_PASSWORD || "admin";
  const origin = (baseURL || "").replace(/\/helpdesk\/?$/, "");

  await page.goto(`${origin}/login?redirect-to=/helpdesk/`);
  await page.getByRole("textbox", { name: /email/i }).first().fill(user);
  await page.locator("#login_password, input[type='password']").first().fill(password);
  await page.getByRole("button", { name: /login|sign in/i }).first().click();
  await page.waitForURL((url) => !url.pathname.includes("/login"), { timeout: 30_000 });

  await page.goto(baseURL || `${origin}/helpdesk`);
  await expect(page).toHaveURL(/helpdesk/, { timeout: 30_000 });

  fs.mkdirSync(path.dirname(authFile), { recursive: true });
  await page.context().storageState({ path: authFile });
});
