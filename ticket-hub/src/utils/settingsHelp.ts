export interface SettingsHelpEntry {
  title: string;
  summary: string;
  example?: string;
}

const HELP: Record<string, SettingsHelpEntry> = {
  "/settings/profile": {
    title: "Your personal profile",
    summary:
      "Update your name, photo, phone, languages, and password. These details apply to your user account across all organisations you belong to.",
    example: "Phone: +64 21 123 4567 · Languages: English, Māori",
  },
  "/settings/general": {
    title: "Site-wide defaults",
    summary:
      "Branding, default ticket values, and global behaviour for this Helpdesk site. Changes here affect new tickets and the customer portal. Project membership is managed under Projects — not here.",
    example: "Default priority: Medium · Default status: Open · Brand name: Acme Support",
  },
  "/settings/organisation": {
    title: "Organisation registration & billing",
    summary:
      "Legal and invoicing details for the active workspace. Used on registration records and admin reference. Members can use any email address — there is no domain restriction.",
    example:
      "Organisation name: Acme Services Ltd · NZBN: 9429040000000 · Invoicing email: accounts@example.co.nz",
  },
  "/settings/member-roles": {
    title: "Custom member roles",
    summary:
      "Define role labels shown on the Members page (Admin, Technician, User). Each role maps to a permission tier that controls what people can do in CortexDesk.",
    example: "Role name: Senior Technician · Permission tier: Technician (Developer)",
  },
  "/settings/member-profile-fields": {
    title: "Member profile fields",
    summary:
      "Optional extra fields for organisation members (staff type, position, department, etc.). Control whether each field appears when creating a member, in the list, or on the profile dialog.",
    example: "Staff type · Position · Show in members list: Yes",
  },
  "/settings/agents": {
    title: "Helpdesk administrators",
    summary:
      "One row per person. Organisations lists each workspace they belong to; Active toggles membership separately per organisation.",
    example: "Jane Admin · Organisations: Fire Control, Acme Corp · Active per org",
  },
  "/members": {
    title: "Organisation members",
    summary:
      "People who belong to this organisation. Create users with any email address (contractors included). Assign a role and optionally add them to a project.",
    example: "jane.contractor@gmail.com · Role: Technician · Project: General",
  },
  "/settings/statuses": {
    title: "Ticket statuses",
    summary:
      "Workflow states for tickets in this organisation (Open, In progress, Resolved, etc.). Global statuses apply everywhere; org-specific ones appear only in this workspace.",
    example: "Add status: Waiting on customer · Category: Paused · Colour: Amber",
  },
  "/settings/priorities": {
    title: "Ticket priorities",
    summary:
      "How urgent tickets are (Low, Medium, High). Used on create and list views. Org-specific priorities override the global list for this workspace.",
    example: "Priority: Urgent · Integer value: 4 (higher = more urgent)",
  },
  "/settings/ticket-types": {
    title: "Types of issue",
    summary:
      "Categories such as Bug, Feature, or Question. Agents pick a type when creating or editing a ticket.",
    example: "Type: Service request · Description: Non-emergency maintenance visit",
  },
  "/settings/ticket-form-fields": {
    title: "Custom ticket form fields",
    summary:
      "Add extra fields to the ticket create and detail forms for this organisation (text, select, date, etc.).",
    example: "Field: Site location · Type: Data · Show on create: Yes · Mandatory: No",
  },
  "/settings/issue-fields": {
    title: "Built-in issue fields",
    summary:
      "Control visibility of standard fields (assignee, watchers, dates) on ticket create and detail screens.",
    example: "Show assignee on create: Yes · Show watchers on detail: Yes",
  },
  "/settings/saved-replies": {
    title: "Broadcast / saved replies",
    summary:
      "Canned responses agents can insert into ticket replies. Scope replies to this organisation or share globally.",
    example: "Title: Acknowledgement · Message: Thanks, we have received your request…",
  },
  "/settings/sla": {
    title: "SLA policies",
    summary:
      "Define response and resolution time targets by priority or ticket type. SLAs drive due dates and breach alerts.",
    example: "Policy: Standard · Priority: High · Response: 4 hours · Resolution: 24 hours",
  },
  "/settings/sla-escalation": {
    title: "SLA escalation",
    summary:
      "Actions when an SLA is about to breach or has breached (notify managers, change priority, etc.).",
    example: "When 80% of resolution time elapsed → notify assignee and team lead",
  },
  "/settings/holidays": {
    title: "Holiday list",
    summary:
      "Dates when SLAs are paused (public holidays, company shutdown). Add each date once per calendar year.",
    example: "25 Dec 2026 · Christmas Day · Applies to all SLA policies",
  },
  "/settings/assignment-rules": {
    title: "Assignment rules",
    summary:
      "Automatically assign new tickets to agents or round-robin groups based on conditions (project, type, priority).",
    example: "If project = General and type = Emergency → assign to on-call agent",
  },
  "/settings/webhooks": {
    title: "Ticket webhooks",
    summary:
      "Send HTTP POST notifications to external systems when tickets are created or updated in this workspace.",
    example: "URL: https://api.example.com/tickets · Events: Create, Status change",
  },
  "/settings/automations": {
    title: "Ticket automations",
    summary:
      "If-this-then-that rules on ticket events (create, update, assign). Use for notifications or field updates.",
    example: "When status changes to Resolved → send email to customer",
  },
  "/settings/field-dependencies": {
    title: "Field dependencies",
    summary:
      "Show or hide ticket fields based on other field values (e.g. show custom field only when type = Bug).",
    example: "When Type = Warranty → show field Warranty expiry date",
  },
  "/settings/email-accounts": {
    title: "Email accounts",
    summary:
      "Incoming and outgoing mail for tickets. Connect a support inbox so emails become tickets and replies go to customers.",
    example: "support@yourcompany.co.nz · IMAP incoming · SMTP outgoing",
  },
  "/settings/email-notifications": {
    title: "Email notifications",
    summary:
      "Choose which automated emails are sent (new ticket, assignment, acknowledgement). Turn templates on or off per event.",
    example: "Enable: New ticket (agents) · Assignment · Customer acknowledgement",
  },
  "/settings/telephony": {
    title: "Telephony",
    summary:
      "Phone integration settings for call logging and click-to-call. Requires telephony app configuration on the server.",
    example: "Link incoming calls to contacts and optionally create tickets from missed calls",
  },
};

export function getSettingsHelp(path: string): SettingsHelpEntry | null {
  if (HELP[path]) return HELP[path];
  for (const [key, entry] of Object.entries(HELP)) {
    if (path.startsWith(`${key}/`)) return entry;
  }
  return null;
}
