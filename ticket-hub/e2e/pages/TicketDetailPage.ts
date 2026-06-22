import type { Page } from "@playwright/test";
import { fillRichText, pickVuetifySelect } from "../helpers/vuetify";

export class TicketDetailPage {
  constructor(private readonly page: Page) {}

  async goto(ticketId: string) {
    await this.page.goto(`tickets/${ticketId}`);
    await this.page.getByRole("heading", { level: 1 }).waitFor({ state: "visible" });
  }

  async expectSubject(subject: string) {
    await this.page.getByRole("heading", { level: 1 }).filter({ hasText: subject }).waitFor();
  }

  async applyChanges(input: { status?: string; priority?: string }) {
    if (input.status) {
      await pickVuetifySelect(this.page, /^status$/i, input.status);
    }
    if (input.priority) {
      await pickVuetifySelect(this.page, /^priority$/i, input.priority);
    }
    await this.page.getByRole("button", { name: /apply ticket changes/i }).click();
  }

  async sendInternalNote(text: string) {
    await this.page.getByRole("button", { name: /internal notes/i }).click();
    await fillRichText(this.page, text);
    await this.page.getByRole("button", { name: /save internal note/i }).click();
  }

  async sendComment(text: string) {
    await this.page.getByRole("button", { name: /^comments$/i }).click();
    await fillRichText(this.page, text);
    await this.page.getByRole("button", { name: /send comment/i }).click();
  }

  async assignAgent(agentLabel?: string) {
    const panel = this.page.locator(".ticket-context-panel");
    await pickVuetifySelect(this.page, /add assignee/i, agentLabel, panel);
    await panel.getByRole("button", { name: /^assign$/i }).click();
  }

  async unassignFirstAssignee() {
    const chip = this.page.locator(".ticket-context-panel .v-chip").first();
    await chip.locator('[aria-label="Close"]').click();
  }

  async closeTicket() {
    await this.page.getByRole("button", { name: /close ticket/i }).click();
  }

  async expectActivityContains(text: string) {
    await this.page.getByText(text).first().waitFor({ state: "visible", timeout: 30_000 });
  }
}
