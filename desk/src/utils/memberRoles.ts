import { __ } from "@/translation";

/** Stored on CC Project / CC Organization member rows — do not change values. */
export type MemberRoleValue = "Agent" | "Developer" | "Customer";

export const DEFAULT_MEMBER_ROLE: MemberRoleValue = "Customer";

/** Select options: UI label → backend member_role value. */
export function memberRoleOptions() {
  return [
    { label: __("Admin"), value: "Agent" as MemberRoleValue },
    { label: __("Technician"), value: "Developer" as MemberRoleValue },
    { label: __("User"), value: "Customer" as MemberRoleValue },
  ];
}

/** Display label for a stored member_role value. */
export function memberRoleLabel(role: string | undefined | null): string {
  switch (role) {
    case "Agent":
      return __("Admin");
    case "Developer":
      return __("Technician");
    case "Customer":
      return __("User");
    default:
      return role || "";
  }
}
