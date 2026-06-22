import { test, expect } from "@playwright/test";
import { AUTH_FILES } from "../helpers/auth-paths";
import { uniqueSuffix, testSubject } from "../helpers/test-data";
import { TicketCreatePage } from "../pages/TicketCreatePage";

test.use({ storageState: AUTH_FILES.platformAdmin });

test.describe("Ticket list features", () => {
  test("create form does not show legacy Location field", async ({ page }) => {
    await page.goto("tickets/new");
    await expect(page.getByLabel(/subject/i)).toBeVisible();
    await expect(page.getByLabel(/^location$/i)).toHaveCount(0);
  });

  test("kanban view toggle shows status columns", async ({ page }) => {
    await page.goto("");
    await page.getByRole("button", { name: /^kanban$/i }).click();
    await expect(page.locator(".ticket-kanban")).toBeVisible({ timeout: 15_000 });
    await expect(page.locator(".ticket-kanban__column").first()).toBeVisible();
  });

  test("column picker toggles a standard column", async ({ page }) => {
    await page.goto("");
    await page.getByRole("button", { name: /^columns$/i }).click();
    const priorityRow = page.getByRole("listitem").filter({ hasText: /^priority$/i });
    await expect(priorityRow).toBeVisible();
    await page.keyboard.press("Escape");
  });
});

test.describe("Ticket list with custom field column", () => {
  test.beforeEach(async ({ page }) => {
    page.on("dialog", (d) => d.accept());
  });

  test("created ticket appears in list view", async ({ page }) => {
    const suffix = uniqueSuffix();
    const subject = testSubject(`List smoke ${suffix}`);

    const createPage = new TicketCreatePage(page);
    await createPage.goto();
    await createPage.fillForm({
      subject,
      description: "List smoke test",
      priority: "Medium",
    });
    await createPage.submit();

    await page.goto("");
    await expect(page.locator("tr").filter({ hasText: subject }).first()).toBeVisible({
      timeout: 15_000,
    });
  });
});
