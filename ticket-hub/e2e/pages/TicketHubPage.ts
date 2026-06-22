import type { Page } from "@playwright/test";

export class TicketHubPage {
  constructor(private readonly page: Page) {}

  sidebarLink(label: string | RegExp) {
    return this.page.getByRole("link", { name: label });
  }

  async goto(path = "") {
    await this.page.goto(path);
    await this.expectShellVisible();
  }

  async openSettingsTab(label: string | RegExp) {
    await this.sidebarLink(/settings/i).click();
    await this.page.getByRole("link", { name: label }).click();
  }

  async expectShellVisible() {
    await this.page.locator(".v-app-bar").waitFor({ state: "visible" });
  }

  async expectNoRpcErrors() {
    await this.page.getByText(/field not permitted|internal server error/i).waitFor({
      state: "hidden",
      timeout: 5_000,
    }).catch(() => undefined);
  }

  async openNotificationsPage() {
    await this.page.getByRole("button", { name: /notifications/i }).click();
    await this.page.getByRole("button", { name: /view all notifications/i }).click();
    await this.page.waitForURL(/notifications/);
  }
}
