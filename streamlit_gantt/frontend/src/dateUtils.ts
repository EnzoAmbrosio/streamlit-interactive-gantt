const MS_PER_DAY = 86_400_000;

/**
 * Parses a YYYY-MM-DD string into a UTC midnight Date object.
 */
export function parseDate(dateStr: string): Date {
  const parts = dateStr.slice(0, 10).split("-").map(Number);
  if (parts.length !== 3 || parts.some((n) => Number.isNaN(n))) {
    const now = new Date();
    return new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()));
  }
  return new Date(Date.UTC(parts[0], parts[1] - 1, parts[2]));
}

/**
 * Formats a UTC Date object into YYYY-MM-DD.
 */
export function formatDate(date: Date): string {
  const y = date.getUTCFullYear();
  const m = String(date.getUTCMonth() + 1).padStart(2, "0");
  const d = String(date.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

/**
 * Adds integer days to a UTC Date and returns a new UTC Date.
 */
export function addDays(date: Date, days: number): Date {
  return new Date(date.getTime() + days * MS_PER_DAY);
}

/**
 * Signed integer days between start and end (end - start).
 */
export function diffDays(start: Date, end: Date): number {
  return Math.round((end.getTime() - start.getTime()) / MS_PER_DAY);
}

/**
 * Returns today's date at UTC midnight (based on local calendar date).
 */
export function getTodayUTC(): Date {
  const now = new Date();
  return new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()));
}

/**
 * Checks whether a UTC Date falls on Saturday (6) or Sunday (0).
 */
export function isWeekend(date: Date): boolean {
  const day = date.getUTCDay();
  return day === 0 || day === 6;
}

/**
 * Formats a UTC Date as short day/month (e.g. "12/04" or "12 abr").
 */
export function formatDisplayDate(dateStr: string, locale = "pt-BR"): string {
  const date = parseDate(dateStr);
  try {
    return new Intl.DateTimeFormat(locale, {
      day: "2-digit",
      month: "2-digit",
      timeZone: "UTC",
    }).format(date);
  } catch {
    return dateStr.slice(5);
  }
}

/**
 * Formats a UTC Date as Month Year (e.g. "Abril 2026").
 */
export function formatMonthYear(date: Date, locale = "pt-BR"): string {
  try {
    const str = new Intl.DateTimeFormat(locale, {
      month: "long",
      year: "numeric",
      timeZone: "UTC",
    }).format(date);
    return str.charAt(0).toUpperCase() + str.slice(1);
  } catch {
    return `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, "0")}`;
  }
}

/**
 * Returns single-letter weekday label in the given locale.
 */
export function formatWeekdayInitial(date: Date, locale = "pt-BR"): string {
  try {
    const str = new Intl.DateTimeFormat(locale, {
      weekday: "narrow",
      timeZone: "UTC",
    }).format(date);
    return str.toUpperCase();
  } catch {
    return ["D", "S", "T", "Q", "Q", "S", "S"][date.getUTCDay()];
  }
}

/**
 * Inclusive duration in days between two YYYY-MM-DD dates.
 */
export function getDurationDays(startStr: string, endStr: string): number {
  return Math.max(1, diffDays(parseDate(startStr), parseDate(endStr)) + 1);
}
