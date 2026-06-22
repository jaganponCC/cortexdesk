import { test, expect } from "@playwright/test";
import { uniqueSuffix } from "../helpers/test-data";
import { KnowledgeBasePage } from "../pages/KnowledgeBasePage";

test.describe("Knowledge base", () => {
  const categoryName = `E2E KB ${uniqueSuffix()}`;

  test("creates category (may redirect to first article)", async ({ page }) => {
    const kb = new KnowledgeBasePage(page);
    await kb.gotoHome();
    await kb.createCategory(categoryName);
  });

  test("opens knowledge base category from grid", async ({ page }) => {
    const kb = new KnowledgeBasePage(page);
    await kb.gotoHome();
    const card = page.locator(".gitlab-kb__category-card").first();
    if (await card.isVisible().catch(() => false)) {
      await card.click();
      await expect(page).toHaveURL(/\/kb\/(category|articles)\//);
    }
  });
});
