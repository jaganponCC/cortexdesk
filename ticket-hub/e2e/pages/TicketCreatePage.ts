import type { Page } from "@playwright/test";
import { pickVuetifySelect } from "../helpers/vuetify";

export class TicketCreatePage {
  constructor(private readonly page: Page) {}

  async goto() {
    await this.page.goto("tickets/new");
    await this.page.getByLabel(/subject/i).waitFor({ state: "visible" });
  }

  async fillForm(input: {
    subject: string;
    description: string;
    project?: string;
    priority?: string;
    ticketType?: string;
  }) {
    await this.page.getByLabel(/subject/i).fill(input.subject);
    await this.page.getByLabel(/description/i).fill(input.description);

    const projectValue = await this.page.getByLabel(/^project$/i).inputValue().catch(() => "");
    if (!projectValue) {
      await pickVuetifySelect(this.page, /^project$/i, input.project);
    }

    const typeValue = await this.page.getByLabel(/type of issue/i).inputValue().catch(() => "");
    if (!typeValue) {
      await pickVuetifySelect(this.page, /type of issue/i, input.ticketType);
    }

    const priorityValue = await this.page.getByLabel(/^priority$/i).inputValue().catch(() => "");
    if (input.priority && priorityValue !== input.priority) {
      await pickVuetifySelect(this.page, /^priority$/i, input.priority);
    }
  }

  async submit() {
    await this.page.getByRole("button", { name: /create ticket/i }).click();
    await this.page.waitForURL(/\/tickets\/\d+/, { timeout: 60_000 });
  }
}
