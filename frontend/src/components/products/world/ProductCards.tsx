"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import { rangeText } from "@/components/shared/Forecast";
import { RunoutChip } from "@/components/shared/Runout";
import SourceChip from "@/components/shared/SourceChip";
import { UntestedTag } from "@/components/shared/ProductVisuals";
import type { OverviewProduct } from "@/lib/api";
import { stockText } from "@/lib/format";
import { TOP, type WorldPair, type WorldProduct } from "./engine";

export const CARDS_W = 400;

/** Small daily bars: exact units sold per day, last 28 days. */
function Bars({ days, color }: { days: number[]; color: string }) {
  const w = 132;
  const h = 26;
  const max = Math.max(1, ...days);
  const bw = w / Math.max(1, days.length);
  return (
    <svg width={w} height={h} aria-hidden="true" className="block">
      {days.map((v, i) => (
        <rect key={i} x={i * bw} y={h - (h * v) / max} width={Math.max(0.5, bw - 1)} height={(h * v) / max} rx={1} fill={color} fillOpacity={0.75} />
      ))}
    </svg>
  );
}

/**
 * Products page, next to the galaxy (owner approved docs/mockups/products-split.html, 2026-12-01): the best sellers as
 * cards. A card under the mouse lights its product in the galaxy and the other way round; clicking either flies the
 * galaxy to it and opens the card.
 */
export default function ProductCards({
  items,
  products,
  links,
  matches,
  focusIdx,
  hoverIdx,
  onHover,
  onFocus,
  sellout,
  untested,
}: {
  items: WorldProduct[];
  /** Same order as items. */
  products: OverviewProduct[];
  links: WorldPair[];
  matches: boolean[];
  focusIdx: number | null;
  hoverIdx: number | null;
  onHover: (i: number | null) => void;
  onFocus: (i: number | null) => void;
  sellout: boolean;
  untested: boolean;
}) {
  const best = items
    .map((p, i) => ({ p, i }))
    .filter(({ p, i }) => p.rank < TOP && matches[i])
    .sort((a, b) => a.p.rank - b.p.rank);
  const partners = (i: number) =>
    links
      .filter((l) => l.a === i || l.b === i)
      .map((l) => ({ i: l.a === i ? l.b : l.a, o: l.o }))
      .sort((a, b) => b.o - a.o);
  const list = useRef<HTMLDivElement>(null);
  // a product picked in the galaxy scrolls its card into view
  useEffect(() => {
    if (focusIdx === null) return;
    list.current?.querySelector(`[data-card="${focusIdx}"]`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [focusIdx]);

  return (
    <aside className="absolute bottom-0 right-0 top-0 z-[6] flex flex-col border-l border-edge bg-[#0b0b16]/95 backdrop-blur" style={{ width: CARDS_W }} aria-label="Best sellers">
      <div className="flex flex-none items-baseline justify-between border-b border-edge px-4 pb-2.5 pt-3.5">
        <h2 className="text-sm font-semibold">Top {TOP} best sellers</h2>
        <span className="text-[11px] text-muted">most orders, last 90 days</span>
      </div>
      <div ref={list} className="min-h-0 flex-1 overflow-y-auto px-3 py-3" onMouseLeave={() => onHover(null)}>
        {best.map(({ p, i }) => {
          const o = products[i];
          const on = focusIdx === i;
          const lit = hoverIdx === i && !on;
          const predicted = o.forecast_state !== "too_few_sales" && o.forecast !== null;
          const sold28 = o.sales_28d.reduce((a, b) => a + b, 0);
          const withIt = partners(i);
          return (
            <div
              key={p.id}
              data-card={i}
              onMouseEnter={() => onHover(i)}
              onClick={() => !on && onFocus(i)}
              className={`mb-2 rounded-xl border px-3 py-2.5 transition-colors ${
                on ? "cursor-default border-accent bg-[#14152a]" : lit ? "cursor-pointer border-accent/70 bg-[#13132a]" : "cursor-pointer border-edge bg-[#12121f] hover:border-[#3a3d5c]"
              }`}
            >
              <div className="flex items-center gap-2">
                <i className="h-2 w-2 flex-none rounded-full" style={{ background: p.color }} />
                <span className="min-w-0 flex-1 truncate text-[13px] font-medium">{p.title}</span>
                <span className="text-[11px] text-[#55556d]">#{p.rank + 1}</span>
              </div>
              <div className="mt-2 grid grid-cols-[auto_1fr_auto] items-end gap-3">
                <div className="flex flex-col text-[11px] text-muted">
                  <b className="font-mono text-[15px] font-medium text-[#e7e7f0]">{sold28.toLocaleString()}</b>sold, 28 days
                </div>
                <Bars days={o.sales_28d} color={p.color} />
                <div className="flex flex-col text-right text-[11px] text-muted">
                  {predicted && o.forecast ? (
                    <>
                      <b className="font-mono text-[15px] font-medium text-[#c3c9ff]">{rangeText(o.forecast)}</b>likely, 14 days
                    </>
                  ) : (
                    <span className="italic">{o.forecast_state === "not_run" ? "Kumo has not run yet" : "too few sales to predict"}</span>
                  )}
                </div>
              </div>
              {withIt.length > 0 && (
                <div className="mt-1.5 truncate text-[11px] text-muted">
                  Bought with{" "}
                  {withIt.slice(0, 2).map((w, k) => (
                    <span key={w.i}>
                      {k > 0 && ", "}
                      <span className="text-[#c9c9d8]">{items[w.i].title}</span>
                    </span>
                  ))}
                </div>
              )}
              {on && (
                <div className="mt-2.5 border-t border-white/[0.07] pt-2 text-xs">
                  <div className="flex items-center justify-between py-1">
                    <span className="text-muted">
                      Stock now <SourceChip source="shopify" />
                    </span>
                    <span className="font-mono">{stockText(o.units)}</span>
                  </div>
                  <div className="flex items-center justify-between py-1">
                    <span className="text-muted">Sold, last 14 days</span>
                    <span className="font-mono">{o.sold_14d.toLocaleString()}</span>
                  </div>
                  {sellout && o.sellout && (
                    <div className="flex items-center justify-between py-1">
                      <span className="text-muted">
                        Could run out {untested && <UntestedTag />}
                      </span>
                      <RunoutChip sellout={o.sellout} stale={o.forecast_state === "stale"} />
                    </div>
                  )}
                  <div className="mb-1 mt-2 text-[10px] uppercase tracking-[0.06em] text-muted">
                    Bought in the same order <SourceChip source="shopify" />
                  </div>
                  {withIt.length === 0 && <div className="text-muted">Not enough shared orders yet.</div>}
                  {withIt.slice(0, 6).map((w) => (
                    <button
                      key={w.i}
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onFocus(w.i);
                      }}
                      className="flex w-full items-center justify-between border-b border-white/[0.05] py-1 text-left hover:text-white"
                    >
                      <span className="min-w-0 truncate">{items[w.i].title}</span>
                      <span className="ml-2 flex-none font-mono text-muted">{w.o} orders</span>
                    </button>
                  ))}
                  <div className="mt-2.5 flex items-center justify-between">
                    <Link href={`/products/${encodeURIComponent(p.id)}`} className="text-accent hover:underline">
                      Open product page →
                    </Link>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onFocus(null);
                      }}
                      className="text-muted hover:text-[#e7e7f0]"
                    >
                      Close
                    </button>
                  </div>
                </div>
              )}
            </div>
          );
        })}
        {best.length === 0 && <p className="px-1 text-xs text-muted">No best seller matches the filter.</p>}
      </div>
    </aside>
  );
}
