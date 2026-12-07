"use client";

/**
 * People (Customers in the sidebar): full-height 3D funnel and the Command globe, both on Command's space background,
 * with a right-side panel. Mockup: docs/mockups/people-v2.html. Endpoints: docs/people-panels.md.
 * Every state is in the URL (docs/routing.md): view, theme, step, country, tab, from, days.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  DEV_MERCHANT, getCustomer, getPeopleCountryDots, getPeopleCountryTab, getPeopleFunnel, getPeopleGlobe, getPeopleStepTab,
  type CustomerCard, type PeopleDot, type PeopleFunnel, type PeopleGlobe, type PeopleTab, type PeopleTabOut, type PeopleTheme, type PeopleWindow,
} from "@/lib/api";
import { cached, cachedLoad } from "@/components/shared/Load";
import CustomerPanel from "@/components/command/CustomerPanel";
import { useSourceLabel } from "@/lib/dataSource";
import { PeopleScene } from "./scene";
import { paintSpace } from "./space";
import GlobeView from "./PeopleGlobe";
import { KumoLater, Section, TABS, Tiles, daysTxt, fmt, kumoTiles, type Tile } from "./Panel";
import "./people.css";

const THEMES: PeopleTheme[] = ["repeat", "spend", "range", "first90"];
const WINDOWS: [PeopleWindow, string][] = [["all", "Any time"], ["12m", "Last 12 months"], ["6m", "Last 6 months"]];
const WIN_TXT: Record<PeopleWindow, string> = { all: "all customers", "12m": "started in the last 12 months", "6m": "started in the last 6 months" };

function useIdle(ms: number) {
  const [idle, setIdle] = useState(false);
  useEffect(() => {
    let t = setTimeout(() => setIdle(true), ms);
    const wake = () => { clearTimeout(t); setIdle(false); t = setTimeout(() => setIdle(true), ms); };
    const evs = ["pointermove", "pointerdown", "wheel", "keydown", "touchstart"] as const;
    evs.forEach((e) => addEventListener(e, wake, { passive: true }));
    return () => { clearTimeout(t); evs.forEach((e) => removeEventListener(e, wake)); };
  }, [ms]);
  return idle;
}

export default function People() {
  const router = useRouter(), pathname = usePathname() ?? "/customers", sp = useSearchParams();
  const view = sp.get("view") === "globe" ? "globe" : "funnel";
  const theme = (THEMES.includes(sp.get("theme") as PeopleTheme) ? sp.get("theme") : "repeat") as PeopleTheme;
  const win = (["all", "12m", "6m"].includes(sp.get("from") ?? "") ? sp.get("from") : "all") as PeopleWindow;
  const urlDays = Math.min(14, Math.max(1, Number(sp.get("days")) || 14));
  const stepRaw = sp.get("step"), step = view === "funnel" && stepRaw != null && /^\d+$/.test(stepRaw) ? Number(stepRaw) : null;
  const country = view === "globe" ? sp.get("country") : null;
  const tab = (TABS.some(([t]) => t === sp.get("tab")) ? sp.get("tab") : "overview") as PeopleTab;
  const source = useSourceLabel();

  const [hz, setHz] = useState(urlDays);
  // nobody has touched the page for a while: the funnel and the globe show themselves (stops on any move)
  const idle = useIdle(12000);
  useEffect(() => setHz(urlDays), [urlDays]);
  const setParams = useCallback((patch: Record<string, string | null>, push = false) => {
    const q = new URLSearchParams(sp.toString());
    for (const [k, v] of Object.entries(patch)) (v == null ? q.delete(k) : q.set(k, v));
    const url = `${pathname}${q.toString() ? `?${q}` : ""}`;
    if (push) router.push(url, { scroll: false });
    else router.replace(url, { scroll: false });
  }, [sp, pathname, router]);

  // ---------------- data
  const [funnel, setFunnel] = useState<PeopleFunnel | null>(null);
  const [globe, setGlobe] = useState<PeopleGlobe | null>(null);
  const [centroids, setCentroids] = useState<Record<string, [number, number]> | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    setErr(null);
    // both views load at once (each answer is cached), so switching between Funnel and Globe does not wait
    const fk = `people-funnel:${DEV_MERCHANT}:${theme}:${win}`, gk = `people-globe:${DEV_MERCHANT}:${win}`;
    setFunnel((f) => cached<PeopleFunnel>(fk) ?? f);
    setGlobe((g) => cached<PeopleGlobe>(gk) ?? g);
    cachedLoad(fk, () => getPeopleFunnel(DEV_MERCHANT, theme, win)).then((d) => live && setFunnel(d)).catch((e) => live && view === "funnel" && setErr(e.message));
    cachedLoad(gk, () => getPeopleGlobe(DEV_MERCHANT, win)).then((d) => live && setGlobe(d)).catch((e) => live && view === "globe" && setErr(e.message));
    return () => { live = false; };
  }, [view, theme, win]);
  useEffect(() => {
    cachedLoad("people-world", () => fetch("/people/world-110m.json").then((r) => r.json() as Promise<{ centroids: Record<string, [number, number]> }>))
      .then((w) => setCentroids(w.centroids)).catch(() => setErr("Could not load the map."));
  }, []);

  // ---------------- scene
  const canvasRef = useRef<HTMLCanvasElement>(null), labelsRef = useRef<HTMLDivElement>(null), sceneRef = useRef<PeopleScene | null>(null);
  const spaceRef = useRef<HTMLCanvasElement>(null);
  const pickRef = useRef<(i: number | null) => void>(() => {});
  useEffect(() => {
    if (!canvasRef.current || !labelsRef.current) return;
    const s = new PeopleScene(canvasRef.current, labelsRef.current, (i) => pickRef.current(i));
    sceneRef.current = s;
    return () => { s.dispose(); sceneRef.current = null; };
  }, []);
  useEffect(() => {
    if (!spaceRef.current) return;
    return paintSpace(spaceRef.current);
  }, []);
  const funnelReady = view === "funnel" && funnel?.theme === theme && funnel.window === win ? funnel : null;
  const globeReady = view === "globe" && globe?.window === win && centroids ? globe : null;
  useEffect(() => {
    const s = sceneRef.current;
    if (!s || !funnelReady) return;
    s.showFunnel(funnelReady.steps.map((x) => ({ label: x.label, reached: x.reached, went: x.went, stuck: x.stuck, days: x.days, likelyByDay: x.likely_by_day, bands: x.bands })), hz);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [funnelReady]);
  useEffect(() => { sceneRef.current?.setDays(hz); }, [hz]);
  useEffect(() => { sceneRef.current?.tour(view === "funnel" && idle && step == null && !!funnelReady); }, [view, idle, step, funnelReady]);
  const countryIdx = globeReady && country ? globeReady.countries.findIndex((c) => c.iso === country) : -1;
  const focusIdx = view === "funnel" ? (funnelReady && step != null && step < funnelReady.steps.length ? step : null) : countryIdx >= 0 ? countryIdx : null;
  useEffect(() => {
    const s = sceneRef.current;
    if (!s || view !== "funnel") return;
    if (focusIdx == null) s.unfocus();
    else s.focus(focusIdx);
  }, [focusIdx, funnelReady, view]);
  pickRef.current = (i) => {
    if (view !== "funnel") return;
    if (i == null) return setParams({ step: null, tab: null }, true);
    setParams({ step: String(i) }, true);
  };
  const close = () => { setCustomerId(null); setParams({ step: null, country: null, tab: null }, true); };
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape" && focusIdx != null) close(); };
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  });

  // ---------------- panel data (refetched when the slider settles: city and region lists depend on the days)
  const [panel, setPanel] = useState<PeopleTabOut | null>(null);
  const [panelKey, setPanelKey] = useState("");
  const [settled, setSettled] = useState(hz);
  useEffect(() => { const t = setTimeout(() => setSettled(hz), 250); return () => clearTimeout(t); }, [hz]);
  const wantKey = focusIdx == null ? "" : `${view}|${theme}|${step}|${country}|${tab}|${win}|${settled}`;
  useEffect(() => {
    if (!wantKey) { setPanel(null); return; }
    let live = true;
    const p = view === "funnel" ? getPeopleStepTab(DEV_MERCHANT, theme, step as number, tab, win, settled) : getPeopleCountryTab(DEV_MERCHANT, country as string, tab, win, settled);
    p.then((d) => { if (live) { setPanel(d); setPanelKey(wantKey); } }).catch(() => live && setPanel(null));
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wantKey]);
  const [dots, setDots] = useState<PeopleDot[] | null>(null);
  useEffect(() => {
    setDots(null);
    if (view !== "globe" || !country) return;
    let live = true;
    getPeopleCountryDots(DEV_MERCHANT, country, win, settled).then((d) => live && setDots(d.dots)).catch(() => {});
    return () => { live = false; };
  }, [view, country, win, settled]);
  const [cities, setCities] = useState<{ name: string; likely: number; lat: number | null; lng: number | null }[]>([]);
  useEffect(() => {
    const where = panel?.sections.find((s) => s.key === "where");
    if (view !== "globe" || !country) setCities([]);
    else if (where?.state === "ready") setCities(where.data);
  }, [panel, view, country]);
  // a customer dot opens Command's customer card in the panel
  const [customerId, setCustomerId] = useState<string | null>(null);
  const [card, setCard] = useState<CustomerCard | null>(null);
  const [cardErr, setCardErr] = useState<string | null>(null);
  useEffect(() => {
    setCard(null); setCardErr(null);
    if (!customerId) return;
    let live = true;
    const key = `customer:${DEV_MERCHANT}:${customerId}`;
    setCard(cached<CustomerCard>(key));
    cachedLoad(key, () => getCustomer(DEV_MERCHANT, customerId)).then((c) => live && setCard(c), (e: unknown) => live && setCardErr(e instanceof Error ? e.message : "Could not load."));
    return () => { live = false; };
  }, [customerId]);
  useEffect(() => { setCustomerId(null); }, [country]);

  // ---------------- words
  const kumoRun = (funnelReady ?? globeReady)?.kumo_state === "sample";
  const sample = kumoRun;
  const hero = useMemo(() => {
    if (funnelReady) {
      const st = funnelReady.steps, k = st.reduce((a, x) => a + (x.likely_by_day ? x.likely_by_day[hz - 1] : 0), 0);
      const drop = [...st.slice(0, -1)].sort((a, b) => b.stuck - a.stuck)[0];
      return {
        eb: `${funnelReady.name} · ${WIN_TXT[win]}`,
        h: <><b>{fmt(st[1]?.reached ?? 0)}</b> of {fmt(st[0].reached)} {funnelReady.hero}.{kumoRun && <> <span className="k">{fmt(k)}</span> customers are likely to order in the next {daysTxt(hz)}.</>}</>,
        kpis: [[`Customers in this funnel`, fmt(st[0].reached)], [`Reached ${st[1]?.label.toLowerCase()}`, fmt(st[1]?.reached ?? 0)], ["Step where most stopped", `${drop?.label} · ${fmt(drop?.stuck ?? 0)}`],
          ...(kumoRun ? [[`Likely to order in the next ${daysTxt(hz)} · Kumo`, fmt(k), "k"]] : [])] as string[][],
      };
    }
    if (globeReady) {
      const cs = globeReady.countries, l = (i: number) => (cs[i]?.likely_by_day ? cs[i].likely_by_day![hz - 1] : 0);
      const total = cs.reduce((a, _, i) => a + l(i), 0), abroad = cs.slice(1).map((c, i) => [c.name, l(i + 1)] as [string, number]).sort((a, b) => b[1] - a[1])[0];
      return {
        eb: `Where customers come back · ${WIN_TXT[win]}`,
        h: kumoRun
          ? <><span className="k">{fmt(total)}</span> customers are likely to order in the next {daysTxt(hz)}: <b>{fmt(l(0))}</b> in {cs[0]?.name}, <b>{fmt(total - l(0))}</b> abroad{abroad ? `, most in ${abroad[0]}` : ""}.</>
          : <>Customers in <b>{cs.length}</b> countries; <b>{cs[0]?.name}</b> has the most ({fmt(cs[0]?.customers ?? 0)}).</>,
        kpis: [["Countries with customers", fmt(cs.length)], [`Customers outside ${cs[0]?.name}`, fmt(cs.slice(1).reduce((a, c) => a + c.customers, 0))],
          ...(kumoRun ? [[`Likely to order in the next ${daysTxt(hz)} · Kumo`, fmt(total), "k"]] : [])] as string[][],
      };
    }
    return null;
  }, [funnelReady, globeReady, hz, win, kumoRun]);

  // ---------------- panel tiles
  let title = "", sub = "", tiles: Tile[] = [];
  if (focusIdx != null && funnelReady) {
    const st = funnelReady.steps, s = st[focusIdx], nx = st[focusIdx + 1];
    title = s.label;
    sub = `${fmt(s.stuck)} customers ${nx ? "stopped at this step" : "reached the end"} · ${funnelReady.name}`;
    tiles = [...kumoTiles(s, hz, "at this step")];
    if (nx) tiles.push(
      ...(s.likely_next_step != null ? [{ value: fmt(s.likely_next_step), label: `customers likely to reach ${nx.label.toLowerCase()} in the next 14 days`, sub: `of ${fmt(s.stuck)} at this step`, source: "kumo_relational" as const }] : []),
      { value: fmt(s.went), label: `customers went on to ${nx.label.toLowerCase()}`, sub: `of ${fmt(s.reached)}${s.days != null ? ` · usually after ${s.days} days` : ""}`, source: "shopify" });
  } else if (focusIdx != null && globeReady) {
    const c = globeReady.countries[focusIdx];
    title = c.name;
    sub = `${fmt(c.customers)} customers`;
    tiles = [...kumoTiles(c, hz, `in ${c.name}`),
      { value: fmt(c.came_back), label: "customers ordered again", sub: `of ${fmt(c.customers)} in ${c.name}`, source: "shopify" },
      { value: fmt(c.one_order), label: "customers ordered once", sub: `of ${fmt(c.customers)} in ${c.name}`, source: "shopify" }];
  }
  // the Overview tiles Kumo adds after its first run, named once in the "After Kumo's first run" list
  const laterTiles = focusIdx == null ? [] : [`Customers likely to order in the next ${daysTxt(hz)}`, "Regulars unlikely to order in the next 14 days",
    ...(view === "funnel" && funnelReady?.steps[focusIdx + 1] ? [`Likely to reach ${funnelReady.steps[focusIdx + 1].label.toLowerCase()}`] : [])];
  const panelFresh = panel && panelKey.split("|").slice(0, 6).join("|") === wantKey.split("|").slice(0, 6).join("|");

  return (
    <div className="pp-root">
      <canvas ref={spaceRef} className="pp-canvas pp-space" aria-hidden="true" />
      <canvas ref={canvasRef} className="pp-canvas" style={{ visibility: view === "funnel" ? "visible" : "hidden" }} />
      <div ref={labelsRef} className="pp-labels" style={{ visibility: view === "funnel" ? "visible" : "hidden" }} />
      {view === "globe" && globeReady && centroids && (
        <div className="pp-map">
          <GlobeView tour={idle && !country} countries={globeReady.countries} centroids={centroids} hz={hz} kumoRun={globeReady.kumo_state === "sample"} selected={country}
            onSelect={(iso) => setParams(iso ? { country: iso } : { country: null, tab: null }, true)} dots={dots} cities={cities} insetRight={406}
            onCustomer={(id) => setCustomerId(id)} />
        </div>
      )}

      <div className="pp-ctrl">
        <div className="pp-seg">
          {(["funnel", "globe"] as const).map((v) => (
            <button key={v} className={view === v ? "on" : ""} onClick={() => setParams({ view: v === "funnel" ? null : "globe", step: null, country: null, tab: null })}>{v === "funnel" ? "Funnel" : "Globe"}</button>
          ))}
        </div>
        <div className="pp-row"><label>Customers who started</label>
          <div className="pp-seg">{WINDOWS.map(([w, l]) => <button key={w} className={win === w ? "on" : ""} onClick={() => setParams({ from: w === "all" ? null : w })}>{l}</button>)}</div>
        </div>
        <div className={`pp-row${hero && !kumoRun ? " off" : ""}`} title={hero && !kumoRun ? "Kumo hasn't run on this shop yet" : undefined}><label>Kumo looks ahead</label>
          <div className="pp-hz">
            <input type="range" min={1} max={14} value={hz} aria-label="Days Kumo looks ahead"
              onChange={(e) => setHz(Number(e.target.value))} onPointerUp={() => setParams({ days: hz === 14 ? null : String(hz) })} onKeyUp={() => setParams({ days: hz === 14 ? null : String(hz) })} />
            <div className="pp-ticks"><span>1 day</span><span>7</span><span>14 days</span></div>
          </div>
          <b className="pp-hzv">{daysTxt(hz)}</b>
        </div>
      </div>

      {hero && (
        <div className="pp-hero">
          <div className="pp-eb">{hero.eb} · {source}</div>
          <h1>{hero.h}</h1>
          <div className="pp-kpis">{hero.kpis.map(([a, b, k]) => <div key={a} className={`pp-kpi${k ? " k" : ""}`}><span>{a}</span><b>{b}</b></div>)}</div>
        </div>
      )}
      {err && <div className="pp-err">{err}</div>}
      {!hero && !err && <div className="pp-loading">Loading customers…</div>}

      {focusIdx != null && <button className="pp-back" onClick={close}>← Back to the whole view</button>}

      <div className="pp-read">
        {view === "funnel" ? (
          <>
            <span><i style={{ background: "#7fb2ff" }} /><b>Each ring</b> = customers who got to that step · narrower = fewer</span>
            <span><i style={{ background: "#b49cff" }} /><b>Points</b> = customers who stopped there{kumoRun ? ", coloured by Kumo's chance to order" : ""}</span>
            <span className="dim">Click a step to zoom in · drag to turn</span>
          </>
        ) : focusIdx != null ? (
          <>
            {kumoRun ? (
              <>
                <span><i style={{ background: "#4ade80" }} /><b>Green dots</b> = customers likely to order within {daysTxt(hz)}</span>
                <span><i style={{ background: "#5a6aa8" }} /><b>Blue-grey dots</b> = the other customers, at their shipping address</span>
              </>
            ) : <span><i style={{ background: "#4ade80" }} /><b>Each dot</b> = one customer at their shipping address, as on Command</span>}
            <span className="dim">Hover a dot for the customer · click for their card</span>
          </>
        ) : (
          <>
            <span><i style={{ background: "#4f7fe6" }} /><b>Column height</b> = customers in that country</span>
            {kumoRun && <span><i style={{ background: "#a98bff" }} /><b>Violet top</b> = likely to order in the next {daysTxt(hz)}</span>}
            {kumoRun && <span><i style={{ background: "transparent", border: "1.5px solid #c9cfff" }} /><b>Ring</b> = regulars Kumo doesn&apos;t expect back in 14 days</span>}
            <span className="dim">Click a column to open the country</span>
          </>
        )}
      </div>

      <div className="pp-dock">
        {view === "funnel" && funnelReady && (
          <>
            {funnelReady.themes.map((t) => (
              <button key={t.id} className={`pp-card${t.id === theme ? " on" : ""}`} onClick={() => setParams({ theme: t.id === "repeat" ? null : t.id, step: null, tab: null })}>
                <div className="t">{t.name}</div><div className="q">{t.q}</div><div className="n"><b>{fmt(t.second)}</b> of {fmt(t.first)} {t.hero}</div>
              </button>
            ))}
            <div className="pp-card off"><div className="t">Visitors to customers</div><div className="q">How do visitors become customers?</div><div className="n">Needs visit and checkout data</div></div>
          </>
        )}
        {view === "globe" && globeReady && globeReady.countries.slice(0, 10).map((c, i) => (
          <button key={c.iso} className={`pp-card${focusIdx === i ? " on" : ""}`} onClick={() => setParams({ country: c.iso }, true)}>
            <div className="t">{c.name}</div><div className="q">{fmt(c.customers)} customers · {fmt(c.came_back)} ordered again</div>
            {c.likely_by_day && <div className="n"><b className="k">{fmt(c.likely_by_day[hz - 1])}</b> likely to order in {daysTxt(hz)}</div>}
          </button>
        ))}
      </div>

      <aside className={`pp-panel${focusIdx != null ? " on" : ""}`} aria-hidden={focusIdx == null}>
        <div className="pp-ph">
          <button className="x" onClick={close} aria-label="Close">✕</button>
          <h2>{title}</h2>
          <div className="sub">{sub}</div>
        </div>
        {!customerId && <div className="pp-pt">{TABS.map(([t, l]) => <button key={t} className={tab === t ? "on" : ""} onClick={() => setParams({ tab: t === "overview" ? null : t })}>{l}</button>)}</div>}
        {customerId ? (
          <div className="pp-pb panel-scroll">
            <CustomerPanel card={card} loading={!card && !cardErr} error={cardErr} onBack={() => setCustomerId(null)} onOpen={(id) => setCustomerId(id)} backLabel={`← ${title}`} />
          </div>
        ) : (
        <div className="pp-pb panel-scroll">
          {sample && <div className="pp-sample">Kumo numbers are a sample (local only) until Kumo runs on this shop.</div>}
          {tab === "overview" && <Tiles tiles={tiles} />}
          {!panelFresh ? <div className="pp-muted">Loading…</div> : panel!.state === "too_few" ? <div className="pp-muted">Too few customers here to show.</div> :
            <>
              {panel!.sections.filter((s) => s.state !== "not_run").map((s) => <Section key={s.key} s={s} hz={hz} today={panel!.today} />)}
              <KumoLater items={panel!.sections.filter((s) => s.state === "not_run")} extra={tab === "overview" && !kumoRun ? laterTiles : []} />
            </>}
        </div>
        )}
      </aside>
    </div>
  );
}
