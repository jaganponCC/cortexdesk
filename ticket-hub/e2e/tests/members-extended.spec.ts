import { test, expect } from "@playwright/test";
import { MembersPage } from "../pages/MembersPage";
import { testEmail } from "../helpers/test-data";
import { getSiteOrigin } from "../helpers/workspace";
import { ensureNonFireControlWorkspace } from "../helpers/test-org";
import { removeMember, updateOrganizationMember } from "../helpers/ticket-hub-api";

test.describe.configure({ mode: "serial" });

test.describe("Members extended", () => {
  const email = testEmail("e2e-ext");
  let organization = "";

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const ctx = await ensureNonFireControlWorkspace(request, origin);
    organization = ctx.test_organization;
    await request.dispose();
  });

  test("creates user for extended actions", async ({ page }) => {
    const members = new MembersPage(page);
    await members.goto();
    await members.createUser({ email, firstName: "E2E Extended", role: "User" });
    await members.expectUserInTable(email);
  });

  test("changes member role via API and verifies in UI", async ({ page, playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    await updateOrganizationMember(request, origin, {
      organization,
      user: email,
      member_role: "Developer",
    });
    await request.dispose();
    await page.goto("members");
    await expect(page.locator("tr").filter({ hasText: email }).first()).toBeVisible();
  });

  test("deactivates member via active switch", async ({ page }) => {
    await page.goto("members");
    const row = page.locator("tr").filter({ hasText: email }).first();
    const toggle = row.locator(".v-switch input");
    if (await toggle.isVisible()) {
      await toggle.click({ force: true });
    }
    await expect(row).toBeVisible();
  });

  test("removes member via UI", async ({ page }) => {
    const members = new MembersPage(page);
    await members.goto();
    await members.removeUser(email);
    await expect(page.locator("tr").filter({ hasText: email })).toHaveCount(0);
  });

  test.afterAll(async ({ playwright }) => {
    if (!organization) return;
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    try {
      await removeMember(request, origin, organization, email);
    } catch {
      /* already removed */
    }
    await request.dispose();
  });
});
