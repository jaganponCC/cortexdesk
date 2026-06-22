import { describe, expect, it } from "vitest";
import { AUTH_DIR, AUTH_FILES } from "./auth-paths";

describe("auth-paths", () => {
  it("maps roles to distinct storage files under .auth", () => {
    expect(AUTH_FILES.administrator).toContain("agent.json");
    expect(AUTH_FILES.platformAdmin).toContain("platform-admin.json");
    expect(AUTH_FILES.orgAgent).toContain("org-agent.json");
    expect(new Set(Object.values(AUTH_FILES)).size).toBe(3);
    expect(AUTH_DIR).toMatch(/\.auth$/);
  });
});
