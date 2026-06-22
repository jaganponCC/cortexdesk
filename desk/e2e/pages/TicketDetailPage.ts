import type { Page } from "@playwright/test";
import { BasePage } from "./BasePage";

export class TicketDetailPage extends BasePage {
  constructor(page: Page) {
    super(page);
  }

  async goto(ticketId: string) {
    await this.page.goto(`/tickets/${ticketId}`);
    await this.byTestId("ticket-status-button").waitFor({ state: "visible" });
  }

  async changeStatus(statusLabel: string) {
    await this.byTestId("ticket-status-button").click();
    await this.page.getByRole("menuitem", { name: statusLabel }).click();
    await this.page
      .getByTestId("ticket-status-button")
      .filter({ hasText: statusLabel })
      .waitFor({ state: "visible" });
  }

  async openDetailsTab() {
    await this.page.getByRole("tab", { name: /details/i }).click();
    await this.byTestId("ticket-resolution-details").waitFor({ state: "visible" });
  }

  async setResolutionDetails(text: string) {
    await this.openDetailsTab();
    await this.byTestId("ticket-resolution-details").fill(text);
    await this.byTestId("ticket-details-save").click();
    await this.waitForLoadingToFinish();
  }

  async setPriority(priority: string) {
    await this.openDetailsTab();
    const priorityField = this.page.locator("#priority, [id='priority']").first();
    await priorityField.click();
    await this.page.getByRole("option", { name: priority }).click();
    await this.byTestId("ticket-details-save").click();
  }

  async addComment(text: string, internal = false) {
    const editor = this.page.locator(".ProseMirror, [contenteditable='true']").first();
    await editor.click();
    await editor.fill(text);
    if (internal) {
      await this.page.getByLabel(/internal/i).check().catch(() => {});
    }
    await this.page.getByRole("button", { name: /send|reply|comment/i }).first().click();
    await this.page.getByText(text).first().waitFor({ state: "visible" });
  }

  async openMergeModal() {
    await this.page.getByRole("button", { name: /more/i }).click();
    await this.page.getByRole("menuitem", { name: /merge/i }).click();
    await this.byTestId("ticket-merge-modal").waitFor({ state: "visible" });
  }

  async mergeWithTicket(targetTicketId: string) {
    await this.openMergeModal();
    await this.page.getByPlaceholder(/select ticket/i).fill(targetTicketId);
    await this.page.getByText(`#${targetTicketId}`, { exact: false }).first().click();
    await this.byTestId("ticket-merge-confirm").click();
    await this.waitForToast(/merged successfully/i);
  }

  async expectStatus(statusLabel: string) {
    await this.byTestId("ticket-status-button").filter({ hasText: statusLabel }).waitFor();
  }
}
