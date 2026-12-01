"use client";

import { useLoad } from "@/components/shared/Load";
import { DEV_MERCHANT, getDataSource, type DataSource } from "./api";

/** This shop's data source (Shopify, UCI) and whether it has stock data. Shared cache: one request per session. */
export function useDataSource(): DataSource | null {
  return useLoad(() => getDataSource(DEV_MERCHANT), `data-source:${DEV_MERCHANT}`).data;
}

/** The name to show where a label says where exact numbers come from. "Shopify" until the answer arrives. */
export function useSourceLabel(): string {
  return useDataSource()?.label ?? "Shopify";
}

/** The source's name as text, for sentences and footers. */
export function SourceName() {
  return <>{useSourceLabel()}</>;
}
