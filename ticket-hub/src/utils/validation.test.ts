import { describe, expect, it } from "vitest";
import {
  isValidEmail,
  validateEmail,
  validateEmailList,
  validateRequired,
} from "@/utils/validation";

describe("validation", () => {
  it("validates required fields", () => {
    expect(validateRequired("", "Title")).toBe("Title is required");
    expect(validateRequired("hello", "Title")).toBeNull();
  });

  it("validates email addresses", () => {
    expect(validateEmail("")).toBe("Email is required");
    expect(validateEmail("not-an-email")).toBe("Enter a valid email");
    expect(validateEmail("user@firecontrol.com")).toBeNull();
  });

  it("validates comma-separated email lists", () => {
    expect(validateEmailList("")).toBe("Email is required");
    expect(validateEmailList("bad, user@firecontrol.com")).toBe("Invalid email: bad");
    expect(validateEmailList("a@test.com, b@test.com")).toBeNull();
  });

  it("matches common email patterns", () => {
    expect(isValidEmail("platform@firecontrol.com")).toBe(true);
    expect(isValidEmail("platform@")).toBe(false);
  });
});
