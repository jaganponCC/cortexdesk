import { describe, expect, it } from "vitest";
import {
  DEFAULT_MEMBER_ROLE,
  memberRoleLabel,
  memberRoleOptions,
} from "./memberRoles";

describe("memberRoles", () => {
  it("defaults to Customer", () => {
    expect(DEFAULT_MEMBER_ROLE).toBe("Customer");
  });

  it("maps backend roles to UI labels", () => {
    expect(memberRoleLabel("Agent")).toBe("Admin");
    expect(memberRoleLabel("Developer")).toBe("Technician");
    expect(memberRoleLabel("Customer")).toBe("User");
    expect(memberRoleLabel("Unknown")).toBe("Unknown");
  });

  it("exposes three role options", () => {
    const options = memberRoleOptions();
    expect(options).toHaveLength(3);
    expect(options.map((o) => o.title)).toEqual(["Admin", "Technician", "User"]);
    expect(options.map((o) => o.value)).toEqual(["Agent", "Developer", "Customer"]);
  });
});
