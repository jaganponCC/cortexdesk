import type { Page } from "@playwright/test";

export class LoginPage {
  constructor(private readonly page: Page) {}

  async goto(origin: string) {
    await this.page.goto(`${origin}/login?redirect-to=/ticket_hub/`);
  }

  emailInput() {
    return this.page.getByRole("textbox", { name: /email/i }).first();
  }

  passwordInput() {
    return this.page.locator("#login_password, input[type='password']").first();
  }

  submitButton() {
    return this.page.getByRole("button", { name: /login|sign in/i }).first();
  }

  async login(email: string, password: string) {
    await this.emailInput().fill(email);
    await this.passwordInput().fill(password);
    await this.submitButton().click();
  }
}
