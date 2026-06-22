/** Soft badge styles mapped from HD Ticket Status.color values. */

export interface StatusBadgeStyle {
  label: string;
  className: string;
}

const COLOR_CLASS: Record<string, string> = {
  black: "status-badge--muted",
  gray: "status-badge--muted",
  grey: "status-badge--muted",
  blue: "status-badge--blue",
  green: "status-badge--sage",
  red: "status-badge--crimson",
  pink: "status-badge--crimson",
  orange: "status-badge--amber",
  amber: "status-badge--amber",
  yellow: "status-badge--amber",
  cyan: "status-badge--blue",
  teal: "status-badge--sage",
  violet: "status-badge--blue",
  purple: "status-badge--blue",
};

const NAME_FALLBACK: Record<string, string> = {
  new: "status-badge--blue",
  open: "status-badge--blue",
  replied: "status-badge--blue",
  urgent: "status-badge--crimson",
  high: "status-badge--crimson",
  overdue: "status-badge--crimson",
  "in progress": "status-badge--amber",
  "on hold": "status-badge--amber",
  paused: "status-badge--amber",
  pending: "status-badge--amber",
  resolved: "status-badge--sage",
  closed: "status-badge--sage",
};

export function resolveStatusBadge(
  statusName: string,
  configuredColor?: string | null
): StatusBadgeStyle {
  const label = statusName || "—";
  const colorKey = (configuredColor || "").trim().toLowerCase();
  const nameKey = label.toLowerCase();

  const className =
    (colorKey && COLOR_CLASS[colorKey]) ||
    NAME_FALLBACK[nameKey] ||
    (nameKey.includes("progress") || nameKey.includes("hold")
      ? "status-badge--amber"
      : "status-badge--muted");

  return { label, className };
}
