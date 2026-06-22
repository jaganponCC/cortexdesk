import { test, expect } from "@playwright/test";
import { AUTH_FILES } from "../helpers/auth-paths";
import { callMethod } from "../helpers/frappe-api";
import { rebuildKbSearchIndex, waitForArticleSearch } from "../helpers/kb-search";
import { getSiteOrigin } from "../helpers/workspace";
import { uniqueSuffix } from "../helpers/test-data";
import { KnowledgeBasePage } from "../pages/KnowledgeBasePage";
test.use({ storageState: AUTH_FILES.platformAdmin });

test.describe("Knowledge base — GitLab complete suite", () => {
  test.beforeEach(async ({ page }) => {
    page.on("dialog", (d) => d.accept());
  });

  test("home: sidebar, search, and category grid", async ({ page }) => {
    const kb = new KnowledgeBasePage(page);
    await kb.gotoHome();
    await expect(page.getByRole("navigation", { name: /knowledge base categories/i })).toBeVisible();
    await expect(page.getByTestId("kb-search")).toBeVisible();
    await expect(page.locator(".gitlab-kb__category-card").first()).toBeVisible();
  });

  test("create category, edit article, save, version history, publish", async ({ page }) => {
    const kb = new KnowledgeBasePage(page);
    const suffix = uniqueSuffix();
    const categoryName = `KB Complete ${suffix}`;
    const title = `Article ${suffix}`;
    const body = `Body content ${suffix} with enough text for search indexing.`;

    await kb.gotoHome();
    await kb.createCategory(categoryName);

    if (page.url().includes("/kb/category/")) {
      await kb.newArticle();
    }

    await kb.enterEditMode();
    await kb.fillTitle(title);
    await kb.fillBody(body);
    await kb.saveArticle();
    await kb.expectVersionHistoryVisible();

    await kb.saveArticle();
    await expect(page.getByTestId("kb-version-row").first()).toBeVisible({ timeout: 15_000 });

    await kb.publishArticle();
    await expect(page.getByTestId("kb-article-publish")).toContainText(/unpublish/i);
  });

  test("search surfaces matching article after publish", async ({ page, playwright }) => {
    const kb = new KnowledgeBasePage(page);
    const suffix = uniqueSuffix();
    const categoryName = `KB Search ${suffix}`;
    const title = `Searchable topic alpha ${suffix}`;
    const origin = getSiteOrigin(test.info());

    await kb.gotoHome();
    await kb.createCategory(categoryName);
    if (page.url().includes("/kb/category/")) {
      await kb.newArticle();
    }
    await kb.enterEditMode();
    await kb.fillTitle(title);
    await kb.fillBody(`Unique keyword zeta-${suffix} for knowledge search.`);
    await kb.saveArticle();
    await kb.publishArticle();

    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });
    await callMethod(request, origin, "helpdesk.api.knowledge_base.get_categories");
    await rebuildKbSearchIndex(request, origin);
    await waitForArticleSearch(request, origin, `zeta-${suffix}`);
    await request.dispose();

    await kb.goOverviewFromBreadcrumb();
    await kb.search(`zeta-${suffix}`);
    await expect(page.locator(".gitlab-kb__search-hit").first()).toBeVisible({
      timeout: 30_000,
    });
  });

  test("portal knowledge base uses GitLab layout", async ({ page }) => {
    await page.goto("portal/kb");
    await expect(page.getByText(/help articles|knowledge base/i).first()).toBeVisible({
      timeout: 20_000,
    });
    await expect(page.getByTestId("kb-search")).toBeVisible();
  });

  test("ticket create shows related articles from title", async ({ page, playwright }) => {
    const origin = getSiteOrigin(test.info());
    const suffix = uniqueSuffix();
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });
    const created = await callMethod<{ article: string }>(
      request,
      origin,
      "helpdesk.api.knowledge_base.create_category",
      { title: `KB Ticket Link ${suffix}` }
    );
    await callMethod(request, origin, "helpdesk.api.knowledge_base.save_article", {
      name: created.article,
      doc: {
        title: `Password reset guide ${suffix}`,
        content: "<p>Steps to reset your password in the portal.</p>",
        status: "Published",
      },
    });
    await rebuildKbSearchIndex(request, origin);
    await waitForArticleSearch(request, origin, `password reset ${suffix}`);
    await request.dispose();

    await page.goto("tickets/new");
    await expect(page.getByLabel(/^title$/i)).toBeVisible({ timeout: 20_000 });
    await page.getByLabel(/^title$/i).fill(`password reset ${suffix}`);
    await expect(page.getByText(/related articles/i)).toBeVisible({ timeout: 25_000 });
  });

  test("validation: empty category name does not navigate away", async ({ page }) => {
    const kb = new KnowledgeBasePage(page);
    await kb.gotoHome();
    await kb.fillCategoryName("   ");
    await page.getByTestId("kb-add-category").click();
    await expect(page).toHaveURL(/\/kb\/?$/);
  });
});
