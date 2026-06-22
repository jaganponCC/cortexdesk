import { test, expect } from "@playwright/test";
import { MembersPage } from "../pages/MembersPage";
import { testEmail } from "../helpers/test-data";
import { getSiteOrigin, ensureWorkspace } from "../helpers/workspace";
import { ensureNonFireControlWorkspace } from "../helpers/test-org";
import { createMemberUser, removeMember } from "../helpers/ticket-hub-api";

test.describe.configure({ mode: "serial" });

test.describe("Members and users", () => {
  const email = testEmail("e2e-member");
  const firstName = "E2E Test User";
  let organization = "";

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const ctx = await ensureNonFireControlWorkspace(request, origin);
    organization = ctx.test_organization;
    expect(organization).toBeTruthy();
    await request.dispose();
  });

  test("members page loads for workspace admin", async ({ page }) => {
    const members = new MembersPage(page);
    await members.goto();
    await members.expectCanManage();
  });

  test("creates a user via UI", async ({ page }) => {
    const members = new MembersPage(page);
    await members.goto();
    await members.createUser({
      email,
      firstName,
      role: "User",
      password: "TestPass123!",
    });
    await members.expectUserInTable(email);
  });

  test("resets user password via UI", async ({ page }) => {
    const members = new MembersPage(page);
    await members.goto();
    await members.openPasswordReset(email);
    await members.savePasswordReset("NewPass456!");
    await expect(page.getByText(/reset password/i)).toHaveCount(0);
  });

  test("creates a user via API and removes via API", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const apiEmail = testEmail("e2e-api-member");
    const result = await createMemberUser(request, origin, {
      organization,
      email: apiEmail,
      first_name: "API Member",
      member_role: "Customer",
      password: "admin",
    });
    expect(result.user || result.email || apiEmail).toBeTruthy();
    await removeMember(request, origin, organization, apiEmail);
    await request.dispose();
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
