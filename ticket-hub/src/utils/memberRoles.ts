export type MemberRoleValue = "Agent" | "Developer" | "Customer";

export const DEFAULT_MEMBER_ROLE: MemberRoleValue = "Customer";

export function memberRoleOptions() {
  return [
    { title: "Admin", value: "Agent" as MemberRoleValue },
    { title: "Technician", value: "Developer" as MemberRoleValue },
    { title: "User", value: "Customer" as MemberRoleValue },
  ];
}

export function memberRoleLabel(role: string | undefined | null): string {
  switch (role) {
    case "Agent":
      return "Admin";
    case "Developer":
      return "Technician";
    case "Customer":
      return "User";
    default:
      return role || "";
  }
}
