"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import Brand from "@/components/shared/Brand";
import { rangeText } from "@/components/shared/Forecast";
import {
  DEV_MERCHANT,
  getOnboardingStatus,
  getProductsOverview,
  setKumoConsent,
  startForecast,
  type OnboardingStatus,
  type OverviewProduct,
} from "@/lib/api";
import { STORE_W } from "./StorePanel";

const RELOADED = "terminal.welcome-reloaded";

/** Extra apps (owner-approved onboarding). Not set up in Nango yet, so they say "Soon" instead of a button that fails. */
const APPS = [
  { name: "Ads", sub: "Google, Meta, TikTok", logo: "googleads", bg: "#4285f4", unlocks: "Campaign revenue next 7 days, demand with ad spend" },
  { name: "Payments", sub: "Stripe, PayPal", logo: "stripe", bg: "#635bff", unlocks: "Profit after refunds and disputes" },
  { name: "Support", sub: "Gorgias", logo: null, bg: "#e0563b", unlocks: "Products causing complaints" },
];

function Kpi({ n, label }: { n: number | null; label: string }) {
  return (
    <div className="rounded-[10px] border border-edge bg-[#0f0f1a] px-2.5 py-2">
      <b className="block font-mono text-[17px] font-medium">{n === null ? "–" : n.toLocaleString()}</b>
      <span className="text-[10.5px] text-muted">{label}</span>
    </div>
  );
}

/**
 * Command right after onboarding (?welcome=1): the store builds itself, then Kumo's first ranges appear by themselves.
 * Owner-approved design: docs/mockups/onboarding.html. Polls the onboarding status until the import and Kumo are done.
 */
export default function WelcomePanel({ onDone, bottom = 0 }: { onDone: () => void; bottom?: number }) {
  const [s, setS] = useState<OnboardingStatus | null>(null);
  const [failed, setFailed] = useState(false);
  const [fc, setFc] = useState<OverviewProduct[] | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [turningOn, setTurningOn] = useState(false);
  const firstImport = useRef<string | null>(null);

  useEffect(() => {
    let live = true;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const st = await getOnboardingStatus(DEV_MERCHANT);
        if (!live) return;
        setS(st);
        setFailed(false);
        if (firstImport.current === null) firstImport.current = st.import_status;
        // the globe loaded before the store was in: load the page once more so the locations and customers appear
        if (st.import_status === "synced" && firstImport.current !== "synced" && !window.sessionStorage.getItem(RELOADED)) {
          window.sessionStorage.setItem(RELOADED, "1");
          window.location.reload();
          return;
        }
        const kumoBusy = st.kumo_consent && (st.kumo_status === "waiting" || st.kumo_status === "running");
        if (["importing", "connected", "connecting"].includes(st.import_status) || kumoBusy) {
          timer = setTimeout(tick, 2000);
        }
        if (st.kumo_status === "done") {
          const o = await getProductsOverview(DEV_MERCHANT);
          if (live) setFc(o.products.filter((p) => p.forecast_state === "forecast" && p.forecast).sort((a, b) => b.sold_14d - a.sold_14d).slice(0, 7));
        }
      } catch {
        if (!live) return;
        setFailed(true);
        timer = setTimeout(tick, 4000);
      }
    };
    void tick();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [turningOn]);

  // "none": the shop came in without a Shopify connection (the demo shops), so there is no import to wait for
  const importing = !s || ["connecting", "connected", "importing"].includes(s.import_status);
  const max = fc && fc.length ? Math.max(...fc.map((p) => p.forecast!.upper)) : 1;

  async function turnOn() {
    setTurningOn(true);
    try {
      await setKumoConsent(DEV_MERCHANT, true);
      await startForecast(DEV_MERCHANT);
    } finally {
      setTurningOn(false);
    }
  }

  return (
    <>
      <div className="pointer-events-none absolute left-4 top-3.5 z-[6] flex items-center gap-2 text-[12.5px] text-muted">
        {importing ? (
          <>
            <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-accent border-r-transparent" />
            <b className="font-semibold text-[#e7e7f0]">Bringing in your store…</b>
          </>
        ) : s?.import_status === "error" ? (
          <span className="text-[#f87171]">Your store could not be copied in. We try again by itself.</span>
        ) : (
          <>
            <span className="h-[7px] w-[7px] rounded-full bg-[#34d399]" />
            <b className="font-semibold text-[#e7e7f0]">Live</b> · {s?.shop ? `${s.shop}.myshopify.com · updates by itself` : "demo shop"}
          </>
        )}
      </div>
      <aside
        className="absolute right-3 top-3 z-[6] flex flex-col gap-2.5 overflow-y-auto overflow-x-hidden rounded-xl border border-edge bg-[#0b0b16]/95 p-4 backdrop-blur"
        style={{ width: STORE_W, bottom: bottom + 12 }}
        aria-label="Your store is coming in"
      >
        <h3 className="text-[11px] font-semibold uppercase tracking-[0.07em] text-muted">Your store</h3>
        <div className="grid grid-cols-3 gap-1.5">
          <Kpi n={s ? s.locations : null} label="locations" />
          <Kpi n={s ? s.products : null} label="products" />
          <Kpi n={s ? s.orders : null} label="orders" />
        </div>
        {failed && <p className="text-xs text-[#f87171]">Could not reach The Terminal. Trying again…</p>}

        <h3 className="mt-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.07em] text-muted">
          <Brand name="nvidia" bg="#76b900" size={16} />
          Next 14 days · units sold
        </h3>
        {!s || s.kumo_status === "off" ? (
          s && (
            <div className="rounded-[10px] border border-dashed border-edge p-2.5 text-[12.5px] text-muted">
              Predictions are off: nothing goes to NVIDIA Kumo.
              <button type="button" onClick={() => void turnOn()} disabled={turningOn} className="ml-1 text-accent hover:underline disabled:opacity-50">
                Turn on
              </button>
              <span className="mt-1 block text-[11px] text-[#55556d]">Sales numbers only, never names or addresses.</span>
            </div>
          )
        ) : importing || s.kumo_status === "waiting" || s.kumo_status === "running" ? (
          <div className="flex items-center gap-2.5 rounded-[10px] border border-dashed border-edge p-2.5 text-[12.5px] text-muted">
            <span className="h-3.5 w-3.5 flex-none animate-spin rounded-full border-2 border-accent border-r-transparent" />
            {importing ? "Predictions start when your store is in." : "Kumo is predicting your best sellers…"}
          </div>
        ) : s.kumo_status === "skipped" ? (
          <div className="rounded-[10px] border border-dashed border-edge p-2.5 text-[12.5px] text-muted">
            <b className="font-semibold text-[#e7e7f0]">Waiting for your sales.</b> Kumo needs a product to have at least 3 orders in the last 8
            weeks before it says anything, so we wait instead of guessing.
          </div>
        ) : s.kumo_status === "failed" ? (
          <div className="rounded-[10px] border border-dashed border-edge p-2.5 text-[12.5px] text-muted">Kumo could not run just now. It tries again by itself.</div>
        ) : fc && fc.length === 0 ? (
          <div className="rounded-[10px] border border-dashed border-edge p-2.5 text-[12.5px] text-muted">No product has enough recent sales for a prediction yet.</div>
        ) : (
          <div className="grid gap-1.5">
            {(fc ?? []).map((p) => {
              const f = p.forecast!;
              const on = open === p.id;
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => setOpen(on ? null : p.id)}
                  className={`min-w-0 rounded-[10px] border px-2.5 py-2 text-left ${on ? "border-accent bg-[#14152a]" : "border-edge bg-[#0f0f1a] hover:border-[#3a3d5c]"}`}
                >
                  <span className="flex justify-between gap-2 text-[12.5px]">
                    <span className="min-w-0 truncate">{p.title}</span>
                    <span className="whitespace-nowrap font-mono text-[#c3c9ff]">{rangeText(f)}</span>
                  </span>
                  <span className="relative mt-1.5 block h-1.5 rounded bg-[#1a1a2e]">
                    <i className="absolute top-0 h-1.5 rounded bg-accent/45" style={{ left: `${(f.lower / max) * 100}%`, width: `${((f.upper - f.lower) / max) * 100}%` }} />
                    <i className="absolute -top-[3px] h-3 w-0.5 bg-accent" style={{ left: `${(f.value / max) * 100}%` }} />
                  </span>
                  {on && (
                    <span className="mt-2 block text-xs text-muted">
                      Most likely <b className="font-semibold text-[#e7e7f0]">{Math.round(f.value).toLocaleString()}</b> units in the next 14 days. 8 in
                      10 times the real number lands in this range.
                      <Link href={`/products/${encodeURIComponent(p.id)}`} className="mt-1 block text-accent hover:underline">
                        Open product page →
                      </Link>
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        )}

        <h3 className="mt-1.5 text-[11px] font-semibold uppercase tracking-[0.07em] text-muted">
          More data, more predictions <span className="font-normal normal-case tracking-normal text-[#55556d]">· optional</span>
        </h3>
        <div className="grid gap-1.5">
          {APPS.map((a) => (
            <div key={a.name} className="grid grid-cols-[26px_1fr_auto] items-center gap-2.5 rounded-[10px] border border-edge bg-[#0f0f1a] px-2.5 py-2 text-[12.5px]">
              {a.logo ? (
                <Brand name={a.logo} bg={a.bg} size={26} />
              ) : (
                <span className="grid h-[26px] w-[26px] place-items-center rounded-[7px] text-xs font-bold text-white" style={{ background: a.bg }}>
                  G
                </span>
              )}
              <span className="min-w-0">
                <b className="font-semibold">{a.name}</b> <span className="text-[#7a7a93]">· {a.sub}</span>
                <small className="block text-[11px] leading-tight text-[#7a7a93]">{a.unlocks}</small>
              </span>
              <span className="rounded-full border border-edge px-2 py-0.5 text-[10.5px] text-muted">Soon</span>
            </div>
          ))}
        </div>
        <button type="button" onClick={onDone} className="mt-auto self-end pt-2 text-xs text-muted hover:text-[#e7e7f0]">
          Show my store →
        </button>
      </aside>
    </>
  );
}
