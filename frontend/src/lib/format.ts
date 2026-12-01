import type { SectionSource } from "./api";

/** "15 Nov" */
export function day(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short" });
}

/** "15 Nov, 14:05" */
export function dateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

/** Stock for a label: "No stock data" when the shop's data has none (e.g. UCI), never a made-up 0. */
export function stockText(units: number | null): string {
  return units === null ? "No stock data" : units.toLocaleString();
}

export const SOURCE_LABEL: Record<SectionSource, string> = {
  shopify: "Shopify",
  kumo: "Kumo",
  our_math: "Our math",
};
