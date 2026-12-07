"use client";

/** The People page's right-side panel: short label, number or chart, source chip; dividers between sections. */
import type { ReactNode } from "react";
import type { PeopleSection, PeopleSource, PeopleSummary, PeopleTab } from "@/lib/api";
import { useSourceLabel } from "@/lib/dataSource";

export const fmt = (n: number) => Math.round(n).toLocaleString("en-GB");
export const daysTxt = (h: number) => (h === 1 ? "1 day" : `${h} days`);
const gbp = (n: number) => `£${fmt(n)}`;
const WD = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dayName = (iso: string) => { const d = new Date(`${iso}T12:00:00Z`); return `${WD[d.getUTCDay()]} ${d.getUTCDate()} ${MON[d.getUTCMonth()]}`; };
const ahead = (today: string, h: number) => { const d = new Date(`${today}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + h); return `${WD[d.getUTCDay()]} ${d.getUTCDate()} ${MON[d.getUTCMonth()]}`; };

const TITLE: Record<string, string> = {
  bands: "Chance to order in the next 14 days", wait: "Last order", typ: "Typical customer (middle value)", ctry: "Countries", bought: "Most bought products", top: "Top customers by spend",
  when: "Day they're likely to order", fc: "Expected orders per day", disc: "Discount codes", move: "Change since last week", odd: "Unusual day", what: "Likely next products",
  pairs: "Bought together, last 12 months", items: "Size of their next order", ret: "Possible returns, next 14 days", spend: "What likely buyers will spend, next 14 days", discl: "Discount on last order",
  why: "Why Kumo expects orders", check: "Last prediction vs what happened", where: "Likely buyers by city", region: "Likely buyers by region", first: "First-time buyers",
  cmp: "Last 14 days vs the 14 before", far: "Customers by number of orders", wk: "When they order", months: "Orders per month, last 12 months", base: "New and returning",
};
const KUMO_LABEL: Record<PeopleSource, string> = {
  shopify: "", shopify_kumo: "+ Kumo Relational", our_math: "Our math", kumo_relational: "Kumo Relational", kumo_forecast: "Kumo Forecast",
  kumo_anomaly: "Kumo Anomaly", kumo_explain: "Kumo explain",
};
const NEEDS: Record<string, string> = {
  gpu: "Needs Kumo's GPU worker.", explain_check: "Kumo's reasons are not checked yet.", refund_sync: "Needs refund data from Shopify.", saved_runs: "Needs two saved Kumo runs.",
};

export function Chip({ source }: { source: PeopleSource }) {
  const shop = useSourceLabel();
  const kumo = source.startsWith("kumo");
  const label = source === "shopify" ? shop : source === "shopify_kumo" ? `${shop} + Kumo Relational` : KUMO_LABEL[source];
  return <span className={`pp-src${kumo || source === "shopify_kumo" ? " k" : ""}`}>{label}</span>;
}

function N2({ a, la, b, lb, k = false }: { a: ReactNode; la: string; b: ReactNode; lb: string; k?: boolean }) {
  return (
    <div className="pp-n2">
      <div className={k ? "k" : ""}><b>{a}</b><span>{la}</span></div>
      <div><b>{b}</b><span>{lb}</span></div>
    </div>
  );
}

function Bars({ rows, what, unit }: { rows: [string, number][]; what: string; unit: string }) {
  if (!rows.length) return <div className="pp-muted">Too few to show.</div>;
  const mx = Math.max(1, ...rows.map((r) => r[1]));
  return (
    <>
      <div className="pp-bh"><span>{what}</span><span>{unit}</span></div>
      {rows.map(([a, v]) => (
        <div className="pp-bar" key={a}>
          <div className="l"><i style={{ width: `${(v / mx) * 100}%` }} /><span>{a}</span></div>
          <b>{fmt(v)}</b>
        </div>
      ))}
    </>
  );
}

function Stack({ parts }: { parts: [number, string, string][] }) {
  const t = Math.max(1, parts.reduce((a, p) => a + p[0], 0));
  return (
    <>
      <div className="pp-stack">{parts.map(([v, , c], i) => <i key={i} style={{ width: `${(v / t) * 100}%`, background: c }} />)}</div>
      <div className="pp-sl">{parts.map(([v, l], i) => <span key={i}><b>{fmt(v)}</b> {l}</span>)}</div>
    </>
  );
}

function Cols({ vals, labels, hi }: { vals: number[]; labels: string[]; hi?: number }) {
  const mx = Math.max(1, ...vals);
  return (
    <>
      <div className="pp-cols">{vals.map((v, i) => <i key={i} style={{ height: `${4 + (v / mx) * 44}px`, background: hi == null || i < hi ? "#8b7cf0" : "#262844" }} />)}</div>
      <div className="pp-sl">{labels.map((l) => <span key={l}>{l}</span>)}</div>
    </>
  );
}

function Fan({ days, hz }: { days: { low: number; mid: number; high: number }[]; hz: number }) {
  const w = 330, h = 70, mx = Math.max(2, ...days.map((d) => d.high)), X = (i: number) => (i / (days.length - 1)) * w, Y = (v: number) => h - 4 - (v / mx) * (h - 10);
  const band = days.map((d, i) => `${X(i)},${Y(d.high)}`).join(" ") + " " + [...days].reverse().map((d, i) => `${X(days.length - 1 - i)},${Y(d.low)}`).join(" ");
  return (
    <svg className="pp-fan" viewBox={`0 0 ${w} ${h + 12}`} preserveAspectRatio="none">
      <polygon points={band} fill="rgba(180,156,255,.22)" />
      <polyline points={days.map((d, i) => `${X(i)},${Y(d.mid)}`).join(" ")} fill="none" stroke="#b49cff" strokeWidth={2} vectorEffect="non-scaling-stroke" />
      <line x1={X(hz - 1)} x2={X(hz - 1)} y1={0} y2={h} stroke="#b49cff" strokeDasharray="3 3" opacity={0.7} />
      <text x={0} y={h + 10} fill="#6c6c86" fontSize={10}>tomorrow</text>
      <text x={w} y={h + 10} fill="#6c6c86" fontSize={10} textAnchor="end">in 14 days</text>
    </svg>
  );
}

function Spark({ vals, labels }: { vals: number[]; labels: string[] }) {
  const w = 330, h = 60, mx = Math.max(1, ...vals);
  const p = vals.map((v, i) => `${(i / (vals.length - 1)) * w},${h - 6 - (v / mx) * (h - 14)}`).join(" ");
  return (
    <svg className="pp-fan" viewBox={`0 0 ${w} ${h + 12}`} preserveAspectRatio="none">
      <polyline points={p} fill="none" stroke="#9cc8ff" strokeWidth={2} vectorEffect="non-scaling-stroke" />
      {labels.map((l, i) => (i % 3 === 0 || i === labels.length - 1 ? (
        <text key={i} x={(i / (labels.length - 1)) * w} y={h + 10} fill="#6c6c86" fontSize={10} textAnchor={i === 0 ? "start" : i === labels.length - 1 ? "end" : "middle"}>{l}</text>
      ) : null))}
    </svg>
  );
}

/* eslint-disable @typescript-eslint/no-explicit-any */
function body(s: PeopleSection, hz: number, today: string): ReactNode {
  const d = s.data;
  switch (s.key) {
    case "bands": return <Stack parts={[[d.high, "high chance", "#b49cff"], [d.medium, "medium", "#4f86e0"], [d.low, "low", "#465078"]]} />;
    case "wait": return <Stack parts={[[d.d0_14, "0–14 days ago", "#9cc8ff"], [d.d15_60, "15–60 days ago", "#4f86e0"], [d.d60_plus, "60+ days ago", "#465078"]]} />;
    case "typ": return (
      <div className="pp-n2">
        <div><b>{d.orders}</b><span>orders</span></div><div><b>{gbp(d.spent)}</b><span>spent in total</span></div>
        <div><b>{d.days_since}</b><span>days since last order</span></div><div><b>{fmt(d.customers)}</b><span>customers in this group</span></div>
      </div>
    );
    case "ctry": return <Bars rows={d.map((x: any) => [x.name, x.customers])} what="Country" unit="customers" />;
    case "bought": return <Bars rows={d.map((x: any) => [x.title, x.units])} what="Product" unit="units bought, all time" />;
    case "what": return <Bars rows={d.map((x: any) => [x.title, x.customers])} what="Product" unit="customers likely to buy it" />;
    case "far": return <Bars rows={d.map((x: any) => [`${x.orders} order${x.orders > 1 ? "s" : ""}+`, x.customers])} what="Orders" unit="customers" />;
    case "where": return <Bars rows={d.map((x: any) => [x.name, x.likely])} what="City" unit="likely customers" />;
    case "region": return <Bars rows={d.map((x: any) => [x.name, x.likely])} what="Region" unit="likely customers" />;
    case "top": return d.map((c: any) => (
      <div className="pp-cu" key={c.code}>
        <div><b>Customer {c.code}</b> <span className="pp-muted">· {c.country}</span>{c.band && <span className={`pp-band ${c.band}`}>{c.band}</span>}</div>
        <div className="pp-muted">{c.orders} orders · {gbp(c.spent)}</div>
        {c.band && <div className={`pp-next${c.next_day && c.next_day <= hz ? " soon" : ""}`}>{c.next_day ? `next order in ~${daysTxt(c.next_day)}` : "no order expected in 14 days"}</div>}
      </div>
    ));
    case "when": return (
      <>
        <div className="pp-bh"><span>Customers expected to order, per day</span><span>peak {fmt(Math.max(...d.by_day))}</span></div>
        <Cols vals={d.by_day} labels={["tomorrow", "in 7 days", "in 14 days"]} hi={hz} />
      </>
    );
    case "fc": {
      const win = d.days.slice(0, hz), bi = win.reduce((a: number, x: any, i: number) => (x.mid > win[a].mid ? i : a), 0), t = d.days[0];
      return (
        <>
          <Fan days={d.days} hz={hz} />
          <N2 a={t.high ? t.mid : 0} la={`orders tomorrow${t.high ? ` (${t.low}–${t.high})` : ""}`} b={win[bi].mid} lb={`orders on ${ahead(today, bi + 1)}, the busiest day`} />
        </>
      );
    }
    case "disc": return <N2 k a={fmt(d.likely_code)} la="customers likely to use a code in the next 14 days" b={fmt(d.used_code_last)} lb="customers used a code last time" />;
    case "discl": return <N2 a={fmt(d.used)} la="customers used a code" b={fmt(d.not_used)} lb="customers did not" />;
    case "move": return <N2 a={fmt(d.up)} la="customers more likely to order" b={fmt(d.down)} lb="customers less likely to order" />;
    case "odd": return d.date ? <N2 a={d.orders} la={`orders on ${dayName(d.date)}`} b={`${d.usual_low}–${d.usual_high}`} lb="orders on a normal day like it" /> : <div className="pp-muted">Nothing unusual in the last 60 days.</div>;
    case "pairs": return d.length ? (
      <>
        <div className="pp-bh"><span>Products</span><span>orders with both</span></div>
        {d.map((p: any) => <div className="pp-li" key={p.a + p.b}><span>{p.a} + {p.b}</span><span>{fmt(p.orders)}</span></div>)}
      </>
    ) : <div className="pp-muted">Too few to show.</div>;
    case "items": return <Stack parts={[[d.small, "under 12 items", "#465078"], [d.medium, "12–59 items", "#4f86e0"], [d.large, "60+ items", "#b49cff"]]} />;
    case "spend": return <Stack parts={[[d.under_150, "under £150", "#465078"], [d.mid, "£150–£600", "#4f86e0"], [d.over_600, "over £600", "#b49cff"]]} />;
    case "ret": return <N2 k a={fmt(d.customers)} la="customers with an order that may be returned" b={d.top_product ?? "–"} lb="most likely product to come back" />;
    case "why": return d.map((r: any) => (
      <div className="pp-why" key={r.reason}><span className={r.direction}>{r.direction === "up" ? "▲" : "▼"}</span><span>{r.reason}</span><i className={r.weight} /></div>
    ));
    case "check": return <N2 a={`${fmt(d.ordered)} of ${fmt(d.said_high)}`} la="customers Kumo expected to order did order" b={fmt(d.ordered_not_high)} lb="ordered although Kumo didn't expect it" />;
    case "first": return <N2 k a={fmt(d.likely_by_day[hz - 1])} la={`likely to order a 2nd time in the next ${daysTxt(hz)}`} b={fmt(d.one_order)} lb="customers with one order" />;
    case "cmp": return <N2 a={<>{fmt(d.new[0])} <small>vs {fmt(d.new[1])}</small></>} la="new customers" b={<>{fmt(d.returning[0])} <small>vs {fmt(d.returning[1])}</small></>} lb="returning customers" />;
    case "wk": return (
      <>
        <div className="pp-bh"><span>Orders per weekday, last 12 months</span><span /></div>
        <Cols vals={[...d.weekday]} labels={["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]} />
        <div style={{ height: 8 }} />
        <div className="pp-bh"><span>Orders per hour of the day</span><span /></div>
        <Cols vals={d.hour.slice(6, 22)} labels={["06:00", "10:00", "14:00", "18:00", "21:00"]} />
      </>
    );
    case "months": return <Spark vals={d.orders} labels={d.labels} />;
    case "base": return <N2 a={fmt(d.new_90d)} la="new in the last 90 days" b={fmt(d.came_back)} lb="ordered again" />;
    default: return null;
  }
}
/* eslint-enable @typescript-eslint/no-explicit-any */

export function Section({ s, hz, today }: { s: PeopleSection; hz: number; today: string }) {
  let inner: ReactNode;
  if (s.state === "not_run") inner = <div className="pp-muted">Kumo has not run this yet.{s.needs ? ` ${NEEDS[s.needs]}` : ""}</div>;
  else if (s.state === "no_data") inner = <div className="pp-muted">This shop&apos;s orders have no discount codes.</div>;
  else if (s.state === "empty" || s.data == null) inner = <div className="pp-muted">Too few to show.</div>;
  else inner = body(s, hz, today);
  if (s.key === "region" && s.state === "ready" && !s.data?.length) return null;
  return (
    <section className="pp-sec">
      <div className="pp-sh"><span>{TITLE[s.key] ?? s.key}</span><Chip source={s.source} /></div>
      {inner}
    </section>
  );
}

export interface Tile { value: string; label: string; sub?: string; source: PeopleSource }

export function Tiles({ tiles }: { tiles: Tile[] }) {
  return (
    <div className="pp-tiles">
      {tiles.map((t) => (
        <div key={t.label} className={`pp-tile${t.source.startsWith("kumo") ? " k" : ""}`}>
          <b>{t.value}</b>
          <span className="tx">{t.label}</span>
          {t.sub && <span className="of">{t.sub}</span>}
          <span className="ch"><Chip source={t.source} /></span>
        </div>
      ))}
    </div>
  );
}

/** Kumo tiles shared by both panels. None before Kumo's first run (the "After Kumo's first run" list names them). */
export function kumoTiles(g: PeopleSummary, hz: number, where: string): Tile[] {
  const run = g.likely_by_day != null;
  if (!run) return [];
  return [
    { value: run ? fmt(g.likely_by_day![hz - 1]) : "–", label: `customers likely to order in the next ${daysTxt(hz)}`, sub: run ? `of ${fmt(g.customers)} ${where}` : "Kumo has not run this yet", source: "kumo_relational" },
    { value: run ? fmt(g.quiet_regulars ?? 0) : "–", label: "regulars unlikely to order in the next 14 days", sub: run ? `of ${fmt(g.regulars)} regulars (2+ orders, last one 45–180 days ago)` : "Kumo has not run this yet", source: "kumo_relational" },
  ];
}

const LATER_NEEDS: Record<string, string> = { gpu: "needs GPU worker", saved_runs: "needs 2 runs", refund_sync: "needs refunds", explain_check: "to check" };

/** Before Kumo's first run: one short list of what Kumo will add to this tab, instead of an empty section per item. */
export function KumoLater({ items, extra = [] }: { items: PeopleSection[]; extra?: string[] }) {
  if (!items.length && !extra.length) return null;
  return (
    <section className="pp-sec pp-later">
      <div className="pp-sh"><span>After Kumo&apos;s first run</span></div>
      <ul>
        {extra.map((t) => <li key={t}><span>{t}</span><Chip source="kumo_relational" /></li>)}
        {items.map((s) => (
          <li key={s.key}>
            <span>{TITLE[s.key] ?? s.key}{s.needs && LATER_NEEDS[s.needs] ? <small> · {LATER_NEEDS[s.needs]}</small> : null}</span>
            <Chip source={s.source} />
          </li>
        ))}
      </ul>
    </section>
  );
}

export const TABS: [PeopleTab, string][] = [["overview", "Overview"], ["return", "Return"], ["products", "Products"], ["customers", "Customers"], ["why", "Why"]];
