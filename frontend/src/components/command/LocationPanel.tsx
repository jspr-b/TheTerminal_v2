"use client";

import Link from "next/link";
import { SHOW_SAMPLES } from "@/components/product/SampleCards";
import type { CommandLocation, CommandView, OverviewProduct, TrackRecord } from "@/lib/api";
import { day } from "@/lib/format";
import type { Attention } from "./attention";
import { NodeShape, type PlacedCustomer } from "./GlobeMap";

/**
 * A store or warehouse, as in docs/mockups/location-card.html. Top: general Shopify facts. Lower: more specific.
 * Bottom: Kumo. Kumo forecasts each product for the whole shop, never per location, so every Kumo row says so.
 * "Expects more than your stock" is the same rule as the Needs attention cards (attention.ts), so they always match.
 */
const VIOLET = "#7c8cff";
const NEAR_KM = 50;

function km(a: [number, number], b: [number, number]) {
  const r = Math.PI / 180;
  const x = Math.sin(((b[1] - a[1]) * r) / 2) ** 2 + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(((b[0] - a[0]) * r) / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.sqrt(x));
}

function Tier({ title, chip, sample, children }: { title: string; chip?: "Shopify" | "Kumo"; sample?: boolean; children: React.ReactNode }) {
  return (
    <div className="mt-2.5 border-t border-white/[0.06] pt-2.5">
      <h4 className="mb-1.5 flex flex-wrap items-center gap-1.5 text-[10px] font-medium uppercase tracking-[.07em] text-muted">
        {title}
        {chip && <span className={`source-chip normal-case tracking-normal ${chip === "Kumo" ? "border-[#7c8cff]/50 text-[#c3c9ff]" : ""}`}>{chip}</span>}
        {sample && <span className="rounded border border-dashed border-white/35 px-1 text-[9.5px] normal-case tracking-normal text-[#c9c9d8]">sample</span>}
      </h4>
      {sample ? <div className="rounded-[9px] border border-dashed border-white/25 bg-[repeating-linear-gradient(135deg,rgba(255,255,255,.02)_0_6px,transparent_6px_12px)] px-2.5 py-2">{children}</div> : children}
    </div>
  );
}

function Row({ k, v }: { k: React.ReactNode; v: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-3 py-[3px] text-xs">
      <span className="min-w-0 flex-1 text-muted">{k}</span>
      <span className="max-w-[62%] flex-none text-right font-mono [overflow-wrap:anywhere]">{v}</span>
    </div>
  );
}

const Why = ({ children }: { children: React.ReactNode }) => <p className="mt-1 text-[10.5px] leading-snug text-[#6c6c86]">{children}</p>;

function Product({ id, title, right, sub, bar }: { id: string; title: string; right: React.ReactNode; sub: React.ReactNode; bar?: number }) {
  return (
    <Link href={`/products/${encodeURIComponent(id)}`} className="group block border-b border-white/[0.04] py-1.5 text-xs last:border-b-0">
      <span className="flex justify-between gap-2">
        <b className="min-w-0 break-words font-medium group-hover:text-accent">{title}</b>
        <span className="flex-none text-right font-mono">{right}</span>
      </span>
      <span className="block text-[11px] leading-snug text-muted">{sub}</span>
      {bar !== undefined && (
        <span className="mt-1 block h-1 overflow-hidden rounded-sm bg-[#24264a]">
          <i className="block h-full" style={{ width: `${Math.round(bar * 100)}%`, background: VIOLET }} />
        </span>
      )}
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
  const store = location.kind === "store";
  const all = data.locations.reduce((a, l) => a + l.units, 0);
  const here = data.products.map((p) => ({ id: p.id, title: p.title, all: p.units, here: p.by_location.find((b) => b.location_id === location.id)?.units ?? 0 }));
  const hereOf = new Map(here.map((p) => [p.id, p.here]));
  const zero = here.filter((p) => p.here === 0).length;
  const low = [...here].filter((p) => p.all > 0).sort((a, b) => a.here - b.here || a.title.localeCompare(b.title)).slice(0, 5);

  // customers around it, from their shipping addresses (last 14 days)
  const placed = data.locations.length;
  let nearIds = new Set<string>();
  let nearOrders = 0;
  const closest = new Set<string>();
  if (position) {
    const near = people.filter((p) => km(position, p.position) <= NEAR_KM);
    nearIds = new Set(near.map((p) => p.dot.id));
    nearOrders = near.reduce((a, p) => a + p.dot.orders, 0);
  }
  const everyone = new Set(people.map((p) => p.dot.id));

  // Kumo, whole shop: the same lists as the Needs attention cards
  const fresh = products.filter((p) => p.forecast !== null && p.forecast_state === "forecast");
  const busiest = [...fresh].sort((a, b) => (b.forecast?.value ?? 0) - (a.forecast?.value ?? 0)).slice(0, 6);
  const made = fresh.map((p) => p.forecast?.generated_at ?? "").sort().pop();
  const checked = track?.products ?? [];
  const off = checked.filter((t) => t.result !== "inside");

  return (
    <LocationPanelShell onBack={onBack}>
      <div className="rounded-[11px] border border-[#7c8cff]/45 bg-[#12142b] p-3">
        <div className="flex items-start gap-2.5 pr-6">
          {/* the same shape as its marker on the map */}
          <span className="grid h-[34px] w-[34px] flex-none place-items-center" aria-hidden="true">
            <NodeShape kind={location.kind} size={26} />
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5">
              <h2 className="break-words text-[15px] font-semibold">{location.name}</h2>
              <span className="source-chip">Shopify</span>
            </div>
            <p className="text-[11px] leading-snug text-muted">
              {store ? "Store" : "Warehouse"}
              {location.city ? ` · ${[location.city, location.country].filter(Boolean).join(", ")}` : ""}
            </p>
          </div>
        </div>

        <div className="mt-2.5 grid grid-cols-2 gap-x-2.5 gap-y-2 rounded-[9px] bg-[#7c8cff]/[0.07] p-2">
          {(
            [
              [location.units.toLocaleString(), "units in stock here"],
              [all ? `${Math.round((location.units / all) * 100)}%` : "–", "of all your stock"],
              [`${location.products} of ${data.products.length}`, "products stocked here"],
              [String(zero), "products at 0 here"],
            ] as const
          ).map(([v, l]) => (
            <div key={l}>
              <div className="font-mono text-[17px] leading-tight">{v}</div>
              <div className="text-[10.5px] leading-snug text-muted">{l}</div>
            </div>
          ))}
        </div>

        <Tier title="Customers around it" chip="Shopify">
          {position ? (
            <>
              <Row k={`Customers within ${NEAR_KM} km, last 14 days`} v={nearIds.size} />
              <Row k="Their orders, last 14 days" v={nearOrders} />
              {placed > 1 && (
                <Row
                  k={`Customers closer to this ${store ? "store" : "warehouse"} than to any other location`}
                  v={<Closest location={location} data={data} people={people} into={closest} total={everyone.size} />}
                />
              )}
              <Why>From the customers&apos; shipping addresses. Shopify does not say which location shipped an order.</Why>
            </>
          ) : (
            <p className="text-xs text-muted">This location has no city in Shopify, so it is not on the map.</p>
          )}
        </Tier>

        <Tier title="Lowest stock here" chip="Shopify">
          {low.map((p) => (
            <Product key={p.id} id={p.id} title={p.title} right={p.here} sub={`${p.here} here of ${p.all} in all locations`} bar={p.all ? p.here / p.all : 0} />
          ))}
        </Tier>

        <Tier title="Kumo · next 14 days · whole shop" chip="Kumo">
          <Why>Kumo forecasts each product for the whole shop, not per location.{made ? ` Last run ${day(made)}.` : ""}</Why>
          <Row k="Kumo expects more than your stock in all locations" v={`${attention.short.length} of ${attention.forecasted}`} />
          {attention.short.map((p) => (
            <Product
              key={p.id}
              id={p.id}
              title={p.title}
              right={<span className="whitespace-nowrap rounded-[5px] bg-[#7c8cff]/[0.16] px-1.5 font-sans text-[10.5px] text-[#c3c9ff]">up to {p.range?.hi}</span>}
              sub={`Kumo ${p.range?.lo}–${p.range?.hi} units · stock ${p.stock} in all locations, ${hereOf.get(p.id) ?? 0} here`}
            />
          ))}
          {busiest.length > 0 && <div className="mt-2 text-[11px] text-muted">Busiest, per Kumo</div>}
          {busiest.map((p) => (
            <Product
              key={p.id}
              id={p.id}
              title={p.title}
              right={`${Math.floor(p.forecast?.lower ?? 0)}–${Math.ceil(p.forecast?.upper ?? 0)}`}
              sub={`likely ${Math.round(p.forecast?.value ?? 0)} · stock ${hereOf.get(p.id) ?? 0} here, ${p.units} in all locations`}
            />
          ))}
        </Tier>

        {track && track.checked > 0 && (
          <Tier title={`Kumo's last check${track.window_start && track.window_end ? ` · ${day(track.window_start)} – ${day(track.window_end)}` : ""}`} chip="Kumo">
            <Row k="Products that sold inside Kumo's range" v={`${track.inside} of ${track.checked}`} />
            {off.map((t) => (
              <div key={t.product_id} className="flex justify-between gap-3 py-[3px] text-xs">
                <span className="min-w-0 flex-1 break-words text-muted">{t.title}</span>
                <span className="max-w-[60%] flex-none text-right text-[11px] text-muted">
                  {t.result === "above" ? "sold more than Kumo's range" : "sold less than Kumo's range"}
                </span>
              </div>
            ))}
          </Tier>
        )}

        {SHOW_SAMPLES ? (
          <Tier title="Kumo, per location" sample>
            <Row k="Likely sales here, next 14 days" v="210–290" />
            <div className="py-[3px] text-xs">
              <span className="text-muted">Products Kumo expects to run short here first</span>
              <span className="block">Canvas Tote · Knit Beanie</span>
            </div>
            <Why>Needs which location sold each order (Shopify fulfillments, one importer change through Nango) and a new Kumo question.</Why>
          </Tier>
        ) : (
          <Tier title="Coming later">
            <Why>A Kumo forecast per location needs which location sold each order (Shopify fulfillments) and a new Kumo question.</Why>
          </Tier>
        )}
      </div>
    </LocationPanelShell>
  );
}

/** Customers whose nearest location (straight line) is this one. */
function Closest({ location, data, people, into, total }: { location: CommandLocation; data: CommandView; people: PlacedCustomer[]; into: Set<string>; total: number }) {
  const spots = data.locations.filter((l) => l.lat !== null && l.lng !== null).map((l) => ({ id: l.id, at: [l.lng, l.lat] as [number, number] }));
  for (const p of people) {
    let best: string | null = null;
    let bestKm = Infinity;
    for (const s of spots) {
      const d = km(s.at, p.position);
      if (d < bestKm) [best, bestKm] = [s.id, d];
    }
    if (best === location.id) into.add(p.dot.id);
  }
  return (
    <>
      {into.size} of {total}
    </>
  );
}

function LocationPanelShell({ onBack, children }: { onBack: () => void; children: React.ReactNode }) {
  return (
    <>
      <button type="button" onClick={onBack} className="mb-2 block text-xs text-[#aab3ff] hover:text-[#dfe3ff]">
        ← Your store
      </button>
      {children}
    </>
  );
}
