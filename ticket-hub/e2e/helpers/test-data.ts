export function uniqueSuffix(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

export function testSubject(prefix = "E2E"): string {
  return `${prefix} ${uniqueSuffix()}`;
}

export function testEmail(prefix = "e2e"): string {
  return `${prefix}-${uniqueSuffix()}@example.com`;
}
