"use client";

import { useEffect, useRef, useState } from "react";
import { LINKS, POSITIONING } from "@/lib/content";
import { seg, smooth, useProgress } from "@/lib/useProgress";
import { Arrow } from "./Chrome";
import { asset } from "@/lib/asset";

const N = 48;
const src = (who: "human" | "robot", i: number, small: boolean) =>
  asset(`/renders/${small ? "hero-sm" : "hero"}/${who}_${String(i).padStart(2, "0")}.webp`);

/** Load a sequence progressively: first frame first, then the rest in a sparse-to-dense order. */
function useFrames(who: "human" | "robot") {
  const frames = useRef<(HTMLImageElement | null)[]>(Array(N).fill(null));
  const [ready, setReady] = useState(0);
  useEffect(() => {
    let alive = true;
    const order: number[] = [];
    for (const step of [47, 16, 8, 4, 2, 1]) for (let i = 0; i < N; i += step) if (!order.includes(i)) order.push(i);
    if (!order.includes(N - 1)) order.push(N - 1);
    let k = 0;
    const small = window.innerWidth < 760; // phones get 800px frames
    const next = () => {
      if (!alive || k >= order.length) return;
      const i = order[k++];
      const img = new Image();
      img.decoding = "async";
      img.onload = () => { if (!alive) return; frames.current[i] = img; setReady((r) => r + 1); next(); };
      img.onerror = next;
      img.src = src(who, i, small);
    };
    for (let c = 0; c < 4; c++) next();
    return () => { alive = false; };
  }, [who]);
  return [frames, ready] as const;
}

function nearest(frames: (HTMLImageElement | null)[], i: number) {
  for (let d = 0; d < N; d++) {
    if (frames[i - d]) return frames[i - d];
    if (frames[i + d]) return frames[i + d];
  }
  return null;
}

/** HH:MM:SS:FF capture timecode. */
function Timecode() {
  const [f, setF] = useState(0);
  useEffect(() => {
    const t0 = performance.now() - (3 * 3600 + 12 * 60 + 41) * 1000;
    const id = setInterval(() => setF(Math.floor(((performance.now() - t0) / 1000) * 30)), 33);
    return () => clearInterval(id);
  }, []);
  const p = (n: number) => String(n).padStart(2, "0");
  const s = Math.floor(f / 30);
  return <span className="tnum">{p(Math.floor(s / 3600))}:{p(Math.floor(s / 60) % 60)}:{p(s % 60)}:{p(f % 30)}</span>;
}

export function HeroFilm() {
  const [ref, p] = useProgress<HTMLElement>("pin");
  const canvas = useRef<HTMLCanvasElement>(null);
  const [human] = useFrames("human");
  const [robot] = useFrames("robot");

  const t = smooth(seg(p, 0, 0.92)); // camera move
  const w = smooth(seg(p, 0.3, 0.68)); // human -> robot wipe

  // one animation loop draws the current frame pair (cover-fit)
  const tw = useRef({ t, w });
  useEffect(() => { tw.current = { t, w }; }, [t, w]);
  useEffect(() => {
    const c = canvas.current;
    if (!c) return;
    let raf = 0;
    let lastKey = "";
    const draw = () => {
      raf = requestAnimationFrame(draw);
      const { t, w } = tw.current;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      const W = c.clientWidth, H = c.clientHeight;
      const i = Math.round(t * (N - 1));
      const a = nearest(human.current, i), b = nearest(robot.current, i);
      const key = `${W}x${H}:${i}:${w.toFixed(4)}:${a?.src}:${b?.src}`;
      if (key === lastKey) return;
      lastKey = key;
      if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
      const g = c.getContext("2d");
      if (!g) return;
      g.fillStyle = "#0f0f0e";
      g.fillRect(0, 0, c.width, c.height);
      const img = a || b;
      if (!img) return;
      const iw = img.naturalWidth, ih = img.naturalHeight;
      const s = Math.max(c.width / iw, c.height / ih);
      const dw = iw * s, dh = ih * s;
      const fx = W < 700 ? 0.72 : 0.5; // on phones keep the subject (right of frame) in view
      const dx = (c.width - dw) * fx, dy = (c.height - dh) * 0.5;
      if (a) g.drawImage(a, dx, dy, dw, dh);
      if (b && w > 0) {
        const x = c.width * w;
        g.save(); g.beginPath(); g.rect(0, 0, x, c.height); g.clip();
        g.drawImage(b, dx, dy, dw, dh);
        g.restore();
        if (w < 1) {
          const glow = g.createLinearGradient(x - 140 * dpr, 0, x, 0);
          glow.addColorStop(0, "rgba(255,90,31,0)");
          glow.addColorStop(1, "rgba(255,90,31,0.32)");
          g.fillStyle = glow; g.fillRect(x - 140 * dpr, 0, 140 * dpr, c.height);
          g.fillStyle = "#ff5a1f"; g.fillRect(x - 1.5 * dpr, 0, 3 * dpr, c.height);
        }
      }
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [human, robot]);

  const stage = w < 0.05 ? 0 : w < 0.95 ? 1 : 2;
  const labels = ["Demonstration", "Capture", "Deployment"];

  return (
    <section ref={ref} className="relative h-[360svh]" aria-label="From demonstration to deployment">
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        <canvas ref={canvas} className="absolute inset-0 h-full w-full" aria-hidden />
        {/* readability gradient on the text side */}
        <div className="pointer-events-none absolute inset-0 bg-[linear-gradient(90deg,rgba(15,15,14,.88)_0%,rgba(15,15,14,.55)_32%,rgba(15,15,14,0)_58%)] max-md:bg-[linear-gradient(180deg,rgba(15,15,14,.85)_0%,rgba(15,15,14,.2)_45%,rgba(15,15,14,.9)_100%)]" />
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-40 bg-gradient-to-t from-[var(--bg)] to-transparent" />

        {/* viewfinder HUD */}
        <div className="vf hidden md:block" style={{ ["--vf-inset" as string]: "84px 28px 28px 28px" }}><i /><i /><i /><i /></div>
        <div className="hud absolute right-[var(--pad)] top-[92px] hidden items-center gap-5 md:flex">
          <span className="rec">Rec</span>
          <Timecode />
          <span className="dim">Cam 01 · Bench 04</span>
        </div>

        <div className="wrap relative flex h-full flex-col justify-between pb-10 pt-[110px] md:pb-12 md:pt-[150px]">
          <div>
            <p className="hud flex items-center gap-3"><span className="inline-block h-px w-8 bg-[var(--accent)]" />{POSITIONING}</p>
            <h1 className="xl mt-6 max-w-[11ch]">
              From demonstration
              <br />
              <span
                className="inline-block"
                style={{
                  WebkitTextStroke: "1.4px var(--fg)",
                  color: "transparent",
                  backgroundImage: `linear-gradient(90deg, var(--accent) ${w * 100}%, transparent ${w * 100}%)`,
                  WebkitBackgroundClip: "text",
                  backgroundClip: "text",
                }}
              >
                to deployment.
              </span>
            </h1>
          </div>

          <div className="flex flex-col gap-8">
            <div className="flex flex-col items-start gap-6 md:max-w-[520px]">
              <p className="lede">
                Robots learn from what they’re shown. We capture people doing real work — with every sense recorded, in real workplaces — and carry it through to robots that work.
              </p>
              <div className="flex flex-wrap gap-3">
                <a href={LINKS.founder} target="_blank" rel="noreferrer" className="btn btn-primary">Partner with us <Arrow /></a>
                <a href={LINKS.partner} target="_blank" rel="noreferrer" className="btn btn-line">Become a collection partner</a>
              </div>
            </div>
            {/* scrubber */}
            <div className="hidden md:block">
              <div className="relative h-px w-full bg-[var(--line-2)]">
                <div className="absolute inset-y-0 left-0 bg-[var(--accent)]" style={{ width: `${p * 100}%` }} />
              </div>
              <div className="mt-3 grid grid-cols-3">
                {labels.map((l, i) => (
                  <span key={l} className={`hud ${i === 1 ? "text-center" : i === 2 ? "text-right" : ""} transition-colors duration-500 ${stage === i ? "!text-[var(--fg)]" : "dim"}`}>
                    {String(i + 1).padStart(2, "0")} {l}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
