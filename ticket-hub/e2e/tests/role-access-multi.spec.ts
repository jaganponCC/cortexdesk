import { test, expect } from "@playwright/test";
import { callMethod } from "../helpers/frappe-api";
import { AUTH_FILES } from "../helpers/auth-paths";
import { getSiteOrigin } from "../helpers/workspace";

test.describe("Platform admin role", () => {
  test.use({ storageState: AUTH_FILES.platformAdmin });

  test("workspace context reflects platform admin in tenant workspace", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });
    const ctx = await callMethod(request, origin, "helpdesk.api.tenant.get_workspace_context");
    expect(ctx.is_platform_admin).toBeTruthy();
    expect(ctx.is_global_administrator).toBeFalsy();
    expect(ctx.can_access_organisations_nav).toBeFalsy();
    expect(ctx.is_in_workspace).toBeTruthy();
    expect(ctx.can_manage_members).toBeTruthy();
    await request.dispose();
  });

  test("ticket creation context shows organization picker", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });
    const ctx = await callMethod(
      request,
      origin,
      "helpdesk.api.tenant.get_ticket_creation_context"
    );
    expect(ctx.can_create_ticket).toBeTruthy();
    expect(ctx.show_organization_picker).toBeTruthy();
    expect((ctx.projects || []).length).toBeGreaterThan(0);
    await request.dispose();
  });

  test("sidebar shows Workspace nav, not Organisations", async ({ page }) => {
    await page.goto("");
    await expect(page.getByRole("link", { name: /^workspace$/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /^organisations$/i })).toHaveCount(0);
  });

  test("create form shows organization picker", async ({ page }) => {
    await page.goto("tickets/new");
    await expect(page.getByLabel(/^organization$/i)).toBeVisible();
    await expect(page.getByLabel(/^project$/i)).toBeVisible();
  });
});

test.describe("Org-scoped agent role", () => {
  test.use({ storageState: AUTH_FILES.orgAgent });

  test("workspace context reflects org agent without global flags", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.orgAgent,
    });
    const ctx = await callMethod(request, origin, "helpdesk.api.tenant.get_workspace_context");
    expect(ctx.is_platform_admin).toBeFalsy();
    expect(ctx.is_global_administrator).toBeFalsy();
    expect(ctx.can_access_organisations_nav).toBeFalsy();
    expect(ctx.is_in_workspace).toBeTruthy();
    await request.dispose();
  });

  test("ticket creation context hides organization picker", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.orgAgent,
    });
    const ctx = await callMethod(
      request,
      origin,
      "helpdesk.api.tenant.get_ticket_creation_context"
    );
    expect(ctx.can_create_ticket).toBeTruthy();
    expect(ctx.show_organization_picker).toBeFalsy();
    expect((ctx.projects || []).length).toBeGreaterThan(0);
    await request.dispose();
  });

  test("sidebar hides workspace switcher links", async ({ page }) => {
    await page.goto("");
    await expect(page.getByRole("link", { name: /^workspace$/i })).toHaveCount(0);
    await expect(page.getByRole("link", { name: /^organisations$/i })).toHaveCount(0);
  });

  test("create form hides organization picker", async ({ page }) => {
    await page.goto("tickets/new");
    await expect(page.getByLabel(/^organization$/i)).toHaveCount(0);
    await expect(page.getByLabel(/^project$/i)).toBeVisible();
  });
});
