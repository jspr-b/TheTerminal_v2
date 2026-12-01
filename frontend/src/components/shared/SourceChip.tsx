"use client";

import type { SectionSource } from "@/lib/api";
import { useSourceLabel } from "@/lib/dataSource";
import { SOURCE_LABEL } from "@/lib/format";

/** Where a number comes from. Exact store numbers carry the real source's name (UCI data is never called Shopify). */
export default function SourceChip({ source }: { source: SectionSource }) {
  const label = useSourceLabel();
  return <span className="source-chip">{source === "shopify" ? label : SOURCE_LABEL[source]}</span>;
}
