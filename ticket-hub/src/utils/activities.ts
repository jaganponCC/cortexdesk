export type ActivityKind = "ticket" | "comment" | "email" | "history" | "call";

export interface TimelineItem {
  key: string;
  kind: ActivityKind;
  creation: string;
  title: string;
  body: string;
  bodyHtml?: string;
  chipLabel: string;
  actor?: string;
  attachments?: Array<{ name?: string; file_name: string; file_url: string }>;
  raw?: Record<string, unknown>;
}

export interface TicketActivitiesPayload {
  comments?: Array<Record<string, unknown>>;
  communications?: Array<Record<string, unknown>>;
  history?: Array<Record<string, unknown>>;
  calls?: Array<Record<string, unknown>>;
}

export interface TicketSummary {
  description?: string;
  raised_by?: string;
  creation: string;
  subject?: string;
}

function actorName(row: Record<string, unknown>, fallback = "System"): string {
  const user = row.user as Record<string, unknown> | undefined;
  if (user?.full_name) return String(user.full_name);
  if (user?.name) return String(user.name);
  if (row.commented_by) return String(row.commented_by);
  if (row.owner) return String(row.owner);
  if (row.sender) return String(row.sender);
  return fallback;
}

function stripHtml(html: string): string {
  const el = document.createElement("div");
  el.innerHTML = html;
  return el.textContent || el.innerText || "";
}

function historyChipLabel(action: string): string {
  const lower = action.toLowerCase();
  if (lower.includes("created this ticket")) return "Ticket created";
  if (lower.includes("set status") || lower.includes("cleared status")) return "Status update";
  if (lower.includes("assigned") || lower.includes("unassigned")) return "Assignment";
  return "Activity";
}

function formatHistoryAction(action: string, actor: string): string {
  let text = action;
  if (actor && text.includes(actor)) {
    text = text.replace(actor, "themselves");
  }
  return text;
}

export function buildTimeline(
  payload: TicketActivitiesPayload,
  _ticket?: TicketSummary
): TimelineItem[] {
  const items: TimelineItem[] = [];

  for (const c of payload.communications || []) {
    const content = String(c.content || "");
    const received = c.sent_or_received === "Received";
    const actor = actorName(c, String(c.sender || "Unknown"));
    items.push({
      key: `email-${c.name}`,
      kind: received ? "ticket" : "email",
      creation: String(c.creation || c.communication_date),
      title: actor,
      body: stripHtml(content),
      bodyHtml: content,
      chipLabel: received ? "Customer message" : "Comment",
      actor,
      attachments: Array.isArray(c.attachments) ? c.attachments : [],
      raw: c,
    });
  }

  for (const c of payload.comments || []) {
    const content = String(c.content || "");
    items.push({
      key: `comment-${c.name}`,
      kind: "comment",
      creation: String(c.creation),
      title: actorName(c),
      body: stripHtml(content),
      bodyHtml: content,
      chipLabel: "Internal note",
      actor: actorName(c),
      attachments: Array.isArray(c.attachments) ? c.attachments : [],
      raw: c,
    });
  }

  for (const h of payload.history || []) {
    const action = String(h.action || "Updated ticket");
    const actor = actorName(h);
    items.push({
      key: `history-${h.name}`,
      kind: "history",
      creation: String(h.creation),
      title: actor,
      body: formatHistoryAction(action, actor),
      chipLabel: historyChipLabel(action),
      actor,
      raw: h,
    });
  }

  for (const c of payload.calls || []) {
    items.push({
      key: `call-${c.name}`,
      kind: "call",
      creation: String(c.creation),
      title: "Call",
      body: String(c.note || c.type || "Phone call"),
      chipLabel: "Call",
      actor: actorName(c),
      raw: c,
    });
  }

  return items.sort(
    (a, b) => new Date(a.creation).getTime() - new Date(b.creation).getTime()
  );
}
