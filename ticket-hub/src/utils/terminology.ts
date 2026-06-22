/** User-facing labels — backend role values (Agent, Agent Manager, etc.) stay unchanged. */

export const ADMINS_NAV = "Admins";
export const INVITE_ADMINS_NAV = "Invite admins";
export const STATUS_ADMIN_LABEL = "Admin label";

export function helpdeskRoleLabel(role: string | null | undefined): string {
  switch (role) {
    case "Agent":
      return "Admin";
    case "Manager":
    case "Agent Manager":
      return "Manager";
    case "System Manager":
      return "System admin";
    case "HD Super Admin":
      return "Super admin";
    default:
      return role || "";
  }
}

export function helpdeskRoleOptions() {
  return [
    { title: "Admin", value: "Agent" as const },
    { title: "Manager", value: "Manager" as const },
  ];
}

export function inviteRoleOptions() {
  return [
    { title: "Admin", value: "Agent" },
    { title: "Manager", value: "Agent Manager" },
    { title: "Super admin", value: "HD Super Admin" },
    { title: "System admin", value: "System Manager" },
  ];
}

export function emailNotificationLabel(key: string): string {
  const labels: Record<string, string> = {
    share_feedback: "Share feedback",
    acknowledgement: "Acknowledgement",
    reply_to_agents: "Reply to admins",
    reply_via_agent: "Reply via admin",
    new_ticket_to_agent: "New ticket to admin",
    assignment_to_agent: "Assignment to admin",
    ticket_update: "Ticket update",
  };
  return labels[key] || key.replace(/_/g, " ");
}
