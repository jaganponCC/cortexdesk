export function isoAtOffset(base: Date, offsetMinutes: number): string {
  const shifted = new Date(base.getTime() + offsetMinutes * 60_000);
  return shifted.toISOString().replace("Z", "").slice(0, 19);
}

export function fixedClockBase(): Date {
  return new Date("2026-06-05T10:00:00.000Z");
}
