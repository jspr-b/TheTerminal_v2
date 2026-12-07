/**
 * The Terminal's globe: one look for every Mapbox globe in the app (Command, Customers).
 * Same atmosphere, darkening, hidden labels and close-up streets everywhere, so the globes are identical.
 */
import type { CircleLayerSpecification } from "react-map-gl/mapbox";

export const GLOBE_STYLE = "mapbox://styles/mapbox/dark-v11";
export const HOME_ZOOM = 2.7;
export const MIN_ZOOM = 0.9; // zoom out far enough to see the whole globe
export const MAX_ZOOM = 15; // street level: customer dots sit on their shipping address
export const IDLE_MS = 4000; // after you let go, the globe waits this long before drifting back
export const SWAY_MAX_ZOOM = 4; // closer than this the map holds still: the sway is sized for the whole globe

/** Map layers shown only close up, with the zoom they appear at. */
const CLOSE_UP: [string, number][] = [
  ["road-simple", 10], ["bridge-case-simple", 10], ["bridge-simple", 10], ["tunnel-simple", 12],
  ["road-pedestrian", 14], ["bridge-pedestrian", 14], ["road-path", 15], ["bridge-path", 15],
  ["road-rail", 11], ["bridge-rail", 11], ["building", 14],
  ["road-label-simple", 13], ["settlement-subdivision-label", 11], ["settlement-minor-label", 9], ["settlement-major-label", 8],
];

/** Customers: one fixed green point each, the same size at every zoom, at their shipping address (Command's rule). */
export const CUSTOMER_DOT_PAINT: CircleLayerSpecification["paint"] = {
  "circle-radius": 3.5, "circle-color": "#4ade80", "circle-stroke-width": 1, "circle-stroke-color": "#0b2a18", "circle-pitch-alignment": "viewport", "circle-opacity": 0.95,
};
/** The invisible, slightly larger circle under each dot that catches hover and clicks. */
export const CUSTOMER_HIT_PAINT: CircleLayerSpecification["paint"] = { "circle-radius": 6, "circle-opacity": 0 };

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type MapboxMap = any;

/** Same atmosphere and darkening as the first Terminal map. */
export function styleTerminalGlobe(map: MapboxMap) {
  const paint = (layer: string, property: string, value: unknown) => {
    if (map.getLayer(layer)) map.setPaintProperty(layer, property as never, value as never);
  };
  paint("water", "fill-color", "#080812");
  paint("land", "background-color", "#0f0f1a");
  // A thin, crisp rim instead of a wide glow: dark space, a narrow violet-grey horizon.
  // No haze over the land: fog colour = water colour, fog only far away. The rim is one thin line of light.
  // Minimal space behind it: deep dark blue-black with a few faint stars.
  map.setFog({ color: "#080812", "high-color": "#1b1f45", "space-color": "#03030a", "horizon-blend": 0.012, "star-intensity": 0.22, range: [3, 14] });
  paint("admin-0-boundary", "line-color", "#2a2a3e");
  paint("admin-0-boundary", "line-opacity", 0.3);
  paint("admin-1-boundary", "line-opacity", 0.1);
  for (const layer of map.getStyle()?.layers ?? []) {
    if (layer.id.includes("label") || layer.id.includes("poi") || layer.id.includes("road")) {
      map.setLayoutProperty(layer.id, "visibility", layer.id === "country-label" ? "visible" : "none");
    }
    // No nature: parks, land cover, glaciers, hillshade, rivers.
    if (/landuse|landcover|national-park|park|hillshade|wetland|glacier|waterway|building|aeroway|land-structure/.test(layer.id)) {
      map.setLayoutProperty(layer.id, "visibility", "none");
    }
  }
  paint("country-label", "text-opacity", 0.25);
  // Close up (customers at their address): streets, rail, buildings and names, so you can tell where you are.
  // Hidden on the globe, so the overview stays clean. Rail is dashed and violet-grey, roads are plain lines.
  for (const [id, minzoom] of CLOSE_UP) {
    if (!map.getLayer(id)) continue;
    map.setLayoutProperty(id, "visibility", "visible");
    map.setLayerZoomRange(id, minzoom, 24);
  }
  for (const id of ["road-simple", "bridge-simple", "tunnel-simple", "road-pedestrian", "bridge-pedestrian"]) {
    paint(id, "line-color", ["match", ["get", "class"], ["motorway", "trunk", "primary"], "#4a4f7d", ["secondary", "tertiary"], "#393d63", "#2c2f4d"]);
    paint(id, "line-opacity", 1);
  }
  paint("bridge-case-simple", "line-color", "#080812");
  for (const id of ["road-path", "bridge-path"]) {
    paint(id, "line-color", "#2a2d48");
    paint(id, "line-dasharray", [1, 1]);
  }
  for (const id of ["road-rail", "bridge-rail"]) {
    paint(id, "line-color", "#6f6597");
    paint(id, "line-width", ["interpolate", ["linear"], ["zoom"], 12, 0.8, 16, 1.6]);
    paint(id, "line-dasharray", [3, 2]);
  }
  paint("building", "fill-color", "#181a30");
  paint("building", "fill-outline-color", "#24274a");
  paint("building", "fill-opacity", ["interpolate", ["linear"], ["zoom"], 14, 0, 15, 1]);
  for (const id of ["road-label-simple", "settlement-subdivision-label", "settlement-minor-label", "settlement-major-label"]) {
    paint(id, "text-color", id === "road-label-simple" ? "#8d8da6" : "#a9a9c2");
    paint(id, "text-halo-color", "#080812");
    paint(id, "text-halo-width", 1.2);
  }
}
