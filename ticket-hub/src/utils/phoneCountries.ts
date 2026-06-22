export interface PhoneCountry {
  iso2: string;
  name: string;
  dialCode: string;
}

/** Regional indicator flag emoji from ISO 3166-1 alpha-2. */
export function flagEmoji(iso2: string): string {
  const code = iso2.toUpperCase();
  if (code.length !== 2) return "";
  return code.replace(/./g, (char) =>
    String.fromCodePoint(127397 + char.charCodeAt(0))
  );
}

export const PHONE_COUNTRIES: PhoneCountry[] = [
  { iso2: "NZ", name: "New Zealand", dialCode: "+64" },
  { iso2: "AU", name: "Australia", dialCode: "+61" },
  { iso2: "US", name: "United States", dialCode: "+1" },
  { iso2: "GB", name: "United Kingdom", dialCode: "+44" },
  { iso2: "CA", name: "Canada", dialCode: "+1" },
  { iso2: "IN", name: "India", dialCode: "+91" },
  { iso2: "SG", name: "Singapore", dialCode: "+65" },
  { iso2: "DE", name: "Germany", dialCode: "+49" },
  { iso2: "FR", name: "France", dialCode: "+33" },
  { iso2: "JP", name: "Japan", dialCode: "+81" },
  { iso2: "CN", name: "China", dialCode: "+86" },
  { iso2: "AE", name: "United Arab Emirates", dialCode: "+971" },
  { iso2: "ZA", name: "South Africa", dialCode: "+27" },
  { iso2: "IE", name: "Ireland", dialCode: "+353" },
  { iso2: "PH", name: "Philippines", dialCode: "+63" },
  { iso2: "MY", name: "Malaysia", dialCode: "+60" },
  { iso2: "ID", name: "Indonesia", dialCode: "+62" },
  { iso2: "KR", name: "South Korea", dialCode: "+82" },
  { iso2: "NL", name: "Netherlands", dialCode: "+31" },
  { iso2: "SE", name: "Sweden", dialCode: "+46" },
  { iso2: "NO", name: "Norway", dialCode: "+47" },
  { iso2: "DK", name: "Denmark", dialCode: "+45" },
  { iso2: "FI", name: "Finland", dialCode: "+358" },
  { iso2: "ES", name: "Spain", dialCode: "+34" },
  { iso2: "IT", name: "Italy", dialCode: "+39" },
  { iso2: "PT", name: "Portugal", dialCode: "+351" },
  { iso2: "BR", name: "Brazil", dialCode: "+55" },
  { iso2: "MX", name: "Mexico", dialCode: "+52" },
];

const PLACEHOLDERS: Record<string, string> = {
  NZ: "21 123 4567",
  AU: "412 345 678",
  US: "555 123 4567",
  GB: "7911 123456",
  CA: "555 123 4567",
  IN: "98765 43210",
  SG: "9123 4567",
  DE: "151 23456789",
  FR: "6 12 34 56 78",
  JP: "90 1234 5678",
  CN: "138 0013 8000",
  AE: "50 123 4567",
  ZA: "82 123 4567",
  IE: "85 123 4567",
};

export function normalizePhoneDigits(value: string | undefined | null): string {
  return (value || "").replace(/\D/g, "");
}

export function findCountryByDialCode(dialCode: string | undefined | null): PhoneCountry | undefined {
  const normalized = (dialCode || "").trim();
  if (!normalized) return PHONE_COUNTRIES[0];
  const withPlus = normalized.startsWith("+") ? normalized : `+${normalized.replace(/^\+/, "")}`;
  return PHONE_COUNTRIES.find((c) => c.dialCode === withPlus || c.dialCode === normalized);
}

export function findCountryByIso2(iso2: string | undefined | null): PhoneCountry | undefined {
  const code = (iso2 || "").trim().toUpperCase();
  return PHONE_COUNTRIES.find((c) => c.iso2 === code);
}

export function phonePlaceholderForDialCode(dialCode: string): string {
  const country = findCountryByDialCode(dialCode);
  if (!country) return "Phone number";
  return PLACEHOLDERS[country.iso2] || "Phone number";
}

export function formatPhoneDigits(value: string): string {
  const digits = normalizePhoneDigits(value);
  if (!digits) return "";
  if (digits.length <= 3) return digits;
  if (digits.length <= 6) return `${digits.slice(0, 3)} ${digits.slice(3)}`;
  if (digits.length <= 10) {
    return `${digits.slice(0, 3)} ${digits.slice(3, 6)} ${digits.slice(6)}`;
  }
  return `${digits.slice(0, 3)} ${digits.slice(3, 6)} ${digits.slice(6, 10)} ${digits.slice(10)}`;
}

export function displayPhone(
  countryCode: string,
  extension: string,
  number: string
): string {
  const parts: string[] = [];
  const code = countryCode.trim();
  const ext = extension.trim();
  const national = formatPhoneDigits(number.trim());
  if (code) parts.push(code.startsWith("+") ? code : `+${code.replace(/^\+/, "")}`);
  if (national) parts.push(national);
  if (ext) parts.push(`ext. ${ext}`);
  return parts.join(" ");
}

export interface PhoneFieldModel {
  countryCode: string;
  extension: string;
  number: string;
}

export function defaultPhoneModel(countryCode = "+64"): PhoneFieldModel {
  return { countryCode, extension: "", number: "" };
}

export function parseDisplayPhone(value: string | undefined | null): PhoneFieldModel {
  const text = (value || "").trim();
  if (!text) return defaultPhoneModel();

  let ext = "";
  let remaining = text;
  const extMatch = remaining.match(/\s+ext\.?\s*(\d+)\s*$/i);
  if (extMatch && extMatch.index !== undefined) {
    ext = extMatch[1];
    remaining = remaining.slice(0, extMatch.index).trim();
  }

  const sorted = [...PHONE_COUNTRIES].sort((a, b) => b.dialCode.length - a.dialCode.length);
  for (const country of sorted) {
    if (remaining.startsWith(country.dialCode)) {
      const national = remaining.slice(country.dialCode.length).trim();
      return {
        countryCode: country.dialCode,
        extension: ext,
        number: formatPhoneDigits(national),
      };
    }
  }

  const digits = normalizePhoneDigits(remaining);
  if (digits.startsWith("64") && digits.length > 2) {
    return {
      countryCode: "+64",
      extension: ext,
      number: formatPhoneDigits(digits.slice(2)),
    };
  }

  return {
    countryCode: "+64",
    extension: ext,
    number: formatPhoneDigits(digits),
  };
}

export function phoneCountryItems() {
  return PHONE_COUNTRIES.map((c) => ({
    title: `${flagEmoji(c.iso2)} ${c.dialCode}`,
    subtitle: c.name,
    value: c.dialCode,
    iso2: c.iso2,
    name: c.name,
  }));
}
