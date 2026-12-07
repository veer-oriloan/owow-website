/**
 * Director — runs once per animation frame (inside the Stage loop).
 * Reads the scroll position, decides which stop we are in, and drives:
 * particles + camera, story text, callouts, sensor overlays and the HUD.
 * It writes to the DOM directly (no React re-renders while scrolling).
 */
import * as THREE from "three";
import type { Stage, Frame } from "./stage";
import { STOPS, STOP_VH, SECTIONS, type Stop } from "./story";

const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (x: number) => {
  const t = clamp(x);
  return t * t * (3 - 2 * t);
};

type TextBlock = { el: HTMLElement; stop: number; words: HTMLElement[]; first: boolean };
type CalloutEl = { el: HTMLElement; line: SVGLineElement; dot: SVGCircleElement; stop: number; k: number };

const WRENCH_PARTS = ["wrench_handle", "wrench_ring", "wrench_jaw_head", "wrench_jaw_a", "wrench_jaw_b", "wrench_neck_ring"];
const TIPS = ["index_j3", "middle_j3", "ring_j3", "pinky_j3", "thumb_j3"];
const MOVING = /^(index|middle|ring|pinky|thumb|palm|thenar|forearm|wrench|imu)/;

export class Director {
  private stage: Stage;
  private texts: TextBlock[] = [];
  private callouts: CalloutEl[] = [];
  private envItems: HTMLElement[] = [];
  private senseRows: HTMLElement[] = [];
  private q: Record<string, Element | null> = {};
  private lastStop = -1;
  private sections: { top: number; start: number; count: number }[] = [];
  private fieldEnd = Infinity;
  private v = new THREE.Vector3();
  private v2 = new THREE.Vector3();
  mobile = false;

  constructor(stage: Stage) {
    this.stage = stage;
    this.collect();
  }

  /** (Re)scan the DOM for elements the director animates. */
  collect() {
    this.texts = Array.from(document.querySelectorAll<HTMLElement>("[data-stop]")).map((el) => ({
      el,
      stop: Number(el.dataset.stop),
      words: Array.from(el.querySelectorAll<HTMLElement>(".w")),
      first: el.dataset.first === "true",
    }));
    this.callouts = Array.from(document.querySelectorAll<HTMLElement>("[data-callout]")).map((el) => {
      const [stop, k] = el.dataset.callout!.split(":").map(Number);
      return {
        el, stop, k,
        line: document.querySelector<SVGLineElement>(`line[data-callout-line="${stop}:${k}"]`)!,
        dot: document.querySelector<SVGCircleElement>(`circle[data-callout-dot="${stop}:${k}"]`)!,
      };
    });
    this.envItems = Array.from(document.querySelectorAll<HTMLElement>("[data-env]"));
    this.senseRows = Array.from(document.querySelectorAll<HTMLElement>("[data-sense-row]"));
    for (const id of ["hud-fig", "hud-count", "hud-bar", "hud-section", "ov-bbox", "ov-bbox-label", "ov-axes", "ov-rings", "ov-arc", "ov-arc2", "ov-arc-dot", "ov-tips", "ov-root", "timeline", "playhead"]) {
      this.q[id] = document.getElementById(id);
    }
    this.mobile = window.innerWidth < 768;
    this.sections = SECTIONS.map((sec) => {
      const el = document.getElementById(sec.id);
      const top = el ? el.getBoundingClientRect().top + window.scrollY : 0;
      return { top, start: sec.start, count: sec.count };
    });
    const field = document.getElementById("field");
    if (field) this.fieldEnd = field.getBoundingClientRect().bottom + window.scrollY;
  }

  /** Scroll position -> story position F (stop index + progress), per section. */
  private storyPos(L: number) {
    const y = window.scrollY;
    let F = 0;
    for (const s of this.sections) {
      if (y >= s.top) F = s.start + Math.min(s.count, (y - s.top) / L);
    }
    return F;
  }

  private anchor(shape: string, name: string) {
    return this.stage.shapes[shape]?.anchors[name];
  }

  /** Anchor position in shape space, following the wrench turn when relevant. */
  private anchorPos(shape: string, name: string, turn: number, out: THREE.Vector3) {
    const a = this.anchor(shape, name);
    if (!a) return null;
    out.copy(a.center);
    if (shape === "hand" && MOVING.test(name)) this.stage.turned(out, turn, out);
    return out;
  }

  tick(time: number) {
    const L = window.innerHeight * STOP_VH;
    if (!(L > 0)) return; // hidden/zero-size tab
    const F = this.storyPos(L);
    if (!Number.isFinite(F)) return;
    const n = STOPS.length;
    const i = Math.min(n - 1, Math.floor(F));
    const u = F - i;
    const A = STOPS[i];
    const B = STOPS[Math.min(n - 1, i + 1)];
    const mix = i >= n - 1 ? 0 : smooth((u - 0.52) / 0.48);
    const e = mix;

    const lerp = (a: number, b: number) => a + (b - a) * e;
    const turnAmp = lerp(A.turn ?? 0, B.turn ?? 0);
    const turn = Math.sin(time * 1.25) * turnAmp;
    const spinA = A.spin + (A.spinRange ?? 0) * clamp(u / 0.6) - (A.spinRange ?? 0) * 0.5;
    const spinB = B.spin - (B.spinRange ?? 0) * 0.5;
    const cam = (s: Stop) => (this.mobile && s.camMobile ? s.camMobile : s.cam);

    let highlight = -1, highlightAmt = 0;
    if (mix < 0.5 && A.highlight !== undefined) { highlight = A.highlight; highlightAmt = (1 - mix * 2) * smooth(u / 0.25); }
    if (mix >= 0.5 && B.highlight !== undefined) { highlight = B.highlight; highlightAmt = mix * 2 - 1; }

    const frame: Frame = {
      a: A.shape, b: B.shape, mix,
      camA: cam(A), camB: cam(B),
      spin: spinA + (spinB - spinA) * e,
      highlight, highlightAmt,
      depthTint: lerp(A.depthTint ?? 0, B.depthTint ?? 0),
      turn,
      pointScale: 1,
      dim: smooth((window.scrollY + window.innerHeight * 0.9 - this.fieldEnd) / (window.innerHeight * 0.6)) * 0.9,
    };
    this.stage.setFrame(frame);

    this.updateTexts(F);
    this.updateCallouts(F, turn);
    this.updateSenses(F, time, turn);
    this.updateHud(F, i);
  }

  // ---------------------------------------------------------------- text
  private updateTexts(F: number) {
    for (const t of this.texts) {
      const d = F - t.stop;
      const fadeIn = t.first ? 1 : smooth((d + 0.25) / 0.25);
      const fadeOut = 1 - smooth((d - 0.62) / 0.2);
      const o = Math.min(fadeIn, fadeOut);
      if (o <= 0.001) {
        if (t.el.style.visibility !== "hidden") t.el.style.visibility = "hidden";
        continue;
      }
      t.el.style.visibility = "visible";
      t.el.style.opacity = o.toFixed(3);
      t.el.style.transform = `translate3d(0, ${((1 - fadeIn) * 28 - (1 - fadeOut) * 36).toFixed(1)}px, 0)`;
      // word-by-word reveal, DataCurve style
      const w = t.first ? 1 : clamp((d + 0.15) / 0.45);
      const nW = t.words.length;
      t.words.forEach((el, k) => {
        const local = clamp(w * (nW + 3) - k, 0, 3) / 3;
        el.style.opacity = (0.16 + 0.84 * local).toFixed(3);
      });
    }
  }

  // ---------------------------------------------------------------- callouts
  private updateCallouts(F: number, turn: number) {
    const W = window.innerWidth;
    for (const c of this.callouts) {
      const stop = STOPS[c.stop];
      const def = stop.callouts?.[c.k];
      const d = F - c.stop;
      const o = Math.min(smooth((d + 0.02) / 0.18), 1 - smooth((d - 0.55) / 0.12));
      if (!def || o <= 0.001 || this.mobile) {
        c.el.style.opacity = "0"; c.line.style.opacity = "0"; c.dot.style.opacity = "0";
        continue;
      }
      const p = this.anchorPos(stop.shape, def.anchor, turn, this.v);
      if (!p) continue;
      const s = this.stage.project(p);
      const lx = Math.min(W - 220, Math.max(16, s.x + def.dx));
      const ly = s.y + def.dy;
      c.el.style.opacity = o.toFixed(3);
      c.el.style.transform = `translate3d(${lx.toFixed(1)}px, ${ly.toFixed(1)}px, 0) translate(${def.dx < 0 ? "-100%" : "0"}, -50%)`;
      c.line.setAttribute("x1", s.x.toFixed(1)); c.line.setAttribute("y1", s.y.toFixed(1));
      c.line.setAttribute("x2", lx.toFixed(1)); c.line.setAttribute("y2", ly.toFixed(1));
      c.line.style.opacity = (o * 0.7).toFixed(3);
      c.dot.setAttribute("cx", s.x.toFixed(1)); c.dot.setAttribute("cy", s.y.toFixed(1));
      c.dot.style.opacity = o.toFixed(3);
    }
  }

  // ---------------------------------------------------------------- sensor overlays
  private senseAmount(F: number, sense: string) {
    let best = 0;
    STOPS.forEach((s, k) => {
      if (s.sense !== sense && !(s.sense === "fused" && sense !== "fused")) return;
      const d = F - k;
      const o = Math.min(smooth((d + 0.05) / 0.2), 1 - smooth((d - 0.6) / 0.15));
      best = Math.max(best, s.sense === "fused" && sense !== "fused" ? o * 0.65 : o);
    });
    return best;
  }

  private updateSenses(F: number, time: number, turn: number) {
    const root = this.q["ov-root"] as SVGSVGElement | null;
    if (!root) return;
    const amt = {
      sound: this.senseAmount(F, "sound"),
      sight: this.senseAmount(F, "sight"),
      motion: this.senseAmount(F, "motion"),
      touch: this.senseAmount(F, "touch"),
      fused: this.senseAmount(F, "fused"),
    };
    const any = Math.max(amt.sound, amt.sight, amt.motion, amt.touch);
    root.style.opacity = any > 0.001 ? "1" : "0";

    // side panel rows ("signal matrix")
    for (const row of this.senseRows) {
      const k = row.dataset.senseRow as keyof typeof amt;
      row.dataset.active = amt[k] > 0.5 || amt.fused > 0.5 ? "true" : "false";
    }
    const tl = this.q["timeline"] as HTMLElement | null;
    if (tl) tl.style.opacity = amt.fused.toFixed(3);
    const ph = this.q["playhead"] as HTMLElement | null;
    if (ph) ph.style.left = `${((time * 0.08) % 1) * 100}%`;
    if (any <= 0.001) return;

    const st = this.stage;
    // SIGHT — detection bracket around the wrench + 6DoF axes
    const bbox = this.q["ov-bbox"] as SVGPathElement;
    if (amt.sight > 0.001) {
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const name of WRENCH_PARTS) {
        const a = this.anchor("hand", name);
        if (!a) continue;
        for (let c = 0; c < 8; c++) {
          this.v.set(c & 1 ? a.max.x : a.min.x, c & 2 ? a.max.y : a.min.y, c & 4 ? a.max.z : a.min.z);
          st.turned(this.v, turn, this.v);
          const s = st.project(this.v);
          x0 = Math.min(x0, s.x); y0 = Math.min(y0, s.y); x1 = Math.max(x1, s.x); y1 = Math.max(y1, s.y);
        }
      }
      const pad = 10, k = 18;
      x0 -= pad; y0 -= pad; x1 += pad; y1 += pad;
      bbox.setAttribute("d", `M${x0},${y0 + k}V${y0}H${x0 + k}M${x1 - k},${y0}H${x1}V${y0 + k}M${x1},${y1 - k}V${y1}H${x1 - k}M${x0 + k},${y1}H${x0}V${y1 - k}`);
      const lab = this.q["ov-bbox-label"] as SVGTextElement;
      lab.setAttribute("x", String(x0)); lab.setAttribute("y", String(y0 - 10));
      // axes from the ring centre
      const ring = this.anchorPos("hand", "wrench_ring", turn, this.v2);
      const jaw = this.anchor("hand", "wrench_jaw_head");
      if (ring && jaw) {
        const o = st.project(ring);
        const xAxis = st.turned(jaw.center.clone(), turn).sub(ring).normalize();
        const zAxis = (st.material.uniforms.uTurnAx.value as THREE.Vector3).clone();
        const yAxis = new THREE.Vector3().crossVectors(zAxis, xAxis).normalize();
        const lines = (this.q["ov-axes"] as SVGGElement).querySelectorAll("line");
        const texts = (this.q["ov-axes"] as SVGGElement).querySelectorAll("text");
        [xAxis, yAxis, zAxis].forEach((ax, idx) => {
          const end = st.project(ring.clone().addScaledVector(ax, 0.45));
          lines[idx].setAttribute("x1", String(o.x)); lines[idx].setAttribute("y1", String(o.y));
          lines[idx].setAttribute("x2", String(end.x)); lines[idx].setAttribute("y2", String(end.y));
          texts[idx].setAttribute("x", String(end.x + 6)); texts[idx].setAttribute("y", String(end.y + 4));
        });
      }
    }
    (this.q["ov-bbox"] as SVGElement).parentElement!.style.opacity = amt.sight.toFixed(3);
    (this.q["ov-axes"] as SVGElement).style.opacity = amt.sight.toFixed(3);

    // SOUND — rings radiating from the bolt
    const rings = this.q["ov-rings"] as SVGGElement;
    rings.style.opacity = amt.sound.toFixed(3);
    if (amt.sound > 0.001) {
      const b = this.anchorPos("hand", "bolt_main", turn, this.v);
      if (b) {
        const s = st.project(b);
        rings.querySelectorAll("circle").forEach((c, k) => {
          const f = (time * 0.45 + k / 4) % 1;
          c.setAttribute("cx", String(s.x)); c.setAttribute("cy", String(s.y));
          c.setAttribute("r", String(8 + f * 150));
          c.style.opacity = String((1 - f) * 0.8);
        });
      }
    }

    // MOTION — the arc the wrist and the wrench jaw travel
    const arc = this.q["ov-arc"] as SVGPathElement;
    const arc2 = this.q["ov-arc2"] as SVGPathElement;
    const arcDot = this.q["ov-arc-dot"] as SVGCircleElement;
    arc.parentElement!.style.opacity = amt.motion.toFixed(3);
    if (amt.motion > 0.001) {
      const path = (name: string) => {
        const a = this.anchor("hand", name);
        if (!a) return "";
        let d = "";
        for (let k = 0; k <= 32; k++) {
          const ang = -0.34 + (0.68 * k) / 32;
          const s = st.project(st.turned(a.center, ang, this.v));
          d += `${k ? "L" : "M"}${s.x.toFixed(1)},${s.y.toFixed(1)}`;
        }
        return d;
      };
      arc.setAttribute("d", path("imu_module"));
      arc2.setAttribute("d", path("wrench_jaw_a"));
      const cur = this.anchorPos("hand", "imu_module", turn, this.v);
      if (cur) {
        const s = st.project(cur);
        arcDot.setAttribute("cx", String(s.x)); arcDot.setAttribute("cy", String(s.y));
      }
    }

    // TOUCH — pulsing contact points on the fingertips
    const tips = this.q["ov-tips"] as SVGGElement;
    tips.style.opacity = amt.touch.toFixed(3);
    if (amt.touch > 0.001) {
      tips.querySelectorAll("circle").forEach((c, k) => {
        const p = this.anchorPos("hand", TIPS[k], turn, this.v);
        if (!p) return;
        const s = st.project(p);
        const pulse = 0.5 + 0.5 * Math.sin(time * 3 + k * 1.3);
        c.setAttribute("cx", String(s.x)); c.setAttribute("cy", String(s.y));
        c.setAttribute("r", String(7 + pulse * 7));
      });
    }
  }

  // ---------------------------------------------------------------- HUD
  private updateHud(F: number, i: number) {
    if (i !== this.lastStop) {
      this.lastStop = i;
      const fig = this.q["hud-fig"];
      if (fig) fig.textContent = `Fig. ${String(i + 1).padStart(2, "0")} — ${STOPS[i].fig}`;
      const cnt = this.q["hud-count"];
      if (cnt) cnt.textContent = `${String(i + 1).padStart(2, "0")} / ${STOPS.length}`;
      const sec = this.q["hud-section"];
      if (sec) sec.textContent = i < 5 ? "01 Capture" : i < 10 ? "02 Senses" : "03 Field";
      this.envItems.forEach((el) => (el.dataset.active = String(Number(el.dataset.env) === i - 10)));
    }
    const bar = this.q["hud-bar"] as HTMLElement | null;
    if (bar) bar.style.transform = `scaleX(${clamp(F / (STOPS.length - 0.4)).toFixed(4)})`;
    const hud = document.getElementById("hud");
    if (hud) hud.style.opacity = String(1 - smooth((window.scrollY + window.innerHeight - this.fieldEnd) / (window.innerHeight * 0.4)));
  }
}
