import type { Page, Locator } from "@playwright/test";
import { expect } from "@playwright/test";

export class KnowledgeBasePage {
  constructor(private readonly page: Page) {}

  /** Vuetify puts data-testid on the wrapper; target the inner input. */
  private fieldInput(testId: string): Locator {
    return this.page.getByTestId(testId).locator("input");
  }

  async gotoHome() {
    await this.page.goto("kb");
    await expect(this.page.getByTestId("kb-home")).toBeVisible({ timeout: 30_000 });
  }

  async createCategory(name: string) {
    await this.fillCategoryName(name);
    await this.page.getByTestId("kb-add-category").click();
    await expect(this.page).toHaveURL(/\/kb\/(articles|category)\//, { timeout: 30_000 });
  }

  async fillCategoryName(name: string) {
    await this.fieldInput("kb-category-name-input").fill(name);
  }

  async openCategoryFromSidebar(categoryName: string) {
    await this.page.getByRole("button", { name: new RegExp(categoryName, "i") }).click();
    await expect(this.page).toHaveURL(/\/kb\/category\//, { timeout: 15_000 });
  }

  async openCategoryFromGrid(categoryName: string) {
    await this.page.locator(".gitlab-kb__category-card").filter({ hasText: categoryName }).click();
    await expect(this.page).toHaveURL(/\/kb\/category\//, { timeout: 15_000 });
  }

  async goOverviewFromBreadcrumb() {
    await this.page.getByRole("button", { name: /^knowledge base$/i }).click();
    await expect(this.page).toHaveURL(/\/kb\/?$/, { timeout: 15_000 });
  }

  async newArticle() {
    await this.page.getByTestId("kb-new-article").click();
    await expect(this.page).toHaveURL(/\/kb\/articles\//, { timeout: 30_000 });
  }

  async fillTitle(title: string) {
    const field = this.page.getByTestId("kb-article-title");
    if (await field.isVisible().catch(() => false)) {
      await field.locator("input").fill(title);
      return;
    }
    await this.page.getByLabel(/^title$/i).fill(title);
  }

  async fillBody(text: string) {
    const editor = this.page.locator(".ProseMirror").first();
    await editor.click();
    await editor.fill(text);
  }

  async saveArticle() {
    const save = this.page.waitForResponse(
      (r) => r.url().includes("save_article") && r.ok(),
      { timeout: 30_000 }
    );
    await this.page.getByTestId("kb-article-save").click();
    await save;
    await expect(this.page.getByText(/article saved/i)).toBeVisible({ timeout: 15_000 });
  }

  async publishArticle() {
    await this.page.getByTestId("kb-article-publish").click();
    await expect(this.page.getByTestId("kb-article-publish")).toContainText(/unpublish/i, {
      timeout: 15_000,
    });
  }

  async enterEditMode() {
    const edit = this.page.getByTestId("kb-article-edit");
    if (await edit.isVisible().catch(() => false)) {
      await edit.click();
    }
  }

  async deleteArticleConfirm() {
    await this.page.getByTestId("kb-article-delete").click();
    await this.page.getByRole("dialog").getByRole("button", { name: /^delete$/i }).click();
  }

  async deleteCategoryConfirm() {
    await this.page.getByTestId("kb-delete-category").click();
    await this.page.getByRole("dialog").getByRole("button", { name: /^delete$/i }).click();
  }

  async search(query: string) {
    await this.fieldInput("kb-search").fill(query);
  }

  async expectVersionHistoryVisible() {
    await expect(this.page.getByTestId("kb-version-history")).toBeVisible({ timeout: 15_000 });
  }
}
