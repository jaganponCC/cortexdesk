/** User-facing Helpdesk role labels — backend values unchanged. */

export type HelpdeskRoleKey = "Agent" | "Agent Manager" | "System Manager" | "Guest";

export function helpdeskRoleLabel(role: HelpdeskRoleKey | string | null | undefined): string {
  switch (role) {
    case "Agent":
      return "Admin";
    case "Agent Manager":
      return "Manager";
    case "System Manager":
      return "System admin";
    case "Guest":
      return "Guest";
    default:
      return role || "";
  }
}

/** Map display label from session API back to backend role key. */
export function helpdeskRoleKeyFromLabel(label: string | null | undefined): string | null {
  switch (label) {
    case "Admin":
      return "Agent";
    case "Manager":
      return "Agent Manager";
    case "System admin":
      return "System Manager";
    case "Guest":
      return "Guest";
    default:
      return label || null;
  }
}
