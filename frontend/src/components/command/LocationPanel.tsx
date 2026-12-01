"use client";

import Link from "next/link";
import { SHOW_SAMPLES } from "@/components/product/SampleCards";
import type { CommandLocation, CommandView, OverviewProduct, TrackRecord } from "@/lib/api";
import { day } from "@/lib/format";
import type { Attention } from "./attention";
import { KIND_COLOR, NodeShape, type PlacedCustomer } from "./GlobeMap";
import { useDataSource } from "@/lib/dataSource";

/**
 * A store or warehouse, as in docs/mockups/location-card.html. Top: general Shopify facts. Lower: more specific.
 * Bottom: Kumo. Kumo forecasts each product for the whole shop, never per location, so every Kumo row says so.
 * "Expects more than your stock" is the same rule as the Needs attention cards (attention.ts), so they always match.
 *
 * Colours by role: the location's own colour (store orchid, warehouse sky, as on the map), customers green (as their
 * dots), Kumo violet. Red and amber stay reserved for sell-out risk.
 */
const KUMO = "#7c8cff";
const CUSTOMER = "#4ade80";
const NEAR_KM = 50;

function km(a: [number, number], b: [number, number]) {
  const r = Math.PI / 180;
  const x = Math.sin(((b[1] - a[1]) * r) / 2) ** 2 + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(((b[0] - a[0]) * r) / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.sqrt(x));
}

type Tone = "place" | "customers" | "kumo" | "sample" | "plain";

/** A section as its own tinted block, so the card reads as steps from general to specific. */
function Block({ title, chip, tone, accent, children }: { title: string; chip?: string; tone: Tone; accent: string; children: React.ReactNode }) {
  const colour = tone === "customers" ? CUSTOMER : tone === "kumo" ? KUMO : tone === "place" ? accent : "#8d8da6";
  const style =
    tone === "sample"
      ? undefined
      : {
          borderColor: `${colour}33`,
          background: tone === "kumo" ? `linear-gradient(160deg, ${KUMO}26, ${KUMO}0d 60%, transparent)` : `linear-gradient(160deg, ${colour}17, transparent 70%)`,
        };
  return (
    <section
      className={`mt-2.5 rounded-[10px] border p-2.5 ${tone === "sample" ? "border-dashed border-white/25 bg-[repeating-linear-gradient(135deg,rgba(255,255,255,.02)_0_6px,transparent_6px_12px)]" : ""}`}
      style={style}
    >
      <h4 className="mb-1.5 flex flex-wrap items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[.07em]" style={{ color: tone === "sample" || tone === "plain" ? "#8d8da6" : colour }}>
        <span className="h-1.5 w-1.5 rounded-full" style={{ background: colour }} aria-hidden="true" />
        {title}
        {chip && (
          <span className="rounded border px-1 text-[9.5px] font-normal normal-case tracking-normal" style={{ borderColor: `${chip === "Kumo" ? KUMO : "#ffffff"}40`, color: chip === "Kumo" ? "#c3c9ff" : "#a9a9c2" }}>
            {chip}
          </span>
        )}
        {tone === "sample" && <span className="rounded border border-dashed border-white/35 px-1 text-[9.5px] font-normal normal-case tracking-normal text-[#c9c9d8]">sample</span>}
      </h4>
      {children}
    </section>
  );
}

function Row({ k, v, colour }: { k: React.ReactNode; v: React.ReactNode; colour?: string }) {
  return (
    <div className="flex justify-between gap-3 py-[3px] text-xs">
      <span className="min-w-0 flex-1 text-[#a9a9c2]">{k}</span>
      <span className="max-w-[62%] flex-none text-right font-mono [overflow-wrap:anywhere]" style={colour ? { color: colour } : undefined}>
        {v}
      </span>
    </div>
  );
}

const Why = ({ children }: { children: React.ReactNode }) => <p className="mt-1 text-[10.5px] leading-snug text-[#7a7a96]">{children}</p>;

/** Kumo's range as a violet band, with your stock as a white tick: Kumo's own numbers, side by side. */
function RangeBar({ lo, hi, stock }: { lo: number; hi: number; stock: number | null }) {
  const max = Math.max(hi, stock ?? 0, 1) * 1.08;
  return (
    <span className="relative mt-1.5 block h-[6px] rounded-full bg-white/[0.06]" aria-hidden="true">
      <i className="absolute inset-y-0 block rounded-full" style={{ left: `${(lo / max) * 100}%`, width: `${Math.max(2, ((hi - lo) / max) * 100)}%`, background: `linear-gradient(90deg, ${KUMO}88, ${KUMO})` }} />
      {stock !== null && <i className="absolute -top-[3px] block h-[12px] w-[2px] rounded bg-white" style={{ left: `calc(${(stock / max) * 100}% - 1px)` }} />}
    </span>
  );
}

function Product({ id, title, right, sub, children }: { id: string; title: string; right: React.ReactNode; sub: React.ReactNode; children?: React.ReactNode }) {
  return (
    <Link href={`/products/${encodeURIComponent(id)}`} className="group block border-b border-white/[0.05] py-1.5 text-xs last:border-b-0">
      <span className="flex justify-between gap-2">
        <b className="min-w-0 break-words font-medium group-hover:text-white group-hover:underline">{title}</b>
        <span className="flex-none text-right font-mono">{right}</span>
      </span>
      <span className="block text-[11px] leading-snug text-[#8d8da6]">{sub}</span>
      {children}
    </Link>
  );
}

export default function LocationPanel({
  data,
  location,
  position,
  products,
  attention,
  track,
  people,
  onBack,
}: {
  data: CommandView;
  location: CommandLocation;
  /** Where it sits on the map; null when Shopify has no city for it. */
  position: [number, number] | null;
  products: OverviewProduct[];
  attention: Attention;
  track: TrackRecord | null;
  people: PlacedCustomer[];
  onBack: () => void;
}) {
  const src = useDataSource();
  const label = src?.label ?? "Shopify";
  const noStock = src?.has_stock !== true;   // e.g. UCI, or not loaded yet: stock unknown, never shown as 0
  const store = location.kind === "store";
  const accent = KIND_COLOR[location.kind] ?? KUMO;
  const all = data.locations.reduce((a, l) => a + l.units, 0);
  const share = all ? location.units / all : 0;
  const here = data.products.map((p) => ({ id: p.id, title: p.title, all: p.units, here: p.by_location.find((b) => b.location_id === location.id)?.units ?? 0 }));
  const hereOf = new Map(here.map((p) => [p.id, p.here]));
  const zero = here.filter((p) => p.here === 0).length;
  const low = [...here].filter((p) => p.all > 0).sort((a, b) => a.here - b.here || a.title.localeCompare(b.title)).slice(0, 5);

  // customers around it, from their shipping addresses (last 14 days)
  const near = position ? people.filter((p) => km(position, p.position) <= NEAR_KM) : [];
  const nearIds = new Set(near.map((p) => p.dot.id));
  const nearOrders = near.reduce((a, p) => a + p.dot.orders, 0);
  const everyone = new Set(people.map((p) => p.dot.id));
  const spots = data.locations.filter((l) => l.lat !== null && l.lng !== null).map((l) => ({ id: l.id, at: [l.lng, l.lat] as [number, number] }));
  const closest = new Set(
    people
      .filter((p) => {
        let best: string | null = null;
        let bestKm = Infinity;
        for (const s of spots) {
          const d = km(s.at, p.position);
          if (d < bestKm) [best, bestKm] = [s.id, d];
        }
        return best === location.id;
      })
      .map((p) => p.dot.id),
  );

  // Kumo, whole shop: the same lists as the Needs attention cards
  const fresh = products.filter((p) => p.forecast !== null && p.forecast_state === "forecast");
  const busiest = [...fresh].sort((a, b) => (b.forecast?.value ?? 0) - (a.forecast?.value ?? 0)).slice(0, 6);
  const made = fresh.map((p) => p.forecast?.generated_at ?? "").sort().pop();
  const checked = track?.products ?? [];
  const off = checked.filter((t) => t.result !== "inside");

  const kpis: [string, string, string][] = noStock ? [["–", src === null ? "stock loading…" : "no stock data in this shop's data", "#a9a9c2"]] : [
    [location.units.toLocaleString(), "units in stock here", accent],
    [`${Math.round(share * 100)}%`, "of all your stock", accent],
    [`${location.products} of ${data.products.length}`, "products stocked here", "#a9b4ff"],
    [String(zero), "products at 0 here", "#a9a9c2"],
  ];

  return (
    <>
      <button type="button" onClick={onBack} className="mb-2 block text-xs hover:brightness-125" style={{ color: accent }}>
        ← Your store
      </button>
      <div className="overflow-hidden rounded-[12px] border bg-[#101125]" style={{ borderColor: `${accent}66`, boxShadow: `0 0 0 1px ${accent}14, 0 10px 30px -12px ${accent}55` }}>
        {/* header: the location's own colour, the same shape as on the map */}
        <div className="px-3 pb-2.5 pt-3" style={{ background: `linear-gradient(135deg, ${accent}33, ${accent}0a 55%, transparent)` }}>
          <div className="flex items-start gap-2.5 pr-6">
            <span className="grid h-[38px] w-[38px] flex-none place-items-center rounded-[10px]" style={{ background: `${accent}1f` }} aria-hidden="true">
              <NodeShape kind={location.kind} size={26} />
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                <h2 className="break-words text-[15px] font-semibold">{location.name}</h2>
                <span className="rounded px-1.5 text-[10px] font-medium" style={{ background: `${accent}2e`, color: accent }}>
                  {store ? "Store" : "Warehouse"}
                </span>
              </div>
              <p className="text-[11px] leading-snug text-[#a9a9c2]">
                {[location.city, location.country].filter(Boolean).join(", ") || `No city in ${label}`} · <span className="text-[#8d8da6]">{label}</span>
              </p>
            </div>
          </div>
          <div className="mt-2.5 grid grid-cols-2 gap-1.5">
            {kpis.map(([v, l, c]) => (
              <div key={l} className="rounded-[8px] border bg-[#0c0c1c]/70 px-2 py-1.5" style={{ borderColor: `${c}33` }}>
                <div className="font-mono text-[17px] leading-tight" style={{ color: c }}>
                  {v}
                </div>
                <div className="text-[10.5px] leading-snug text-[#8d8da6]">{l}</div>
              </div>
            ))}
          </div>
          <div className={`mt-2 h-[5px] overflow-hidden rounded-full bg-white/[0.06] ${noStock ? "hidden" : ""}`} title="Share of all your stock">
            <i className="block h-full rounded-full" style={{ width: `${share * 100}%`, background: `linear-gradient(90deg, ${accent}99, ${accent})` }} />
          </div>
        </div>

        <div className="px-3 pb-3">
          <Block title="Customers around it" chip={label} tone="customers" accent={accent}>
            {position ? (
              <>
                <Row k={`Customers within ${NEAR_KM} km, last 14 days`} v={nearIds.size} colour={CUSTOMER} />
                <Row k="Their orders, last 14 days" v={nearOrders} colour={CUSTOMER} />
                {spots.length > 1 && (
                  <Row k={`Customers closer to this ${store ? "store" : "warehouse"} than to any other location`} v={`${closest.size} of ${everyone.size}`} colour={CUSTOMER} />
                )}
                <Why>From the customers&apos; shipping addresses. {label} does not say which location shipped an order.</Why>
              </>
            ) : (
              <p className="text-xs text-[#8d8da6]">This location has no city in {label}, so it is not on the map.</p>
            )}
          </Block>

          <Block title="Lowest stock here" chip={label} tone="place" accent={accent}>
            {noStock && <p className="text-xs text-[#8d8da6]">{src === null ? "Loading…" : "No stock data in this shop’s data."}</p>}
            {!noStock && low.map((p) => (
              <Product key={p.id} id={p.id} title={p.title} right={<span style={{ color: accent }}>{p.here}</span>} sub={`${p.here} here of ${p.all} in all locations`}>
                <span className="mt-1 block h-1 overflow-hidden rounded-full bg-white/[0.06]">
                  <i className="block h-full rounded-full" style={{ width: `${Math.round((p.all ? p.here / p.all : 0) * 100)}%`, background: `linear-gradient(90deg, ${accent}88, ${accent})` }} />
                </span>
              </Product>
            ))}
          </Block>

          <Block title="Kumo · next 14 days · whole shop" chip="Kumo" tone="kumo" accent={accent}>
            <Why>Kumo forecasts each product for the whole shop, not per location.{made ? ` Last run ${day(made)}.` : ""} Band = Kumo&apos;s range, white tick = your stock in all locations.</Why>
            <Row k="Kumo expects more than your stock in all locations" v={`${attention.short.length} of ${attention.forecasted}`} colour="#c3c9ff" />
            {attention.short.map((p) => (
              <Product
                key={p.id}
                id={p.id}
                title={p.title}
                right={<span className="whitespace-nowrap rounded-[5px] bg-[#7c8cff]/[0.22] px-1.5 font-sans text-[10.5px] text-[#dfe3ff]">up to {p.range?.hi}</span>}
                sub={`Kumo ${p.range?.lo}–${p.range?.hi} units · ${p.stock === null ? "no stock data" : `stock ${p.stock} in all locations, ${hereOf.get(p.id) ?? 0} here`}`}
              >
                {p.range && <RangeBar lo={p.range.lo} hi={p.range.hi} stock={p.stock} />}
              </Product>
            ))}
            {busiest.length > 0 && <div className="mt-2 text-[10px] font-semibold uppercase tracking-[.07em] text-[#a9b4ff]">Busiest, per Kumo</div>}
            {busiest.map((p) => {
              const lo = Math.floor(p.forecast?.lower ?? 0);
              const hi = Math.ceil(p.forecast?.upper ?? 0);
              return (
                <Product key={p.id} id={p.id} title={p.title} right={<span className="text-[#c3c9ff]">{`${lo}–${hi}`}</span>} sub={`likely ${Math.round(p.forecast?.value ?? 0)} · ${p.units === null ? "no stock data" : `stock ${hereOf.get(p.id) ?? 0} here, ${p.units} in all locations`}`}>
                  <RangeBar lo={lo} hi={hi} stock={p.units} />
                </Product>
              );
            })}
          </Block>

          {track && track.checked > 0 && (
            <Block title={`Kumo's last check${track.window_start && track.window_end ? ` · ${day(track.window_start)} – ${day(track.window_end)}` : ""}`} chip="Kumo" tone="kumo" accent={accent}>
              <Row k="Products that sold inside Kumo's range" v={`${track.inside} of ${track.checked}`} colour="#c3c9ff" />
              <div className="my-1 flex flex-wrap gap-[3px]" aria-hidden="true">
                {checked.map((t) => (
                  <i key={t.product_id} className="block h-[9px] w-[9px] rounded-full border" style={t.result === "inside" ? { background: KUMO, borderColor: KUMO } : { borderColor: `${KUMO}99` }} />
                ))}
              </div>
              {off.map((t) => (
                <div key={t.product_id} className="flex justify-between gap-3 py-[3px] text-xs">
                  <span className="min-w-0 flex-1 break-words text-[#a9a9c2]">{t.title}</span>
                  <span className="max-w-[60%] flex-none text-right text-[11px] text-[#8d8da6]">{t.result === "above" ? "sold more than Kumo's range" : "sold less than Kumo's range"}</span>
                </div>
              ))}
            </Block>
          )}

          {SHOW_SAMPLES ? (
            <Block title="Kumo, per location" tone="sample" accent={accent}>
              <Row k="Likely sales here, next 14 days" v="210–290" />
              <div className="py-[3px] text-xs">
                <span className="text-[#a9a9c2]">Products Kumo expects to run short here first</span>
                <span className="block">Canvas Tote · Knit Beanie</span>
              </div>
              <Why>Needs which location sold each order (Shopify fulfillments, one importer change through Nango) and a new Kumo question.</Why>
            </Block>
          ) : (
            <Block title="Coming later" tone="plain" accent={accent}>
              <Why>A Kumo forecast per location needs which location sold each order (Shopify fulfillments) and a new Kumo question.</Why>
            </Block>
          )}
        </div>
      </div>
    </>
  );
}
