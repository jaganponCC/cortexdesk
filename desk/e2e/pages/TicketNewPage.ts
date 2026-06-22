import type { Page } from "@playwright/test";
import type { TicketPriority } from "../fixtures/tickets";
import { BasePage } from "./BasePage";

export class TicketNewPage extends BasePage {
  constructor(page: Page) {
    super(page);
  }

  async goto() {
    await this.page.goto("/tickets/new");
    await this.byTestId("ticket-new-subject").waitFor({ state: "visible" });
  }

  async fillSubject(subject: string) {
    await this.byTestId("ticket-new-subject").fill(subject);
  }

  async selectPriority(priority: TicketPriority) {
    await this.page.getByText("Priority", { exact: false }).locator("..").getByRole("button").click();
    await this.page.getByRole("option", { name: priority }).click();
  }

  async fillDescription(text: string) {
    const editor = this.page.locator(".ProseMirror, [contenteditable='true']").first();
    await editor.click();
    await editor.fill(text);
  }

  async submit() {
    await this.byTestId("ticket-new-submit").click();
    await this.byTestId("ticket-status-button").waitFor({ state: "visible" });
  }

  async createTicket(options: {
    subject: string;
    description?: string;
    priority?: TicketPriority;
  }) {
    await this.fillSubject(options.subject);
    if (options.priority) {
      await this.selectPriority(options.priority);
    }
    if (options.description) {
      await this.fillDescription(options.description);
    }
    await this.submit();
  }
}
