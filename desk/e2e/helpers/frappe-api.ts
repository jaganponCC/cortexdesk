import type { APIRequestContext } from "@playwright/test";

export type FrappeMethodResponse<T> = {
  message: T;
};

export class FrappeApi {
  constructor(
    private readonly request: APIRequestContext,
    private readonly origin: string
  ) {}

  private async call<T>(
    method: string,
    args: Record<string, unknown> = {}
  ): Promise<T> {
    const response = await this.request.post(
      `${this.origin}/api/method/${method}`,
      {
        form: Object.fromEntries(
          Object.entries(args).map(([key, value]) => [
            key,
            typeof value === "object" ? JSON.stringify(value) : String(value),
          ])
        ),
        failOnStatusCode: false,
      }
    );

    const body = await response.json();
    if (!response.ok() || body.exc_type) {
      throw new Error(
        `Frappe API ${method} failed (${response.status()}): ${JSON.stringify(body)}`
      );
    }
    return body.message as T;
  }

  async getSlaEscalationSettings() {
    return this.call<{
      enable_sla_escalation: boolean;
      sla_escalation_lead_time_minutes: number;
      recipients: { email: string; recipient_name: string }[];
    }>("helpdesk.api.settings.sla_escalation.get_settings");
  }

  async updateSlaEscalationSettings(payload: {
    enable_sla_escalation: number;
    sla_escalation_lead_time_minutes: number;
    recipients: { email: string; recipient_name?: string }[];
  }) {
    return this.call("helpdesk.api.settings.sla_escalation.update_settings", payload);
  }

  async snapshotSlaSettings() {
    return this.call("helpdesk.api.e2e_support.snapshot_sla_escalation_settings");
  }

  async restoreSlaSettings(snapshot: unknown) {
    return this.call("helpdesk.api.e2e_support.restore_sla_escalation_settings", {
      snapshot,
    });
  }

  async seedEscalationTicket(options: {
    subject?: string;
    deadline_minutes_from_now?: number;
    status_category?: string;
    mark_addressed?: number;
    base_now?: string;
  }) {
    return this.call<{
      name: string;
      response_by: string;
      status_category: string;
      sla_escalation_email_sent: number;
    }>("helpdesk.api.e2e_support.seed_escalation_ticket", options);
  }

  async runSlaEscalationJob(mockNow?: string) {
    return this.call("helpdesk.api.e2e_support.run_sla_escalation_job", {
      mock_now: mockNow ?? "",
    });
  }

  async getTicketSlaState(ticketName: string) {
    return this.call("helpdesk.api.e2e_support.get_ticket_sla_state", {
      ticket_name: ticketName,
    });
  }

  async countQueuedEmails(referenceName: string, subjectContains = "") {
    return this.call<{ count: number; rows: unknown[] }>(
      "helpdesk.api.e2e_support.count_queued_emails",
      {
        reference_doctype: "HD Ticket",
        reference_name: referenceName,
        subject_contains: subjectContains,
      }
    );
  }

  async markTicketAddressed(ticketName: string) {
    return this.call("helpdesk.api.e2e_support.mark_ticket_addressed", {
      ticket_name: ticketName,
    });
  }

  async cleanupTicket(ticketName: string) {
    return this.call("helpdesk.api.e2e_support.cleanup_e2e_ticket", {
      ticket_name: ticketName,
    });
  }
}

export function getApiOrigin(baseURL: string): string {
  return baseURL.replace(/\/helpdesk\/?$/, "");
}
