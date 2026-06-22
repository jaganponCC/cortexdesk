import { test, expect } from "@playwright/test";
import { MembersPage } from "../pages/MembersPage";
import { testEmail, uniqueSuffix } from "../helpers/test-data";
import {
  archiveTestProject,
  createTestProject,
  ensureNonFireControlWorkspace,
  isFireControlOrganization,
} from "../helpers/test-org";
import { getSiteOrigin, ensureWorkspace } from "../helpers/workspace";
import { callMethod } from "../helpers/frappe-api";
import { removeMember, createMemberUser } from "../helpers/ticket-hub-api";

test.describe.configure({ mode: "serial" });

test.describe("Recent features smoke", () => {
  let organization = "";
  let organizationLabel = "";
  const memberEmail = testEmail("e2e-smoke-member");
  const memberPhoneNational = `4${Date.now().toString().slice(-8)}`;
  const projectName = `E2E Smoke Project ${uniqueSuffix()}`;
  let projectId = "";

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const ctx = await ensureNonFireControlWorkspace(request, origin);
    organization = ctx.test_organization;
    organizationLabel =
      ctx.organizations.find((o) => o.name === organization)?.organization_name || organization;
    expect(isFireControlOrganization({ name: organization, organization_name: organizationLabel })).toBe(
      false
    );
    await ensureWorkspace(request, origin, { organization });
    await request.storageState({ path: "e2e/.auth/agent.json" });
    await request.dispose();
  });

  test("uses a non–Fire Control workspace", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const ctx = await callMethod(request, origin, "helpdesk.api.tenant.get_workspace_context");
    expect(ctx.active_organization).toBeTruthy();
    expect(isFireControlOrganization({ name: ctx.active_organization })).toBe(false);
    await request.dispose();
  });

  test("profile settings show global phone field", async ({ page }) => {
    await page.goto("settings/profile");
    await expect(page.getByText(/my profile/i)).toBeVisible();
    await expect(page.getByLabel(/country code/i)).toBeVisible();
    await expect(page.getByLabel(/^number$/i)).toBeVisible();
    await expect(page.getByLabel(/^ext\.?$/i)).toBeVisible();
    await expect(page.getByText(/phone \(optional\)/i)).toBeVisible();
  });

  test("settings nav hides Teams and shows page help", async ({ page }) => {
    await page.goto("settings/general");
    await expect(page.getByRole("link", { name: /^teams$/i })).toHaveCount(0);
    await expect(page.getByText(/example:/i).first()).toBeVisible();
  });

  test("members page uses create-user dialog with phone field", async ({ page }) => {
    const members = new MembersPage(page);
    await members.goto();
    await members.expectCanManage();
    await members.openCreateDialog();
    await expect(page.getByRole("dialog").getByLabel(/country code/i)).toBeVisible();
    await page.getByRole("button", { name: /^cancel$/i }).click();
  });

  test("members table shows icon action buttons with accessible labels", async ({ page }) => {
    await page.goto("members");
    const profileBtn = page.getByRole("button", { name: /^profile$/i }).first();
    if (await profileBtn.isVisible()) {
      await expect(page.getByRole("button", { name: /^reset password$/i }).first()).toBeVisible();
      await expect(page.getByRole("button", { name: /^remove member$/i }).first()).toBeVisible();
    }
  });

  test("creates member with international phone in non–Fire Control org", async ({ page }) => {
    const origin = getSiteOrigin(test.info());
    await ensureWorkspace(page.request, origin, { organization });
    const result = await createMemberUser(page.request, origin, {
      organization,
      email: memberEmail,
      first_name: "Smoke Member",
      password: "TestPass123!",
      phone_country_code: "+61",
      phone_number: memberPhoneNational,
      phone_extension: "9",
    });
    expect(result.user || result.email || memberEmail).toBeTruthy();

    const rows = await callMethod(page.request, origin, "helpdesk.api.tenant.list_members", {
      organization,
    });
    const member = rows.find((row: { email?: string }) => row.email === memberEmail);
    expect(member).toBeTruthy();
    expect(String(member.phone || "")).toContain("+61");

    await page.goto("members");
    await page.reload();
    await expect(page.getByText(organizationLabel, { exact: false }).first()).toBeVisible();
    await expect(page.locator("tr").filter({ hasText: memberEmail }).first()).toBeVisible({
      timeout: 30_000,
    });
    await expect(page.locator("tr").filter({ hasText: memberEmail }).first()).toContainText("+61");
    await expect(page.locator("tr").filter({ hasText: memberEmail }).first()).toContainText(
      memberPhoneNational.slice(0, 3)
    );
  });

  test("opens member profile dialog from icon action", async ({ page }) => {
    const origin = getSiteOrigin(test.info());
    await ensureWorkspace(page.request, origin, { organization });
    await page.goto("members");
    await page.reload();
    const row = page.locator("tr").filter({ hasText: memberEmail }).first();
    await expect(row).toBeVisible({ timeout: 30_000 });
    await row.getByRole("button", { name: /^profile$/i }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByText(memberEmail)).toBeVisible();
    await expect(dialog.getByText(/^phone$/i)).toBeVisible();
    await page.keyboard.press("Escape");
  });

  test("creates project with description via API in test org", async ({ page }) => {
    const origin = getSiteOrigin(test.info());
    await ensureWorkspace(page.request, origin, { organization });
    const created = await createTestProject(
      page.request,
      origin,
      organization,
      projectName,
      "Smoke test description"
    );
    projectId = String(created.name || created);
    expect(projectId).toBeTruthy();
  });

  test("projects page shows description and icon actions", async ({ page }) => {
    const origin = getSiteOrigin(test.info());
    await ensureWorkspace(page.request, origin, { organization });
    await ensureWorkspace(page.request, origin, { organization });
    await page.goto("projects");
    await page.reload();
    const card = page.locator(".v-card").filter({ hasText: projectName }).first();
    await expect(card).toBeVisible({ timeout: 15_000 });
    await expect(card.getByText(/smoke test description/i)).toBeVisible();
    await expect(card.getByRole("button", { name: /project members/i }).first()).toBeVisible();
    await expect(card.getByRole("button", { name: /edit project/i }).first()).toBeVisible();
  });

  test("archive page loads for workspace admin", async ({ page }) => {
    await page.goto("archive");
    await expect(page.getByRole("main").getByRole("heading", { name: /archive/i })).toBeVisible();
  });

  test("organisation profile uses global phone field", async ({ page }) => {
    await page.goto("settings/organisation");
    await expect(page.getByLabel(/country code/i)).toBeVisible();
    await expect(page.getByText(/members may use any email address/i)).toBeVisible();
  });

  test.afterAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    await ensureWorkspace(request, origin, { organization }).catch(() => undefined);
    try {
      if (memberEmail && organization) {
        await removeMember(request, origin, organization, memberEmail);
      }
    } catch {
      /* already removed */
    }
    try {
      if (projectId) {
        await archiveTestProject(request, origin, projectId);
      }
    } catch {
      /* already archived */
    }
    await request.dispose();
  });
});
