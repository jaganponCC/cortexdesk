export const defaultSlaEscalationSettings = {
  enable_sla_escalation: 1,
  sla_escalation_lead_time_minutes: 120,
  recipients: [
    { email: "authority.primary@example.com", recipient_name: "Primary Authority" },
    { email: "authority.secondary@example.com", recipient_name: "Secondary Authority" },
  ],
} as const;

export const zeroHourBufferSettings = {
  enable_sla_escalation: 1,
  sla_escalation_lead_time_minutes: 0,
  recipients: [{ email: "authority.zero@example.com", recipient_name: "Zero Buffer" }],
} as const;

export const immediateEscalationSettings = {
  enable_sla_escalation: 1,
  sla_escalation_lead_time_minutes: 120,
  recipients: [{ email: "authority.immediate@example.com", recipient_name: "Immediate" }],
} as const;

export const invalidRecipientPayload = {
  enable_sla_escalation: 1,
  sla_escalation_lead_time_minutes: 120,
  recipients: [
    { email: "not-an-email", recipient_name: "Bad" },
    { email: "valid@example.com", recipient_name: "Good" },
  ],
};
