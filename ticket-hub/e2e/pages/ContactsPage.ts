import type { Page } from "@playwright/test";

export class ContactsPage {
  constructor(private readonly page: Page) {}

  async goto() {
    await this.page.goto("contacts");
    await this.page.getByText(/^contacts$/i).first().waitFor();
  }

  async createContact(input: { firstName: string; email: string; mobile?: string }) {
    await this.page.getByRole("button", { name: /new contact/i }).click();
    await this.page.getByLabel(/first name/i).fill(input.firstName);
    await this.page.getByLabel(/^email$/i).fill(input.email);
    if (input.mobile) {
      await this.page.getByLabel(/mobile/i).fill(input.mobile);
    }
    await this.page.getByRole("button", { name: /^create$/i }).click();
    await this.page.getByText(input.email).waitFor({ state: "visible", timeout: 30_000 });
  }
}
