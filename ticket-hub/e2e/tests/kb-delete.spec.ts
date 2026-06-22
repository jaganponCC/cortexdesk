import { test, expect } from "@playwright/test";
import { AUTH_FILES } from "../helpers/auth-paths";
import { uniqueSuffix } from "../helpers/test-data";
import { KnowledgeBasePage } from "../pages/KnowledgeBasePage";

test.use({ storageState: AUTH_FILES.platformAdmin });

test.describe("Knowledge base delete", () => {
  test.beforeEach(async ({ page }) => {
    page.on("dialog", (d) => d.accept());
  });

  test("platform admin can delete an article and category", async ({ page }) => {
    const kb = new KnowledgeBasePage(page);
    const suffix = uniqueSuffix();
    const categoryName = `E2E Delete ${suffix}`;
    const articleTitle = `Delete me ${suffix}`;

    await kb.gotoHome();
    await kb.createCategory(categoryName);

    if (page.url().includes("/kb/category/")) {
      await kb.newArticle();
    }

    await kb.enterEditMode();
    await kb.fillTitle(articleTitle);
    await kb.fillBody("Article to delete.");
    await kb.saveArticle();

    await kb.goOverviewFromBreadcrumb();
    await kb.openCategoryFromGrid(categoryName);
    await kb.newArticle();
    await kb.enterEditMode();
    await kb.fillTitle(`${articleTitle} sibling`);
    await kb.fillBody("Sibling article.");
    await kb.saveArticle();

    await kb.goOverviewFromBreadcrumb();
    await kb.openCategoryFromGrid(categoryName);
    await page.getByText(articleTitle, { exact: true }).click();
    await kb.deleteArticleConfirm();
    await expect(page).toHaveURL(/\/kb\/category\//);

    await kb.deleteCategoryConfirm();
    await expect(page).toHaveURL(/\/kb\/?$/);
    await expect(page.locator(".gitlab-kb__category-card").filter({ hasText: categoryName })).toHaveCount(
      0
    );
  });
});
