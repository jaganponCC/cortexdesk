import type { APIRequestContext } from "@playwright/test";

export type MailpitMessage = {
  ID: string;
  Subject: string;
  To: { Address: string; Name: string }[];
  Text?: string;
  HTML?: string;
};

export class MailpitClient {
  constructor(
    private readonly request: APIRequestContext,
    private readonly baseUrl: string
  ) {}

  async listMessages(): Promise<MailpitMessage[]> {
    const response = await this.request.get(`${this.baseUrl}/api/v1/messages`);
    if (!response.ok()) {
      return [];
    }
    const data = await response.json();
    return data.messages ?? [];
  }

  async waitForMessage(
    predicate: (message: MailpitMessage) => boolean,
    timeoutMs = 20_000
  ): Promise<MailpitMessage> {
    const started = Date.now();
    while (Date.now() - started < timeoutMs) {
      const messages = await this.listMessages();
      const hit = messages.find(predicate);
      if (hit) {
        return hit;
      }
      await new Promise((resolve) => setTimeout(resolve, 1_000));
    }
    throw new Error("Timed out waiting for Mailpit message");
  }

  async deleteAll() {
    await this.request.delete(`${this.baseUrl}/api/v1/messages`);
  }
}
