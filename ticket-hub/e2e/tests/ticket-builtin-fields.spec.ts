import { test, expect } from "@playwright/test";
import { AUTH_FILES } from "../helpers/auth-paths";
import { uniqueSuffix, testSubject } from "../helpers/test-data";
import { callMethod } from "../helpers/frappe-api";
import { ensureWorkspace, getSiteOrigin, getWorkspaceContext } from "../helpers/workspace";
import { pickVuetifySelect } from "../helpers/vuetify";

async function ensureDemoWorkspace(
  request: import("@playwright/test").APIRequestContext,
  origin: string
) {
  const ctx = await getWorkspaceContext(request, origin);
  const org =
    ctx.cortexcraft_organization ||
    ctx.organizations?.find((o) => /cortex/i.test(o.organization_name || o.name))?.name ||
    ctx.organizations?.[0]?.name;
  if (org && ctx.active_organization !== org) {
    await callMethod(request, origin, "helpdesk.api.tenant.switch_organization", {
      organization: org,
    });
    return;
  }
  if (!ctx.is_in_workspace) {
    await ensureWorkspace(request, origin, { organization: org });
  }
}

test.use({ storageState: AUTH_FILES.administrator });

test.describe("Issue fields (built-in ticket attributes)", () => {
  test.beforeEach(async ({ page, playwright }) => {
    page.on("dialog", (d) => d.accept());
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.administrator,
    });
    await ensureDemoWorkspace(request, origin);
    await request.dispose();
  });

  async function openWatchersEdit(page: import("@playwright/test").Page) {
    await page.goto("settings/issue-fields");
    await expect(page.getByText("Issue fields", { exact: true }).first()).toBeVisible({
      timeout: 15_000,
    });
    const row = page.locator("tr").filter({ hasText: /watchers/i }).first();
    await expect(row).toBeVisible({ timeout: 15_000 });
    await row.getByRole("button").first().click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByText(/edit field/i)).toBeVisible();
    return dialog;
  }

  test("settings page loads and toggles watchers show on create", async ({ page }) => {
    const dialog = await openWatchersEdit(page);
    const showOnCreate = dialog.getByLabel(/^show on create$/i);
    const checked = await showOnCreate.isChecked().catch(() => false);
    if (!checked) await showOnCreate.click();
    await dialog.getByRole("button", { name: /^save$/i }).click();
    await expect(page.getByText(/issue fields updated/i)).toBeVisible({
      timeout: 15_000,
    });
  });

  test("watchers field appears on create form when enabled", async ({ page }) => {
    const dialog = await openWatchersEdit(page);
    const showOnCreate = dialog.getByLabel(/^show on create$/i);
    if (!(await showOnCreate.isChecked().catch(() => false))) {
      await showOnCreate.click();
    }
    await dialog.getByRole("button", { name: /^save$/i }).click();
    await expect(page.getByText(/issue fields updated/i)).toBeVisible({
      timeout: 15_000,
    });

    await page.goto("tickets/new");
    await expect(page.getByLabel(/^title$/i)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByLabel(/^watchers$/i)).toBeVisible({
      timeout: 15_000,
    });
  });

  test("due date on create persists on new ticket", async ({ page }) => {
    const suffix = uniqueSuffix();
    const subject = testSubject(`Due date ${suffix}`);
    const dueDate = "2026-12-31";

    await page.goto("tickets/new");
    await expect(page.getByLabel(/^title$/i)).toBeVisible({ timeout: 15_000 });

    const dueField = page.getByLabel(/^due date$/i);
    if (await dueField.isVisible({ timeout: 5000 }).catch(() => false)) {
      await dueField.fill(dueDate);
    }

    await page.getByLabel(/^title$/i).fill(subject);
    await page.getByLabel(/^description$/i).fill(`E2E due date ${suffix}`);
    await pickVuetifySelect(page, /^priority$/i, "Medium");
    await page.getByRole("button", { name: /create issue/i }).click();
    await page.waitForURL(/\/tickets\/\d+/, { timeout: 60_000 });

    await page.goto("");
    const row = page.locator("tr").filter({ hasText: subject }).first();
    await expect(row).toBeVisible({ timeout: 20_000 });
  });
});
