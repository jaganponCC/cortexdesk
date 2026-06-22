import { describe, expect, it } from "vitest";
import {
  displayPhone,
  formatPhoneDigits,
  parseDisplayPhone,
  phonePlaceholderForDialCode,
} from "./phoneCountries";

describe("phoneCountries", () => {
  it("formats national digits with spacing", () => {
    expect(formatPhoneDigits("211234567")).toBe("211 234 567");
  });

  it("builds international display with extension last", () => {
    expect(displayPhone("+64", "101", "211234567")).toBe("+64 211 234 567 ext. 101");
  });

  it("parses stored international phone strings", () => {
    expect(parseDisplayPhone("+64 21 123 4567 ext. 101")).toEqual({
      countryCode: "+64",
      extension: "101",
      number: "211 234 567",
    });
  });

  it("parses US numbers with country code", () => {
    expect(parseDisplayPhone("+1 555 123 4567")).toEqual({
      countryCode: "+1",
      extension: "",
      number: "555 123 4567",
    });
  });

  it("returns country-specific placeholders", () => {
    expect(phonePlaceholderForDialCode("+64")).toContain("21");
    expect(phonePlaceholderForDialCode("+1")).toContain("555");
  });
});
