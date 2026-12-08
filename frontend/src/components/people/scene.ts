/**
 * Customers page funnel (mockup: docs/mockups/people-v2.html). The globe is Mapbox (PeopleGlobe.tsx), like Command.
 * Imperative three.js on a see-through canvas over Command's space background (space.ts); React owns the panel, hero, dock and controls.
 * Labels are DOM elements in `labels`, positioned every frame. The camera only turns a little and drifts back to the front.
 */
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

export interface SceneStep {
  label: string;
  reached: number;
  went: number;
  stuck: number;
  days: number | null;
  /** Customers likely to order within 1..14 days (index 0 = 1 day); null when Kumo has not run. */
  likelyByDay: number[] | null;
  bands: { high: number; medium: number; low: number } | null;
}

const BAND = { high: "#b49cff", medium: "#4f86e0", low: "#465078" };
const fmt = (n: number) => Math.round(n).toLocaleString("en-GB");
const daysTxt = (h: number) => (h === 1 ? "1 day" : `${h} days`);
const ease = (t: number) => t * t * (3 - 2 * t);
const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c] as string);
function pointsMaterial(px: number, size: number) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
    uniforms: { uSel: { value: -1 }, uExp: { value: 1 }, uTime: { value: 0 }, uPx: { value: px }, uSize: { value: size } },
    vertexShader: `attribute float aSeg; attribute float aRise; varying vec3 vC; varying float vA; uniform float uSel, uExp, uTime, uPx, uSize;
      void main(){ vC = color; vec3 p = position; bool on = uSel < -0.5 || abs(aSeg - uSel) < 0.5; vA = on ? 1.0 : 0.07;
        if (uSel > -0.5 && abs(aSeg - uSel) < 0.5) { float a = uTime * 0.18; float c = cos(a), s = sin(a); p.xz = mat2(c, -s, s, c) * p.xz * uExp; }
        if (aRise > 0.0) { float u = fract(uTime * 0.12 + aRise); p += normalize(position) * u * 0.9; vA *= 1.0 - u; }
        vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = uSize * uPx * (16.0 / -mv.z); }`,
    fragmentShader: `varying vec3 vC; varying float vA; void main(){ float r = length(gl_PointCoord - 0.5); if (r > 0.5) discard; gl_FragColor = vec4(vC, smoothstep(0.5, 0.0, r) * 0.85 * vA); }`,
  });
}

function pointsGeometry(P: number[], C: number[], A: number[], R: number[]) {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(C, 3));
  g.setAttribute("aSeg", new THREE.Float32BufferAttribute(A, 1));
  g.setAttribute("aRise", new THREE.Float32BufferAttribute(R, 1));
  return g;
}

interface View {
  pick: THREE.Object3D[];
  home: { pos: THREE.Vector3; target: THREE.Vector3 };
  /** Where the camera rests now: the front view, or the open step. */
  rest(): { pos: THREE.Vector3; target: THREE.Vector3 };
  /** Showcase: light one step (null = none) without opening it. */
  spot(i: number | null): void;
  size: number;
  focus(i: number): void;
  unfocus(): void;
  frame(t: number): void;
  place(): void;
  relabel(hz: number): void;
}

export class PeopleScene {
  private renderer: THREE.WebGLRenderer;
  private camera = new THREE.PerspectiveCamera(36, 1, 0.05, 200);
  private controls: OrbitControls;
  private scene = new THREE.Scene();
  private view: View | null = null;
  private fly: { p0: THREE.Vector3; q0: THREE.Vector3; p1: THREE.Vector3; q1: THREE.Vector3; t0: number; dur: number } | null = null;
  private raf = 0;
  private t0 = performance.now() / 1000;
  private ro: ResizeObserver;
  private down: [number, number] | null = null;
  private ray = new THREE.Raycaster();
  sel: number | null = null;
  private hz = 14;
  private lastTouch = 0;
  private touring = false;
  private tourAt = 0;
  private tourI = -1;
  spotI: number | null = null;

  constructor(private canvas: HTMLCanvasElement, private labels: HTMLDivElement, private onPick: (i: number | null) => void) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
    this.renderer.setClearColor(0x000000, 0);
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.enablePan = false;
    this.controls.rotateSpeed = 0.35;
    this.controls.zoomSpeed = 0.6;
    // The funnel reads top to bottom: you may look a little from the side or from above, never upside down or behind it.
    this.controls.minAzimuthAngle = -0.7;
    this.controls.maxAzimuthAngle = 0.45;
    this.controls.minPolarAngle = 1.0;
    this.controls.maxPolarAngle = 1.52;
    this.controls.addEventListener("start", () => { this.lastTouch = Infinity; });
    this.controls.addEventListener("end", () => { this.lastTouch = performance.now(); });
    this.ro = new ResizeObserver(() => this.resize());
    this.ro.observe(canvas);
    this.resize();
    canvas.addEventListener("pointerdown", this.onDown);
    canvas.addEventListener("pointerup", this.onUp);
    canvas.addEventListener("pointermove", this.onMove);
    const tick = () => {
      this.raf = requestAnimationFrame(tick);
      const now = performance.now() / 1000;
      if (this.fly) {
        const u = ease(Math.min(1, (now - this.fly.t0) / this.fly.dur));
        this.camera.position.lerpVectors(this.fly.p0, this.fly.p1, u);
        this.controls.target.lerpVectors(this.fly.q0, this.fly.q1, u);
        if (u >= 1) this.fly = null;
      }
      // 4 s after you let go, the camera eases back to the front view (or the open step), so the order is always clear again
      if (!this.fly && this.view && this.lastTouch !== Infinity && this.lastTouch > 0 && performance.now() - this.lastTouch > 4000) {
        this.lastTouch = 0;
        const v = this.view.rest();
        this.flyTo(v.pos, v.target, 1.6);
      }
      // showcase: every 4 s the next step lights up, top to bottom, while the camera swings a little
      if (this.touring && this.view && this.sel == null) {
        if (now - this.tourAt > 4) {
          this.tourAt = now;
          this.tourI = (this.tourI + 1) % this.view.size;
          this.view.spot(this.tourI);
        }
        if (!this.fly) {
          const h = this.view.home, a = Math.sin((now - this.t0) / 7) * 0.16, d = h.pos.clone().sub(h.target);
          const p = h.target.clone().add(d.applyAxisAngle(new THREE.Vector3(0, 1, 0), a));
          this.camera.position.lerp(p, 0.02);
          this.controls.target.lerp(h.target, 0.02);
        }
      }
      this.view?.frame(now - this.t0);
      this.controls.update();
      this.renderer.render(this.scene, this.camera);
      this.view?.place();
    };
    tick();
  }

  dispose() {
    cancelAnimationFrame(this.raf);
    this.ro.disconnect();
    this.canvas.removeEventListener("pointerdown", this.onDown);
    this.canvas.removeEventListener("pointerup", this.onUp);
    this.canvas.removeEventListener("pointermove", this.onMove);
    this.controls.dispose();
    this.renderer.dispose();
    this.labels.innerHTML = "";
  }

  private get W() { return this.canvas.clientWidth || 1; }
  private get H() { return this.canvas.clientHeight || 1; }

  private resize() {
    this.renderer.setSize(this.W, this.H, false);
    this.camera.aspect = this.W / this.H;
    this.camera.updateProjectionMatrix();
  }

  private flyTo(pos: THREE.Vector3, target: THREE.Vector3, dur = 1.3) {
    this.fly = { p0: this.camera.position.clone(), q0: this.controls.target.clone(), p1: pos, q1: target, t0: performance.now() / 1000, dur };
  }

  private project(v: THREE.Vector3): [number, number] {
    const p = v.clone().project(this.camera);
    return [((p.x + 1) / 2) * this.W, ((1 - p.y) / 2) * this.H];
  }

  private hitAt(e: PointerEvent): number | null {
    if (!this.view) return null;
    const rc = this.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2(((e.clientX - rc.left) / rc.width) * 2 - 1, -((e.clientY - rc.top) / rc.height) * 2 + 1);
    this.ray.setFromCamera(ndc, this.camera);
    const h = this.ray.intersectObjects(this.view.pick, false)[0];
    return h ? (h.object.userData.i as number) : null;
  }

  private onDown = (e: PointerEvent) => { this.down = [e.clientX, e.clientY]; };
  private onUp = (e: PointerEvent) => {
    if (!this.down || Math.hypot(e.clientX - this.down[0], e.clientY - this.down[1]) > 5) return;
    const i = this.hitAt(e);
    if (i != null) this.onPick(i);
    else if (this.sel != null) this.onPick(null);
  };
  private onMove = (e: PointerEvent) => {
    if (e.buttons) return;
    this.canvas.style.cursor = this.hitAt(e) != null ? "pointer" : "grab";
  };

  private reset() {
    this.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      m.geometry?.dispose?.();
      const mat = m.material as THREE.Material | THREE.Material[] | undefined;
      if (Array.isArray(mat)) mat.forEach((x) => x.dispose());
      else mat?.dispose?.();
    });
    this.scene = new THREE.Scene();
    this.scene.add(new THREE.AmbientLight(0xffffff, 0.55));
    const d = new THREE.DirectionalLight(0xffffff, 1);
    d.position.set(5, 10, 8);
    this.scene.add(d);
    this.labels.innerHTML = "";
    this.sel = null;
  }

  private start(view: View) {
    this.view = view;
    this.camera.position.copy(view.home.pos).add(new THREE.Vector3(0, 2, 6));
    this.controls.target.copy(view.home.target);
    this.flyTo(view.home.pos.clone(), view.home.target.clone(), 1.2);
  }

  focus(i: number) { if (this.view && this.sel !== i) { this.tour(false); this.sel = i; this.view.focus(i); } }
  tour(on: boolean) {
    if (on === this.touring) return;
    this.touring = on;
    this.tourAt = 0;
    this.tourI = -1;
    if (!on && this.view && this.sel == null) {
      this.view.spot(null);
      this.flyTo(this.view.home.pos.clone(), this.view.home.target.clone(), 1.4);
    }
  }
  unfocus() { if (this.view && this.sel != null) { this.sel = null; this.view.unfocus(); } }
  setDays(hz: number) { this.hz = hz; this.view?.relabel(hz); }

  // ======================================================== FUNNEL
  showFunnel(steps: SceneStep[], hz: number) {
    this.reset();
    this.hz = hz;
    const sc = this.scene, n = steps.length, R0 = 3.1, H = 1.1, GAP = 0.26;
    const rad = (x: number) => Math.max(0.32, R0 * Math.sqrt(x / Math.max(1, steps[0].reached)));
    const top = (n * (H + GAP)) / 2;
    const segs: { shell: THREE.Mesh; rim: THREE.Mesh; yc: number; r0: number; r1: number }[] = [];
    const pick: THREE.Object3D[] = [];
    const P: number[] = [], C: number[] = [], A: number[] = [], RS: number[] = [];
    const col = new THREE.Color();
    steps.forEach((s, i) => {
      const y = top - i * (H + GAP), yc = y - H / 2, r0 = rad(s.reached), r1 = i + 1 < n ? rad(steps[i + 1].reached) : r0 * 0.82;
      const shell = new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, H, 80, 1, true),
        new THREE.MeshStandardMaterial({ color: 0x4f86e0, transparent: true, opacity: 0.2, side: THREE.DoubleSide, depthWrite: false, roughness: 0.4 }));
      shell.position.y = yc;
      sc.add(shell);
      const rim = new THREE.Mesh(new THREE.TorusGeometry(r0, 0.022, 8, 120), new THREE.MeshBasicMaterial({ color: 0x7fb2ff, transparent: true }));
      rim.rotation.x = Math.PI / 2;
      rim.position.y = y;
      sc.add(rim);
      const pk = new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, H, 24), new THREE.MeshBasicMaterial({ visible: false }));
      pk.position.y = yc;
      pk.userData = { i };
      sc.add(pk);
      pick.push(pk);
      // customers who stopped here as points; colour = Kumo band (grey when Kumo has not run)
      const cnt = Math.max(24, Math.min(900, Math.round(Math.sqrt(s.stuck) * 11)));
      const b = s.bands ? [s.bands.high, s.bands.medium, s.bands.low] : null, bt = b ? b[0] + b[1] + b[2] || 1 : 1;
      for (let j = 0; j < cnt; j++) {
        const u = Math.random(), yy = yc + (u - 0.5) * H * 0.85, rr = (r0 + (r1 - r0) * u) * 0.86 * Math.sqrt(Math.random()), a = Math.random() * Math.PI * 2;
        P.push(Math.cos(a) * rr, yy, Math.sin(a) * rr);
        const q = Math.random() * bt;
        col.set(!b ? "#7f9be0" : q < b[0] ? BAND.high : q < b[0] + b[1] ? BAND.medium : BAND.low);
        C.push(col.r, col.g, col.b);
        A.push(i);
        RS.push(0);
      }
      segs.push({ shell, rim, yc, r0, r1 });
    });
    const mat = pointsMaterial(this.renderer.getPixelRatio(), 2.6);
    sc.add(new THREE.Points(pointsGeometry(P, C, A, RS), mat));
    // flow: customers pour in from all around above the mouth, spread over its whole width, and drift towards the middle
    // as the funnel narrows; the ones that go on to the last step leave through the bottom in a thin stream.
    // Each particle stops in a step in the same share as customers did, so the stream thins step by step.
    const bot = top - n * (H + GAP), YS = top + 1.3;
    const wallAt = (yy: number) => {
      if (yy >= top) return segs[0].r0 + (yy - top) * 0.8; // wider above the mouth: they come in from all around
      const d = top - yy, k = Math.floor(d / (H + GAP));
      if (k >= n) return segs[n - 1].r1 * Math.max(0.3, 1 - (bot - yy) * 0.45); // the spout below the last step
      const f = (d - k * (H + GAP)) / H;
      return f >= 1 ? segs[k].r1 : segs[k].r0 + (segs[k].r1 - segs[k].r0) * f;
    };
    // where a particle stops: inside step k, or below the funnel (k = n) for those who reached the last step
    const stopY = (k: number) => (k >= n ? bot - 1.3 : top - k * (H + GAP) - H * (0.3 + Math.random() * 0.55));
    // a particle's share of the picture is 1 / its path length, so weight by customers × path length: the number of
    // particles you see at any height then follows the number of customers who got that far
    const wts = Array.from({ length: n + 1 }, (_, k) => {
      const who = k >= n ? steps[n - 1].reached : k === n - 1 ? 0 : Math.max(0, steps[k].reached - steps[k + 1].reached);
      return who * (YS + 0.4 - (k >= n ? bot - 1.3 : top - k * (H + GAP) - H * 0.6));
    });
    const wsum = wts.reduce((a, b) => a + b, 0) || 1;
    const pickStop = () => { let q = Math.random() * wsum; for (let k = 0; k <= n; k++) { q -= wts[k]; if (q < 0) return k; } return n; };
    const FN = 1100, fpos = new Float32Array(FN * 3), fcol = new Float32Array(FN * 3);
    const flow = Array.from({ length: FN }, () => {
      const k = pickStop(), yS = YS + Math.random() * 0.5;
      return { a: Math.random() * 6.283, f0: Math.sqrt(Math.random()) * 0.9, yS, len: yS - stopY(k), out: k >= n, v: 0.3 + Math.random() * 0.25, ph: Math.random() };
    });
    const fg = new THREE.BufferGeometry();
    fg.setAttribute("position", new THREE.BufferAttribute(fpos, 3));
    fg.setAttribute("color", new THREE.BufferAttribute(fcol, 3));
    const fmat = new THREE.PointsMaterial({ color: 0xe6dcff, vertexColors: true, size: 0.05, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.85 });
    sc.add(new THREE.Points(fg, fmat));
    const sstep = (a: number, b: number, x: number) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
    this.controls.minDistance = 3;
    this.controls.maxDistance = 40;
    const els = steps.map((_, i) => { const el = document.createElement("div"); el.className = "pp-lb"; el.dataset.i = String(i); this.labels.appendChild(el); return el; });
    const anchors = segs.map((s) => new THREE.Vector3(Math.max(s.r0, s.r1) + 0.45, s.yc, 0));
    let expT = 1;
    let restAt = { pos: new THREE.Vector3(-2.2, 2.6, Math.max(21, n * 3.7)), target: new THREE.Vector3(1.4, 0.4, 0) };
    const relabel = (hz: number) => steps.forEach((s, k) => {
      const nx = steps[k + 1];
      els[k].innerHTML = `<b>${esc(s.label)} · ${fmt(s.reached)} customers</b><br>` +
        (nx ? `<span class="d">${fmt(s.went)} went on to ${esc(nx.label.toLowerCase())}${s.days != null ? ` · usually ${s.days} days later` : ""}</span><br>` : `<span class="d">the end of this funnel</span><br>`) +
        (s.likelyByDay ? `<span class="k">${fmt(s.likelyByDay[hz - 1])} of the ${fmt(s.stuck)} who stopped here likely to order in ${daysTxt(hz)}</span>` : "");
    });
    relabel(hz);
    const home = { pos: new THREE.Vector3(-2.2, 2.6, Math.max(21, n * 3.7)), target: new THREE.Vector3(1.4, 0.4, 0) };
    const view: View = {
      pick, home, size: n,
      rest: () => ({ pos: restAt.pos.clone(), target: restAt.target.clone() }),
      spot: (i) => {
        this.spotI = i;
        segs.forEach((x, j) => {
          (x.shell.material as THREE.MeshStandardMaterial).opacity = i == null ? 0.2 : j === i ? 0.34 : 0.1;
          (x.rim.material as THREE.MeshBasicMaterial).opacity = i == null || j === i ? 1 : 0.3;
        });
        mat.uniforms.uSel.value = i ?? -1;
        expT = i == null ? 1 : 1.25;
        els.forEach((el, j) => el.classList.toggle("spot", j === i));
      },
      relabel: (hz) => { relabel(hz); },
      focus: (i) => {
        const sg = segs[i];
        segs.forEach((x, j) => { (x.shell.material as THREE.MeshStandardMaterial).opacity = j === i ? 0.12 : 0.04; (x.rim.material as THREE.MeshBasicMaterial).opacity = j === i ? 1 : 0.15; });
        mat.uniforms.uSel.value = i;
        expT = 1.55;
        const d = Math.max(sg.r0, sg.r1) * 3.2 + 4.5;
        restAt = { pos: new THREE.Vector3(-d * 0.3, sg.yc + d * 0.42, d), target: new THREE.Vector3(Math.max(sg.r0, sg.r1) * 0.35, sg.yc, 0) };
        this.flyTo(restAt.pos.clone(), restAt.target.clone());
      },
      unfocus: () => {
        segs.forEach((x) => { (x.shell.material as THREE.MeshStandardMaterial).opacity = 0.2; (x.rim.material as THREE.MeshBasicMaterial).opacity = 1; });
        mat.uniforms.uSel.value = -1;
        expT = 1;
        restAt = { pos: home.pos.clone(), target: home.target.clone() };
        this.flyTo(home.pos.clone(), home.target.clone());
      },
      frame: (t) => {
        mat.uniforms.uTime.value = t;
        mat.uniforms.uExp.value += (expT - mat.uniforms.uExp.value) * 0.06;
        for (let k = 0; k < FN; k++) {
          const p = flow[k], u = (p.ph + (t * p.v) / p.len) % 1, yy = p.yS - u * p.len;
          const g = Math.min(1, Math.max(0, (YS - yy) / (YS - bot))); // how far down the whole funnel, 0..1
          const r = wallAt(yy) * p.f0 * (1 - 0.7 * g ** 1.3), a = p.a + t * 0.12 + g * 2.4; // closer to the middle and a slow swirl as it goes down
          fpos[k * 3] = Math.cos(a) * r; fpos[k * 3 + 1] = yy; fpos[k * 3 + 2] = Math.sin(a) * r;
          const b = sstep(0, 0.12, u) * (1 - sstep(p.out ? 0.75 : 0.8, 1, u)); // fade in above the mouth, fade out where it stops
          fcol[k * 3] = fcol[k * 3 + 1] = fcol[k * 3 + 2] = b;
        }
        fg.attributes.position.needsUpdate = true;
        fg.attributes.color.needsUpdate = true;
        fmat.opacity = this.sel == null ? 0.85 : 0.12;
      },
      place: () => {
        anchors.forEach((v, i) => {
          const [x, y] = this.project(v);
          els[i].style.left = `${x}px`; els[i].style.top = `${y}px`;
          els[i].style.opacity = this.sel != null ? "0" : this.spotI == null || this.spotI === i ? "1" : "0.3";
        });
      },
    };
    this.start(view);
  }
}
