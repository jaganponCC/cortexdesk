export const slaEscalationEmailExpectations = {
  subjectFragment: "SLA",
  recipientDomains: ["example.com"],
  bodyFragments: ["response", "deadline", "ticket"],
};

export const customerCommentEmailExpectations = {
  subjectFragment: "E2E Lifecycle Ticket",
  senderContains: "helpdesk",
};
