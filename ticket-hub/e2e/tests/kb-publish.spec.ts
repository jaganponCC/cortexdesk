import { test, expect } from "@playwright/test";
import { AUTH_FILES } from "../helpers/auth-paths";
import { uniqueSuffix } from "../helpers/test-data";
import { KnowledgeBasePage } from "../pages/KnowledgeBasePage";

test.use({ storageState: AUTH_FILES.platformAdmin });

test("platform admin can publish an article", async ({ page }) => {
  const kb = new KnowledgeBasePage(page);
  const categoryName = `E2E Publish ${uniqueSuffix()}`;

  await kb.gotoHome();
  await kb.createCategory(categoryName);

  if (page.url().includes("/kb/category/")) {
    await kb.newArticle();
  }

  await kb.enterEditMode();
  await kb.fillTitle(`Published article ${uniqueSuffix()}`);
  await kb.fillBody("E2E publish body content.");

  await kb.publishArticle();
  await expect(page.getByTestId("kb-article-publish")).toContainText(/unpublish/i);
});
