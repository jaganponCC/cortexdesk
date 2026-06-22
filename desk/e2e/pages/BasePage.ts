import type { Locator, Page } from "@playwright/test";

export class BasePage {
  constructor(protected readonly page: Page) {}

  async waitForToast(text: string | RegExp) {
    const toast = this.page.locator('[data-testid="toast"], .toast, [role="status"]');
    await toast.filter({ hasText: text }).first().waitFor({ state: "visible" });
  }

  async waitForLoadingToFinish() {
    const spinner = this.page.locator(
      '[data-testid="loading-indicator"], .animate-spin, [aria-busy="true"]'
    );
    if (await spinner.count()) {
      await spinner.first().waitFor({ state: "hidden", timeout: 30_000 }).catch(() => {});
    }
  }

  protected byTestId(id: string): Locator {
    return this.page.getByTestId(id);
  }
}
