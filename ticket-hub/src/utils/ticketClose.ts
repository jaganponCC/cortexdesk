export function isClosedStatus(
  status: string,
  closedStatuses: string[] = ["Closed"]
): boolean {
  return closedStatuses.includes(status);
}
