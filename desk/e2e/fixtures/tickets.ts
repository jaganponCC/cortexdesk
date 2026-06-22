export type TicketPriority = "Low" | "Medium" | "High" | "Urgent";

export const newTicketPayload = {
  subject: "E2E Lifecycle Ticket",
  description: "<p>Automated lifecycle test ticket body.</p>",
  priority: "Medium" as TicketPriority,
};

export const duplicateTicketA = {
  subject: "E2E Merge Primary",
  description: "<p>Primary merge candidate.</p>",
  priority: "Low" as TicketPriority,
};

export const duplicateTicketB = {
  subject: "E2E Merge Duplicate",
  description: "<p>Duplicate merge candidate.</p>",
  priority: "Low" as TicketPriority,
};

export const slaTriggerTicket = {
  subject: "E2E SLA Trigger Ticket",
  deadlineMinutesFromNow: 180,
  leadTimeMinutes: 120,
};

export const incomingEmailFixture = {
  sender: "customer@example.com",
  subject: "Re: E2E Lifecycle Ticket",
  body: "Reply from customer via email integration test.",
};
