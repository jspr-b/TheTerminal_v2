"use client";

/**
 * Customers globe: the same Mapbox globe as Command (style, space and stars, sway, zoom limits, customer-dot rules).
 * Overview: the globe is tilted and every country is a real 3D column standing on it (Mapbox fill-extrusion, so it grows
 * with the zoom like the map): height = customers, violet top = likely to order within the slider's days, a glow on the
 * ground, a slow ring where regulars are not expected back, labels floating at the top. A country: the view turns flat
 * (Command), columns go, one dot per customer at their shipping address (green = likely to order, grey-blue = the rest),
 * city labels, hover a dot for the customer, click it for their card.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import MapGL, { Layer, Marker, Source, type MapMouseEvent, type MapRef, type ViewStateChangeEvent } from "react-map-gl/mapbox";
import "mapbox-gl/dist/mapbox-gl.css";
import { MAPBOX_TOKEN, type PeopleCountry, type PeopleDot } from "@/lib/api";
import { CUSTOMER_DOT_PAINT, CUSTOMER_HIT_PAINT, GLOBE_STYLE, HOME_ZOOM, IDLE_MS, MAX_ZOOM, MIN_ZOOM, SWAY_MAX_ZOOM, styleTerminalGlobe } from "@/components/shared/terminalGlobe";
import { daysTxt, fmt } from "./Panel";

// Small places missing from the 1:110m map, and countries whose largest shape is not where customers are.
const EXTRA: Record<string, [number, number]> = {
  "Channel Islands": [49.3, -2.3], Malta: [35.9, 14.4], Singapore: [1.35, 103.8], Bahrain: [26, 50.5], "Hong Kong": [22.3, 114.2],
  France: [46.6, 2.4], Norway: [61, 9], "United States of America": [39, -98], Bermuda: [32.3, -64.8],
};
// Overview camera: tilted, so the columns stand up (straight down they would point at you and look flat).
// Opening a country goes back to Command's flat view for the dots.
const HOME_PITCH = 50;
const HOME_SOUTH = 3; // look from a little south of the countries so the tall columns fit above them
// Column size in metres, so columns are part of the map and grow and shrink with the zoom.
// Height and radius follow √(customers / the biggest country's customers).
const COL_H = (f: number) => (140 + f * 1500) * 1000;
const COL_R_KM = (f: number) => 55 + f * 75;
const KM_PX_HOME = (512 * 2 ** HOME_ZOOM) / 40075; // px per km on the globe at the home zoom

function circle(lng: number, lat: number, km: number, n = 40): [number, number][][] {
  const ring: [number, number][] = [];
  for (let k = 0; k <= n; k++) {
    const a = (k / n) * 2 * Math.PI;
    ring.push([lng + (km / 111.32 / Math.cos((lat * Math.PI) / 180)) * Math.cos(a), lat + (km / 110.57) * Math.sin(a)]);
  }
  return [ring];
}
const OTHER_PAINT = { ...CUSTOMER_DOT_PAINT, "circle-color": "#5a6aa8", "circle-stroke-color": "#141a33", "circle-opacity": 0.75 };

export default function PeopleGlobe({
  countries, centroids, hz, kumoRun, selected, onSelect, dots, cities, insetRight, onCustomer, tour = false,
}: {
  /** Nobody is touching the page: visit the biggest countries one by one, lighting each column and its label. */
  tour?: boolean;
  countries: PeopleCountry[];
  centroids: Record<string, [number, number]>;
  hz: number;
  kumoRun: boolean;
  selected: string | null;
  onSelect: (iso: string | null) => void;
  dots: PeopleDot[] | null;
  cities: { name: string; likely: number; lat: number | null; lng: number | null }[];
  insetRight: number;
  onCustomer: (id: string) => void;
}) {
  const mapRef = useRef<MapRef | null>(null);
  const [ready, setReady] = useState(false);
  const [tip, setTip] = useState<{ x: number; y: number; dots: PeopleDot[] } | null>(null);
  const [hoverIso, setHoverIso] = useState<string | null>(null);
  const [tourIso, setTourIso] = useState<string | null>(null);
  const selectedRef = useRef(selected);
  selectedRef.current = selected;
  const motion = useRef({ t0: 0, lastTouch: 0, dragging: false, hold: false, hovering: false, home: [0, 45] as [number, number] });
  motion.current.hold = selected !== null;

  const placed = useMemo(() => countries.flatMap((c) => {
    const ce = EXTRA[c.name] ?? centroids[c.name];
    return ce ? [{ c, lat: ce[0], lng: ce[1] }] : [];
  }), [countries, centroids]);
  const maxC = Math.max(1, ...placed.map((p) => p.c.customers));
  const likely = useCallback((c: PeopleCountry) => (c.likely_by_day ? c.likely_by_day[hz - 1] : null), [hz]);
  // labels: the three biggest countries and the abroad country with the most likely buyers; others on hover
  const labelled = useMemo(() => {
    const s = [...placed].sort((a, b) => b.c.customers - a.c.customers);
    const abroad = s.slice(1).sort((a, b) => (likely(b.c) ?? b.c.customers) - (likely(a.c) ?? a.c.customers))[0];
    return new Set([...s.slice(0, 3), ...(abroad ? [abroad] : [])].map((p) => p.c.iso));
  }, [placed, likely]);

  // Home: the customer-weighted middle of the countries.
  const home = useMemo<[number, number]>(() => {
    let w = 0, x = 0, y = 0;
    for (const p of placed) { const k = Math.sqrt(p.c.customers); w += k; x += p.lng * k; y += p.lat * k; }
    return w ? [x / w, y / w - HOME_SOUTH] : [0, 45];
  }, [placed]);
  motion.current.home = home;

  // Showcase: every 4.5 s the next of the 6 biggest countries lights up and the globe sways over it; any move ends it.
  useEffect(() => {
    const map = mapRef.current?.getMap();
    if (!tour || !ready || !map) { setTourIso(null); motion.current.home = home; return; }
    const order = [...placed].sort((a, b) => b.c.customers - a.c.customers).slice(0, 6);
    let k = 0;
    const show = () => {
      const p = order[k++ % order.length];
      setTourIso(p.c.iso);
      motion.current.home = [p.lng, p.lat - HOME_SOUTH];
      motion.current.t0 = performance.now();
      map.easeTo({ center: [p.lng, p.lat - HOME_SOUTH], zoom: HOME_ZOOM + 0.35, pitch: HOME_PITCH, duration: 2600 });
    };
    show();
    const t = setInterval(show, 4500);
    return () => { clearInterval(t); setTourIso(null); motion.current.home = home; };
  }, [tour, ready, placed, home]);

  const handleLoad = useCallback(() => {
    const map = mapRef.current?.getMap();
    if (!map) return;
    styleTerminalGlobe(map);
    // light for the 3D columns only (the flat map layers are not lit)
    map.setLights([
      { id: "pp-ambient", type: "ambient", properties: { color: "#b9c4ff", intensity: 0.55 } },
      { id: "pp-sun", type: "directional", properties: { direction: [210, 35], color: "#ffffff", intensity: 0.75, "cast-shadows": false } },
    ]);
    map.jumpTo({ center: motion.current.home, zoom: HOME_ZOOM, pitch: selectedRef.current ? 0 : HOME_PITCH });
    if (process.env.NODE_ENV !== "production") (window as unknown as { __peopleMap?: unknown }).__peopleMap = map;   // dev checks only
    setReady(true);
  }, []);

  const goHome = useCallback(() => {
    const map = mapRef.current?.getMap();
    if (!map) return;
    motion.current.t0 = performance.now();
    motion.current.lastTouch = 0;
    map.easeTo({ center: home, zoom: HOME_ZOOM, pitch: HOME_PITCH, padding: { top: 0, left: 0, bottom: 0, right: 0 }, duration: 1300 });
  }, [home]);

  // Command's motion: a slow sway over the selling region; holds still while a country is open, while you
  // hover a dot or drag, and when zoomed in close.
  useEffect(() => {
    if (!ready) return;
    const map = mapRef.current?.getMap();
    if (!map) return;
    let raf = 0;
    const tick = (now: number) => {
      const m = motion.current;
      const still = m.hold || m.hovering || m.dragging || map.getZoom() > SWAY_MAX_ZOOM;
      if (still) m.lastTouch = Math.max(m.lastTouch, now - IDLE_MS + 1500);
      else if (now - m.lastTouch > IDLE_MS && !map.isEasing()) {
        const t = (now - m.t0) / 1000;
        const target: [number, number] = [m.home[0] + 12 * Math.sin(t / 9.5), m.home[1] + 3 * Math.sin(t / 13)];
        const c = map.getCenter();
        map.jumpTo({ center: [c.lng + (target[0] - c.lng) * 0.02, c.lat + (target[1] - c.lat) * 0.02] });
      }
      if (!m.hold && map.getLayer("pp-ring")) {
        // a ring spreads out from the column's foot every 2.6 s, sized with the map like the column
        const ph = (now % 2600) / 2600, k = 2 ** (map.getZoom() - HOME_ZOOM);
        map.setPaintProperty("pp-ring", "circle-radius", ["*", ["get", "rpx"], k * (1.4 + ph * 2.2)]);
        map.setPaintProperty("pp-ring", "circle-stroke-opacity", 0.85 * (1 - ph));
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [ready]);

  // Open a country: fly to it; once its customers arrive, fit them (middle 90%, so one far-away address does not shrink the view).
  const fitted = useRef<string | null>(null);
  useEffect(() => {
    const map = mapRef.current?.getMap();
    if (!map || !ready) return;
    if (!selected) { fitted.current = null; goHome(); return; }
    const p = placed.find((x) => x.c.iso === selected);
    if (p && fitted.current !== selected) map.easeTo({ center: [p.lng, p.lat], zoom: 4, pitch: 0, padding: { top: 60, left: 60, bottom: 160, right: insetRight + 40 }, duration: 1200 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected, ready]);
  useEffect(() => {
    const map = mapRef.current?.getMap();
    if (!map || !ready || !selected || !dots?.length || fitted.current === selected) return;
    fitted.current = selected;
    const q = (v: number[], f: number) => { const s = [...v].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.max(0, Math.round(f * (s.length - 1))))]; };
    const lons = dots.map((d) => d.lng), lats = dots.map((d) => d.lat);
    map.fitBounds([[q(lons, 0.05), q(lats, 0.05)], [q(lons, 0.95), q(lats, 0.95)]], { padding: { top: 70, left: 70, bottom: 170, right: insetRight + 50 }, maxZoom: 9, pitch: 0, duration: 1400 });
  }, [dots, selected, ready, insetRight]);

  // The columns: body (customers) and violet top (likely to order within the slider's days), plus a point per country
  // for the floating label and the ground ring. Rebuilt when the slider, the data or the hovered country change.
  const cols = useMemo(() => {
    type Feat = { type: "Feature"; properties: Record<string, string | number>; geometry: { type: "Polygon"; coordinates: [number, number][][] } | { type: "Point"; coordinates: [number, number] } };
    const bodies: Feat[] = [], points: Feat[] = [];
    if (!selected) for (const { c, lat, lng } of placed) {
      const f = Math.sqrt(c.customers / maxC), h = COL_H(f), r = COL_R_KM(f), l = likely(c);
      const top = l == null ? 0 : Math.max(h * 0.06, h * Math.min(1, (l / Math.max(1, c.customers)) * 2.2));
      const hot = hoverIso === c.iso || tourIso === c.iso ? 1 : 0;
      bodies.push({ type: "Feature", properties: { iso: c.iso, h, split: h - top, top: top > 0 ? 1 : 0, hot }, geometry: { type: "Polygon", coordinates: circle(lng, lat, r) } });
      points.push({
        type: "Feature",
        properties: {
          iso: c.iso, name: c.name, h, rpx: r * KM_PX_HOME, quiet: kumoRun && c.quiet_regulars ? 1 : 0, show: labelled.has(c.iso) || hot ? 1 : 0,
          l1: `${fmt(c.customers)} customers`, l2: l == null ? "" : `${fmt(l)} likely to order in ${daysTxt(hz)}`,
        },
        geometry: { type: "Point", coordinates: [lng, lat] },
      });
    }
    return { bodies: { type: "FeatureCollection" as const, features: bodies }, points: { type: "FeatureCollection" as const, features: points } };
  }, [placed, maxC, likely, hoverIso, tourIso, labelled, kumoRun, hz, selected]);

  const dotData = useMemo(() => ({
    type: "FeatureCollection" as const,
    features: (selected && dots ? dots : []).map((d, i) => ({ type: "Feature" as const, geometry: { type: "Point" as const, coordinates: [d.lng, d.lat] }, properties: { i, likely: !kumoRun || d.likely ? 1 : 0 } })),
  }), [dots, selected, kumoRun]);
  const hits = useCallback((e: MapMouseEvent) => (e.features ?? []).flatMap((f) => {
    const i = (f as { properties?: Record<string, unknown> | null }).properties?.i;
    return typeof i === "number" && dots?.[i] ? [dots[i]] : [];
  }), [dots]);

  // the country under the pointer, if it is on a column
  const colIso = (e: MapMouseEvent): string | null => {
    for (const f of e.features ?? []) {
      const g = f as { layer?: { id?: string }; properties?: Record<string, unknown> | null };
      if (g.layer?.id?.startsWith("pp-col") && typeof g.properties?.iso === "string") return g.properties.iso;
    }
    return null;
  };
  const touch = useCallback((e: ViewStateChangeEvent) => {
    if ("originalEvent" in e && e.originalEvent) motion.current.lastTouch = performance.now();
  }, []);
  const zoomBy = (d: number) => {
    const map = mapRef.current?.getMap();
    if (!map) return;
    motion.current.lastTouch = performance.now();
    map.easeTo({ zoom: Math.max(MIN_ZOOM, Math.min(MAX_ZOOM, map.getZoom() + d)), duration: 300 });
  };

  return (
    <>
      <MapGL
        ref={mapRef}
        mapboxAccessToken={MAPBOX_TOKEN}
        initialViewState={{ longitude: 5, latitude: 45, zoom: HOME_ZOOM, pitch: HOME_PITCH, bearing: 0 }}
        style={{ position: "absolute", inset: 0 }}
        mapStyle={GLOBE_STYLE}
        projection="globe"
        onLoad={handleLoad}
        interactiveLayerIds={ready ? ["pp-dots-hit", "pp-col-body", "pp-col-top"] : []}
        cursor={tip || hoverIso ? "pointer" : "grab"}
        onMouseMove={(e) => {
          const iso = colIso(e);
          if (iso !== hoverIso) setHoverIso(iso);
          const all = iso ? [] : hits(e);
          motion.current.hovering = all.length > 0 || iso !== null;
          setTip(all.length ? { x: e.point.x, y: e.point.y, dots: all } : null);
        }}
        onMouseLeave={() => { motion.current.hovering = false; setTip(null); setHoverIso(null); }}
        onClick={(e) => {
          const iso = colIso(e);
          if (iso) { setHoverIso(null); onSelect(iso); return; }
          const all = hits(e);
          setTip(null);
          if (!all.length) return;
          const lons = all.map((d) => d.lng), lats = all.map((d) => d.lat);
          const spread = Math.max(Math.max(...lons) - Math.min(...lons), Math.max(...lats) - Math.min(...lats));
          const map = mapRef.current?.getMap();
          // several customers under the pointer at different addresses: zoom in on them instead of guessing one (Command's rule)
          if (all.length > 1 && spread > 1e-5 && map && map.getZoom() < MAX_ZOOM - 0.5) {
            motion.current.lastTouch = performance.now();
            map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]], { padding: { top: 80, bottom: 200, left: 80, right: insetRight + 80 }, maxZoom: MAX_ZOOM, duration: 900 });
            return;
          }
          onCustomer(all[0].id);
        }}
        onDragStart={(e) => { motion.current.dragging = true; touch(e); }}
        onDragEnd={(e) => { motion.current.dragging = false; touch(e); }}
        onZoomStart={touch}
        onZoomEnd={touch}
        dragRotate={false}
        minZoom={MIN_ZOOM}
        maxZoom={MAX_ZOOM}
        maxPitch={60}
        minPitch={0}
      >
        {ready && (
          <Source id="pp-dots" type="geojson" data={dotData}>
            <Layer id="pp-dots-other" type="circle" filter={["==", ["get", "likely"], 0]} paint={OTHER_PAINT} />
            <Layer id="pp-dots-likely" type="circle" filter={["==", ["get", "likely"], 1]} paint={CUSTOMER_DOT_PAINT} />
            <Layer id="pp-dots-hit" type="circle" paint={CUSTOMER_HIT_PAINT} />
          </Source>
        )}
        {ready && (
          <Source id="pp-cols" type="geojson" data={cols.bodies}>
            <Layer id="pp-col-body" type="fill-extrusion" paint={{
              "fill-extrusion-color": ["case", ["==", ["get", "hot"], 1], "#8fb4ff", "#4f7fe6"],
              "fill-extrusion-height": ["get", "split"], "fill-extrusion-base": 0, "fill-extrusion-opacity": 0.96,
              "fill-extrusion-vertical-gradient": true, "fill-extrusion-emissive-strength": 0.35,
              "fill-extrusion-flood-light-color": "#5b8cff", "fill-extrusion-flood-light-intensity": 0.9, "fill-extrusion-flood-light-ground-radius": 120000,
              "fill-extrusion-ambient-occlusion-intensity": 0.25,
            }} />
            <Layer id="pp-col-top" type="fill-extrusion" filter={["==", ["get", "top"], 1]} paint={{
              "fill-extrusion-color": ["case", ["==", ["get", "hot"], 1], "#efe9ff", "#b9a2ff"],
              "fill-extrusion-height": ["get", "h"], "fill-extrusion-base": ["get", "split"], "fill-extrusion-opacity": 0.98,
              "fill-extrusion-vertical-gradient": false, "fill-extrusion-emissive-strength": 1,
            }} />
          </Source>
        )}
        {ready && (
          <Source id="pp-col-pts" type="geojson" data={cols.points}>
            <Layer id="pp-ring" type="circle" filter={["==", ["get", "quiet"], 1]} paint={{
              "circle-pitch-alignment": "map", "circle-radius": ["*", ["get", "rpx"], 1.4], "circle-color": "rgba(0,0,0,0)",
              "circle-stroke-width": 1.5, "circle-stroke-color": "#c9cfff", "circle-stroke-opacity": 0.6,
            }} />
            <Layer id="pp-col-label" type="symbol" filter={["==", ["get", "show"], 1]} layout={{
              "text-field": ["case", ["==", ["get", "l2"], ""],
                ["format", ["get", "name"], { "font-scale": 1.05, "text-color": "#ffffff" }, "\n", {}, ["get", "l1"], { "font-scale": 0.85, "text-color": "#c9c9d8" }],
                ["format", ["get", "name"], { "font-scale": 1.05, "text-color": "#ffffff" }, "\n", {}, ["get", "l1"], { "font-scale": 0.85, "text-color": "#c9c9d8" },
                  "\n", {}, ["get", "l2"], { "font-scale": 0.85, "text-color": "#c4b2ff" }]],
              "text-font": ["DIN Pro Medium", "Arial Unicode MS Regular"], "text-size": 13, "text-anchor": "bottom", "text-line-height": 1.25,
              "text-allow-overlap": true, "text-ignore-placement": true,
            }} paint={{ "symbol-z-offset": ["+", ["get", "h"], 50000], "text-halo-color": "rgba(5,5,14,0.92)", "text-halo-width": 1.6, "text-halo-blur": 0.4 }} />
          </Source>
        )}
        {ready && selected && cities.filter((c) => c.lat != null && c.lng != null).slice(0, 5).map((c) => (
          <Marker key={c.name} longitude={c.lng as number} latitude={c.lat as number} anchor="bottom" offset={[0, -8]}>
            <span className="pp-city"><b>{c.name}</b><br /><span className="g">{fmt(c.likely)} likely to order</span></span>
          </Marker>
        ))}
      </MapGL>
      {tip && (
        <div className="pp-tip" style={{ left: tip.x + 14, top: tip.y - 44 }}>
          {tip.dots.length === 1 ? (
            <>
              <b>Customer {tip.dots[0].code}</b> <span className="m">· {tip.dots[0].orders} {tip.dots[0].orders === 1 ? "order" : "orders"}{tip.dots[0].city ? ` · ${tip.dots[0].city}` : ""}</span>
              {kumoRun && <span className={tip.dots[0].likely ? "g" : "m"}>{tip.dots[0].likely ? `Likely to order in ~${daysTxt(tip.dots[0].next_day ?? hz)}` : `Not expected to order in ${daysTxt(hz)}`}</span>}
              <span className="g">Click for the customer card →</span>
            </>
          ) : (
            <>
              <b>{tip.dots.length} customers</b> <span className="m">· {tip.dots[0].city ?? ""}</span>
              <span className="g">Click to zoom in on them →</span>
            </>
          )}
        </div>
      )}
      <div className="pp-mapctl" role="group" aria-label="Map controls">
        {([["+", "Zoom in", () => zoomBy(1)], ["−", "Zoom out", () => zoomBy(-1)], ["⌂", "Back to all countries", () => (selected ? onSelect(null) : goHome())]] as const).map(([label, aria, act]) => (
          <button key={aria} type="button" onClick={act} aria-label={aria} title={aria}>{label}</button>
        ))}
      </div>
    </>
  );
}
