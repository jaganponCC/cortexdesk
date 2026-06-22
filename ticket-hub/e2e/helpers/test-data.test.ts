import { describe, expect, it } from "vitest";
import { testEmail, testSubject, uniqueSuffix } from "./test-data";

describe("e2e test-data helpers", () => {
  it("uniqueSuffix returns distinct values", () => {
    const a = uniqueSuffix();
    const b = uniqueSuffix();
    expect(a).not.toBe(b);
    expect(a.length).toBeGreaterThan(5);
  });

  it("testSubject prefixes with label", () => {
    expect(testSubject("E2E")).toMatch(/^E2E /);
  });

  it("testEmail is a valid-looking address", () => {
    const email = testEmail("e2e");
    expect(email).toMatch(/^e2e-.+@example\.com$/);
  });
});
