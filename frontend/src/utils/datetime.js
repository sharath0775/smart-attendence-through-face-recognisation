export const APP_TIMEZONE = "Asia/Kolkata";

/**
 * Parse a timestamp returned by the backend API without double conversion.
 * - Aware ISO timestamps (ending in Z or ±HH:MM, e.g. +05:30) are parsed directly.
 * - Legacy naive timestamps (no offset) are treated as UTC before parsing.
 */
export function parseApiTimestamp(value) {
  if (!value) return null;
  if (value instanceof Date) return Number.isNaN(value.getTime()) ? null : value;

  const raw = String(value).trim();
  if (!raw) return null;

  const isoLike = raw.includes("T") ? raw : raw.replace(" ", "T");
  const hasOffset = /(Z|[+-]\d{2}:?\d{2})$/i.test(isoLike);
  const parsed = new Date(hasOffset ? isoLike : `${isoLike}Z`);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

export function formatISTTime(value) {
  const dt = parseApiTimestamp(value);
  if (!dt) return "—";
  return dt.toLocaleTimeString("en-IN", {
    timeZone: APP_TIMEZONE,
    hour: "numeric",
    minute: "2-digit",
    second: "2-digit",
    hour12: true,
  });
}

export function formatISTTodayHeading(date = new Date()) {
  return date.toLocaleDateString("en-IN", {
    timeZone: APP_TIMEZONE,
    weekday: "long",
    month: "long",
    day: "numeric",
  });
}

export function toISTDateInputValue(date = new Date()) {
  return date.toLocaleDateString("en-CA", { timeZone: APP_TIMEZONE });
}
