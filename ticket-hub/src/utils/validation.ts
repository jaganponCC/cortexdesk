const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function isNonEmpty(value: unknown): boolean {
  if (value === null || value === undefined) return false;
  if (typeof value === "string") return value.trim().length > 0;
  if (Array.isArray(value)) return value.length > 0;
  return true;
}

export function isValidEmail(value: string): boolean {
  return EMAIL_PATTERN.test(value.trim());
}

export function validateRequired(value: unknown, label: string): string | null {
  return isNonEmpty(value) ? null : `${label} is required`;
}

export function validateEmail(value: string, label = "Email"): string | null {
  const trimmed = value.trim();
  if (!trimmed) return `${label} is required`;
  if (!isValidEmail(trimmed)) return `Enter a valid ${label.toLowerCase()}`;
  return null;
}

export function validateEmailList(value: string, label = "Email"): string | null {
  const parts = value
    .split(/[,;\n]+/)
    .map((part) => part.trim())
    .filter(Boolean);
  if (!parts.length) return `${label} is required`;
  for (const part of parts) {
    if (!isValidEmail(part)) return `Invalid email: ${part}`;
  }
  return null;
}

export function firstValidationError(...checks: Array<string | null | undefined>): string | null {
  for (const check of checks) {
    if (check) return check;
  }
  return null;
}
