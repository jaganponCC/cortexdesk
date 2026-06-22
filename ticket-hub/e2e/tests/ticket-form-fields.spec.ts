import { test, expect } from "@playwright/test";
import { AUTH_FILES } from "../helpers/auth-paths";
import { uniqueSuffix, testSubject } from "../helpers/test-data";
import { TicketCreatePage } from "../pages/TicketCreatePage";

test.use({ storageState: AUTH_FILES.platformAdmin });

test.describe("Custom ticket form fields", () => {
  test.beforeEach(async ({ page }) => {
    page.on("dialog", (d) => d.accept());
  });

  async function createCustomField(
    page: import("@playwright/test").Page,
    label: string,
    fieldname: string,
    options?: { showInList?: boolean }
  ) {
    await page.goto("settings/ticket-form-fields");
    await expect(
      page.locator(".v-card-title").filter({ hasText: /custom ticket form/i })
    ).toBeVisible();
    await page.getByRole("button", { name: /new field/i }).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel(/^label$/i).fill(label);
    await dialog.getByLabel(/^fieldname$/i).fill(fieldname);
    if (options?.showInList) {
      const showInList = dialog.getByLabel(/^show in list$/i);
      const checked = await showInList.isChecked().catch(() => false);
      if (!checked) await showInList.click();
    }
    await dialog.getByRole("button", { name: /^save$/i }).click();
    await expect(page.locator("tr").filter({ hasText: label }).first()).toBeVisible({
      timeout: 15_000,
    });
  }

  test("settings page loads and creates a custom field", async ({ page }) => {
    const label = `E2E Field ${uniqueSuffix()}`;
    const fieldname = `e2e_field_${uniqueSuffix().replace(/-/g, "_")}`;
    await createCustomField(page, label, fieldname);
  });

  test("custom field appears on create form and ticket list after ticket is created", async ({
    page,
  }) => {
    const suffix = uniqueSuffix();
    const label = `Building ${suffix}`;
    const fieldname = `building_${suffix.replace(/-/g, "_")}`;
    const fieldValue = `Block-${suffix}`;
    const subject = testSubject(`Custom field ${suffix}`);

    await createCustomField(page, label, fieldname, { showInList: true });

    const createPage = new TicketCreatePage(page);
    await createPage.goto();
    await expect(page.getByLabel(label)).toBeVisible({ timeout: 15_000 });
    await page.getByLabel(label).fill(fieldValue);
    await createPage.fillForm({
      subject,
      description: `E2E custom field value ${fieldValue}`,
      priority: "Medium",
    });
    await createPage.submit();

    await page.goto("");
    const columnHeader = page.locator("th").filter({ hasText: label });
    if (!(await columnHeader.isVisible({ timeout: 5000 }).catch(() => false))) {
      await page.getByRole("button", { name: /^columns$/i }).click();
      const row = page.getByRole("listitem").filter({ hasText: label });
      await row.getByRole("checkbox").click();
      await page.keyboard.press("Escape");
    }
    await expect(columnHeader).toBeVisible({ timeout: 15_000 });
    const row = page.locator("tr").filter({ hasText: subject }).first();
    await expect(row).toBeVisible({ timeout: 15_000 });
    await expect(row.getByText(fieldValue, { exact: true })).toBeVisible();
  });
});
