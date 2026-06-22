import fs from "node:fs";
import path from "node:path";
import type { Page, Playwright } from "@playwright/test";
import { expect } from "@playwright/test";
import { ensureWorkspace } from "./workspace";

export interface AuthenticateOptions {
  email: string;
  password: string;
  authFile: string;
  /** Force active workspace to this CC Organization id (e.g. FireControl). */
  workspaceOrganization?: string;
  /** Prefer the user's member org when entering workspace. */
  preferMemberOrg?: boolean;
}

export function getSiteOriginFromEnv(): string {
  return (
    process.env.E2E_SITE_ORIGIN ||
    (process.env.E2E_BASE_URL || "http://cortexdesk.localhost:8000/ticket_hub/").replace(
      /\/ticket_hub\/?$/,
      ""
    )
  );
}

export async function authenticateUser(
  page: Page,
  playwright: Playwright,
  options: AuthenticateOptions
) {
  const origin = getSiteOriginFromEnv();
  const { email, password, authFile, workspaceOrganization, preferMemberOrg } = options;

  fs.mkdirSync(path.dirname(authFile), { recursive: true });

  await page.goto(`${origin}/login?redirect-to=/ticket_hub/`);
  await page.getByRole("textbox", { name: /email/i }).first().fill(email);
  await page.locator("#login_password, input[type='password']").first().fill(password);
  await page.getByRole("button", { name: /login|sign in/i }).first().click();
  await page.waitForURL(/\/ticket_hub\/?/, { timeout: 30_000 });
  await expect(page.locator(".v-app-bar")).toBeVisible({ timeout: 30_000 });
  await page.context().storageState({ path: authFile });

  const request = await playwright.request.newContext({ storageState: authFile });
  await ensureWorkspace(request, origin, { organization: workspaceOrganization, preferMemberOrg });
  await request.dispose();
}
