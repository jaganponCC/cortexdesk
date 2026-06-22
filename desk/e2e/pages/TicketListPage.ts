import type { Page } from "@playwright/test";
import { BasePage } from "./BasePage";

export class TicketListPage extends BasePage {
  constructor(page: Page) {
    super(page);
  }

  async goto() {
    await this.page.goto("/tickets");
    await this.waitForLoadingToFinish();
  }

  async openNewTicket() {
    await this.page.getByRole("link", { name: /new ticket|create/i }).first().click();
    await this.byTestId("ticket-new-subject").waitFor({ state: "visible" });
  }

  async openTicketBySubject(subject: string) {
    await this.page.getByRole("row", { name: new RegExp(subject, "i") }).first().click();
    await this.byTestId("ticket-status-button").waitFor({ state: "visible" });
  }
}
