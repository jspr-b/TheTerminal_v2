/**
 * Command's space background, for the Customers funnel: the same near-black as the space around the Command globe
 * (Mapbox fog "space-color" #03030a) with the same few faint stars (Mapbox "star-intensity" 0.22). Static, no data.
 */
export const SPACE_COLOR = "#03030a";

export function paintSpace(canvas: HTMLCanvasElement): () => void {
  const draw = () => {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    const g = canvas.getContext("2d");
    if (!g) return;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = SPACE_COLOR;
    g.fillRect(0, 0, w, h);
    // a few faint stars, about one per 11,000 px², the same every time (seeded)
    let seed = 20261207;
    const rnd = () => {
      seed = (seed + 0x6d2b79f5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    const n = Math.round((w * h) / 11000);
    for (let k = 0; k < n; k++) {
      const x = rnd() * w, y = rnd() * h, r = 0.35 + rnd() * 0.65, a = 0.12 + rnd() * rnd() * 0.5;
      g.fillStyle = `rgba(225,228,255,${a.toFixed(3)})`;
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.fill();
    }
  };
  const ro = new ResizeObserver(draw);
  ro.observe(canvas);
  draw();
  return () => ro.disconnect();
}
